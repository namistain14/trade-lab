"""Erdem 29.11: fast gold trading that could work: enter on a breakout of the last 1 or 5 minutes, only in the London
and New York opening hours, cut the loss quickly and let the profit run with a trailing stop.
First found on 5 days of 1-second data; this checks it on the last 30 and 90 trading days.

Data: Binance PAXGUSDT 1-second candles (tracks spot gold per ounce), 06:50-17:00 UTC of every weekday, downloaded
day by day and not stored. Trades: 1 ounce (0.01 lot). Entry at the next second's open plus half the spread; exits
at the trailing/initial stop, or at the open if a second gaps past it, minus 0.05 USD slippage; anything still open at
17:00 UTC closes at the last price. Sessions (UTC): 07:00-09:00 London, 13:30-16:00 New York (TR 10-12, 16:30-19).
To keep ourselves honest: settings are compared on the OLDER 2 months, then the best one is judged on the NEWEST month
(21 weekdays) it never saw. A coin-flip entry with the same exit is the yardstick.
Run: python lab/backtest_breakout_1s.py -> reports/backtest_breakout_1s.md (+ .json)
"""
import datetime as dt
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest import HOSTS  # noqa: E402

import requests  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = int(os.environ.get("BT_DAYS", "63"))   # about 3 months of weekdays
SESS = [(7 * 3600, 9 * 3600), (13 * 3600 + 1800, 16 * 3600)]
FROM, TO = 6 * 3600 + 50 * 60, 17 * 3600
SLIP = 0.05
COSTS = [0.30, 0.15, 0.10]
CONFIGS = [(w, s) for w in (60, 300) for s in (0.5, 1.0, 1.5)]


def fetch_day(day: dt.date):
    base = int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp())
    t, end = (base + FROM) * 1000, (base + TO) * 1000
    rows_all = []
    while t < end:
        for _ in range(3):
            for host in HOSTS:
                try:
                    r = requests.get(f"{host}/api/v3/klines", timeout=30, params={
                        "symbol": "PAXGUSDT", "interval": "1s", "startTime": t, "endTime": end - 1, "limit": 1000})
                    if r.status_code == 200:
                        break
                except requests.RequestException:
                    continue
            else:
                time.sleep(2)
                continue
            break
        else:
            raise RuntimeError(f"no data {day}")
        rows = r.json()
        if not rows:
            break
        rows_all += rows
        t = int(rows[-1][0]) + 1000
        time.sleep(0.08)
    # fill seconds without trades with the last close, so index = second
    n = TO - FROM
    O, H, L, C = [0.0] * n, [0.0] * n, [0.0] * n, [0.0] * n
    last = None
    k = 0
    for i in range(n):
        ts = (base + FROM + i) * 1000
        while k < len(rows_all) and int(rows_all[k][0]) < ts:
            k += 1
        if k < len(rows_all) and int(rows_all[k][0]) == ts:
            row = rows_all[k]
            O[i], H[i], L[i], C[i] = float(row[1]), float(row[2]), float(row[3]), float(row[4])
            last = C[i]
        else:
            if last is None:
                nxt = next((float(x[1]) for x in rows_all[k:k + 1]), None)
                if nxt is None:
                    return None
                last = nxt
            O[i] = H[i] = L[i] = C[i] = last
    return O, H, L, C


def in_sess(i):
    s = FROM + i
    return any(a <= s < b for a, b in SESS)


def breakout(C, w):
    def f(i):
        if i < w + 2:
            return 0
        seg = C[i - w - 1:i - 1]
        hi, lo = max(seg), min(seg)
        return 1 if C[i - 1] > hi else (-1 if C[i - 1] < lo else 0)
    return f


def run(data, sig, cost, stop, trail):
    O, H, L, C = data
    half, n = cost / 2, len(C)
    i, out = 1, []
    while i < n:
        if not in_sess(i):
            i += 1
            continue
        d = sig(i)
        if d == 0:
            i += 1
            continue
        e = O[i] + half if d > 0 else O[i] - half
        best, j, res = 0.0, i, None
        while j < n:
            sl = max(-stop, best - trail)
            op = (O[j] - half - e) if d > 0 else (e - O[j] - half)
            adv = (L[j] - half - e) if d > 0 else (e - H[j] - half)
            if op <= sl:
                res = op - SLIP
                break
            if adv <= sl:
                res = sl - SLIP
                break
            best = max(best, (H[j] - half - e) if d > 0 else (e - L[j] - half))
            j += 1
        if res is None:   # still open at 17:00 UTC
            res = (C[-1] - half - e) if d > 0 else (e - C[-1] - half)
            out.append(res)
            break
        out.append(res)
        i = j + 1
    return out


def main():
    end = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
    days = []
    d = end
    while len(days) < DAYS:
        if d.weekday() < 5:
            days.append(d)
        d -= dt.timedelta(days=1)
    days.reverse()
    per = []   # one row per day: {day, results{key: [net, trades, wins]}}
    for day in days:
        try:
            data = fetch_day(day)
        except Exception as e:  # noqa: BLE001
            print(day, "atlandı:", e, flush=True)
            continue
        if data is None:
            print(day, "veri yok", flush=True)
            continue
        C = data[3]
        res = {}
        for cost in COSTS:
            for w, s in CONFIGS:
                o = run(data, breakout(C, w), cost, s, s)
                res[f"{cost}|{w}|{s}"] = [round(sum(o), 2), len(o), sum(x > 0 for x in o)]
            rng = random.Random(day.toordinal())
            o = run(data, lambda i: rng.choice((1, -1)), cost, 1.0, 1.0)
            res[f"{cost}|coin|1.0"] = [round(sum(o), 2), len(o), sum(x > 0 for x in o)]
        per.append({"day": day.isoformat(), "move": round(C[-1] - C[0], 2), "res": res})
        best = max((v[0], k) for k, v in res.items() if k.startswith("0.3|"))
        print(day, f"altın {C[-1] - C[0]:+.1f}", "0,30 masrafta en iyi", best, flush=True)
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    with open(os.path.join(ROOT, "reports", "backtest_breakout_1s.json"), "w") as f:
        json.dump({"days": per}, f, separators=(",", ":"))

    keys = list(per[0]["res"].keys())
    n = len(per)
    last30, first = per[-21:], per[:-21]

    def summ(rows, k):
        net = sum(r["res"][k][0] for r in rows)
        tr = sum(r["res"][k][1] for r in rows)
        win = sum(r["res"][k][2] for r in rows)
        pos = sum(r["res"][k][0] > 0 for r in rows)
        worst = min(r["res"][k][0] for r in rows)
        return net, tr, win, pos, worst

    def name(k):
        c, w, s = k.split("|")
        e = "yazı-tura" if w == "coin" else f"{int(w) // 60} dk kırılımı"
        return f"masraf {float(c):.2f} $ · {e} · stop/takip {float(s):.1f} $"

    md = [f"# Altın: kırılım + takip eden stop, saniyelik test ({per[0]['day']} – {per[-1]['day']}, {n} iş günü)", "",
          "1 ons (0,01 lot). İşlem saatleri TR 10:00–12:00 ve 16:30–19:00. Stop kayması 0,05 $. "
          "Ayar, önceki 2 ayda seçildi ve son 1 ayda (hiç görmediği günlerde) sınandı.", ""]
    for cost in COSTS:
        ks = [k for k in keys if k.startswith(f"{cost}|") and "|coin|" not in k]
        pick = max(ks, key=lambda k: summ(first, k)[0]) if first else ks[0]
        md += [f"## Masraf {cost:.2f} $ — önceki 2 ayda en iyi ayar: {name(pick)}", "",
               "| Dönem | Net $ (1 ons) | İşlem | Kazanma % | Kârlı gün | En kötü gün $ |", "|---|---|---|---|---|---|"]
        for label, rows in (("Önceki 2 ay (ayar burada seçildi)", first), ("Son 1 ay (hiç görmediği)", last30), (f"Son 3 ay toplam ({n} iş günü)", per)):
            if not rows:
                continue
            net, tr, win, pos, worst = summ(rows, pick)
            md.append(f"| {label} | {net:+.1f} | {tr} | {100 * win / max(1, tr):.1f} | {pos}/{len(rows)} | {worst:+.1f} |")
        cn = summ(per, f"{cost}|coin|1.0")
        md += ["", f"Kıyas, aynı çıkışla yazı-tura girişi, tüm günler: {cn[0]:+.1f} $ ({cn[3]}/{n} kârlı gün).", ""]
    md += ["## Tüm ayarlar: son 1 ay ve son 3 ay", "", "| Ayar | Son 1 ay net $ | Kârlı gün (1 ay) | Son 3 ay net $ | Kârlı gün (3 ay) |", "|---|---|---|---|---|"]
    for k in keys:
        a, b = summ(last30, k), summ(per, k)
        md.append(f"| {name(k)} | {a[0]:+.1f} | {a[3]}/{len(last30)} | {b[0]:+.1f} | {b[3]}/{n} |")
    with open(os.path.join(ROOT, "reports", "backtest_breakout_1s.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
