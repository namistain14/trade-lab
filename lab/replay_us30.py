"""Replays bridge/us30_bot.bat's own strategy engine (the exact code that runs on the PC) over XM's 3 months of
per-second US30Cash prices, so the live logic is checked against the minute-bar backtest in lab/search_xm.py.
Per second the engine is fed open, then the worse extreme for an open position, then the better one, then the close.
Result per trade = move on the mid price minus half the spread at entry and half at exit.
Run: XM_DIR=... python lab/replay_us30.py
"""
import datetime as dt
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XM_DIR = os.environ.get("XM_DIR", "xm_veri")
src = open(os.path.join(ROOT, "bridge", "us30_bot.bat"), encoding="utf-8").read().split("\n", 1)[1]
ns = {"__name__": "us30_bot"}
exec(compile(src, "us30_bot", "exec"), ns)
Engine = ns["Engine"]


def main():
    z = np.load(os.path.join(XM_DIR, "US30Cash.npz"))
    pt = float(z["point"][0])
    t = z["t"].astype(np.int64)
    o, h, l, c = (z[k].astype(np.float64) * pt / 2 for k in "ohlc")
    s = z["s"].astype(np.float64) * pt
    today = int(dt.datetime.now(dt.timezone.utc).timestamp()) // 86400
    eng = Engine()
    trades, cur = [], None
    for i in range(len(t)):
        day, sod = int(t[i] // 86400), int(t[i] % 86400)
        if day >= today or dt.date.fromordinal(719163 + day).weekday() >= 5:
            continue
        d = eng.pos["d"] if eng.pos else 1
        seq = (o[i], l[i], h[i], c[i]) if d > 0 else (o[i], h[i], l[i], c[i])
        for mid in seq:
            act = eng.on_tick(day, sod, mid)
            if act and act[0] == "open":
                cur = (day, act[1], mid, s[i])
            elif act and act[0] == "close" and cur:
                trades.append((cur[0], cur[1] * (mid - cur[2]) - cur[3] / 2 - s[i] / 2, act[1]))
                cur = None
    days = sorted({x[0] for x in trades} | set(int(v) for v in np.unique(t // 86400) if v < today and dt.date.fromordinal(719163 + int(v)).weekday() < 5))
    n = len(days)
    seg = [days[:n // 3], days[n // 3:2 * n // 3], days[2 * n // 3:]]
    for k, sg in enumerate(seg, 1):
        tr = [x[1] for x in trades if x[0] in set(sg)]
        print(f"{k}. ay: {sum(tr):+.0f} puan, {len(tr)} işlem, kazanan %{100 * sum(v > 0 for v in tr) / max(1, len(tr)):.0f}")
    daily = {}
    for dd, v, _ in trades:
        daily[dd] = daily.get(dd, 0) + v
    eq = np.cumsum([daily.get(dd, 0) for dd in days])
    print(f"toplam {sum(x[1] for x in trades):+.0f} puan, {len(trades)} işlem, {n} gün | işlem başına {np.mean([x[1] for x in trades]):+.1f} | "
          f"kârlı gün {sum(v > 0 for v in daily.values())}/{n} | en büyük düşüş {(np.maximum.accumulate(eq) - eq).max():.0f} | en kötü gün {min(daily.values()):.0f} | "
          f"gün sonu kapanış {sum(1 for x in trades if x[2] != 'stop')}")


if __name__ == "__main__":
    main()
