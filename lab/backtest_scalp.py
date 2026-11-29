"""Gold scalping test (Erdem 29.11): "close at +1-2 USD, no stop" and the social-media style of stacking many
positions, versus the same idea WITH a stop. One year of 1-minute gold prices (Binance PAXGUSDT, which tracks
spot gold 1:1 per ounce), a 100 USD account, an XM-like cost model:
  - spread 0.30 USD per ounce (paid once per round trip), no commission, swap ignored (this flatters "no stop")
  - leverage 1:1000, stop-out when equity falls to 20% of the used margin; smallest size 0.01 lot = 1 ounce
  - entry at the next candle's open; if a candle reaches both the target and the stop/ruin level, the bad side
    counts first (conservative, same as the bots)
Direction: "momentum" (the way price went in the last 15 minutes) and, as a control, a coin flip.
Two views: (1) 30-day windows starting every 5 days, each from 100 USD; (2) the whole year in one go, refilling
100 USD every time the account is wiped out.

Run: python lab/backtest_scalp.py   -> reports/backtest_scalp_gold.md (+ .json)
"""
import datetime as dt
import json
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest import HOSTS  # noqa: E402

import requests  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = int(os.environ.get("BT_DAYS", "365"))
START = 100.0
SPREAD = float(os.environ.get("BT_SPREAD", "0.30"))
HALF = SPREAD / 2
LEV, STOP_OUT = 1000.0, 0.20
MIN_OZ = 1.0
WINDOW_MIN, STEP_MIN = 30 * 1440, 5 * 1440

SCENARIOS = {
    # name: (size rule, take-profit USD per ounce net of spread, stop USD per ounce or None)
    "Senin yöntemin: 1 ons (0,01 lot), +1 $ kârda kapat, stop yok": ("fixed1", 1.0, None),
    "Senin yöntemin: 1 ons, +2 $ kârda kapat, stop yok": ("fixed1", 2.0, None),
    "Video tarzı: izin verilen en büyük pozisyon, ons başına +0,35 $ kârda kapat, stop yok": ("max", 0.35, None),
    "Stoplu küçük kâr: 1 ons, +1,5 $ kâr / −1,5 $ stop": ("fixed1", 1.5, 1.5),
    "Stoplu, kâr stopun 2 katı: 1 ons, +2 $ kâr / −1 $ stop": ("fixed1", 2.0, 1.0),
}


def fetch_1m(days: int) -> list[tuple]:
    end = int(time.time() * 1000)
    t = end - days * 86_400_000
    out = []
    while t < end:
        for host in HOSTS:
            try:
                r = requests.get(f"{host}/api/v3/klines", timeout=30,
                                 params={"symbol": "PAXGUSDT", "interval": "1m", "startTime": t, "limit": 1000})
                if r.status_code == 200:
                    break
            except requests.RequestException:
                continue
        else:
            raise RuntimeError("no data")
        rows = r.json()
        if not rows:
            break
        for k in rows:
            if int(k[6]) < end:
                out.append((int(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4])))
        t = int(rows[-1][0]) + 60_000
        time.sleep(0.12)
    return out


def tradable(ts: int) -> bool:
    """Spot gold trades Monday 00:00 to Friday ~21:00 UTC; PAXG also trades at the weekend, which we skip."""
    d = dt.datetime.fromtimestamp(ts / 1000, dt.timezone.utc)
    return d.weekday() < 4 or (d.weekday() == 4 and d.hour < 20)


def simulate(C, i0, i1, size_rule, tp, sl, direction, rng, refill=False):
    """Returns dict with end balance, ruin count, trades, wins, max drawdown, worst trade."""
    bal, ruins, trades, wins, refills = START, 0, 0, 0, 0
    peak, maxdd, worst = START, 0.0, 0.0
    i = max(i0, 16)
    n = i1
    while i < n:
        t, o, h, l, c = C[i]
        if not tradable(t):
            i += 1
            continue
        if bal < MIN_OZ * o / LEV / 0.9 + 1:   # cannot even open the smallest size: account is dead
            ruins += 1
            if not refill:
                return {"end": bal, "ruined": True, "trades": trades, "wins": wins, "maxdd": maxdd, "worst": worst,
                        "ruins": ruins, "refills": refills}
            bal, peak, refills = START, START, refills + 1
        # direction
        if direction == "momentum":
            mv = C[i - 1][4] - C[i - 16][4]
            if mv == 0:
                i += 1
                continue
            long_ = mv > 0
        else:
            long_ = rng.random() < 0.5
        oz = MIN_OZ if size_rule == "fixed1" else int(0.8 * bal * LEV / o)   # 'max' = 80% of what 1:1000 allows
        oz = max(MIN_OZ, float(oz))
        entry = o + HALF if long_ else o - HALF
        margin = oz * o / LEV
        ruin_eq = STOP_OUT * margin
        # walk forward until take-profit, stop or stop-out
        j, closed = i, None
        while j < n:
            tj, oj, hj, lj, cj = C[j]
            # adverse side first
            adv = lj if long_ else hj
            pnl_adv = ((adv - HALF) - entry) * oz if long_ else (entry - (adv + HALF)) * oz
            eq_adv = bal + pnl_adv
            if peak - eq_adv > maxdd:
                maxdd = peak - eq_adv
            if sl is not None and pnl_adv <= -sl * oz:
                # gap past the stop at the open fills at the open
                pnl_open = ((oj - HALF) - entry) * oz if long_ else (entry - (oj + HALF)) * oz
                closed = min(-sl * oz, pnl_open) if j > i else -sl * oz
                break
            if eq_adv <= ruin_eq:
                closed = pnl_adv          # stop-out at the worst price of the minute
                break
            fav = hj if long_ else lj
            pnl_fav = ((fav - HALF) - entry) * oz if long_ else (entry - (fav + HALF)) * oz
            if pnl_fav >= tp * oz:
                closed = tp * oz
                break
            j += 1
        if closed is None:   # window ended with the trade open: close at the last price
            last = C[n - 1][4]
            closed = ((last - HALF) - entry) * oz if long_ else (entry - (last + HALF)) * oz
        bal = max(0.0, bal + closed)    # negative-balance protection
        trades += 1
        wins += closed > 0
        worst = min(worst, closed)
        peak = max(peak, bal)
        i = j + 1
    return {"end": bal, "ruined": False, "trades": trades, "wins": wins, "maxdd": maxdd, "worst": worst,
            "ruins": ruins, "refills": refills}


def main():
    C = fetch_1m(DAYS)
    print("candles", len(C), flush=True)
    first = dt.datetime.fromtimestamp(C[0][0] / 1000).strftime("%d.%m.%Y")
    last = dt.datetime.fromtimestamp(C[-1][0] / 1000).strftime("%d.%m.%Y")
    rng = random.Random(42)
    res = {}
    for name, (size, tp, sl) in SCENARIOS.items():
        res[name] = {}
        for direction in ("momentum", "random"):
            wins = []
            k = 16
            while k + WINDOW_MIN <= len(C):
                wins.append(simulate(C, k, k + WINDOW_MIN, size, tp, sl, direction, rng))
                k += STEP_MIN
            year = simulate(C, 16, len(C), size, tp, sl, direction, rng, refill=True)
            ends = [w["end"] for w in wins]
            tr = sum(w["trades"] for w in wins)
            res[name][direction] = {
                "windows": len(wins),
                "ruined_pct": round(100 * sum(w["ruined"] for w in wins) / len(wins), 1),
                "profit_pct": round(100 * sum(e > START for e in ends) / len(wins), 1),
                "median_end": round(statistics.median(ends), 2),
                "avg_end": round(statistics.mean(ends), 2),
                "win_rate": round(100 * sum(w["wins"] for w in wins) / max(1, tr), 1),
                "trades_per_day": round(tr / len(wins) / 30, 1),
                "median_maxdd": round(statistics.median(w["maxdd"] for w in wins), 2),
                "worst_trade": round(min(w["worst"] for w in wins), 2),
                "year_refills": year["refills"], "year_end": round(year["end"], 2), "year_trades": year["trades"],
                "year_net": round(year["end"] - START - year["refills"] * START, 2),
            }
            print(name, direction, res[name][direction], flush=True)
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    with open(os.path.join(ROOT, "reports", "backtest_scalp_gold.json"), "w") as f:
        json.dump({"period": [first, last], "spread": SPREAD, "results": res}, f, indent=1, ensure_ascii=False)
    md = [f"# Altın 'küçük kârda kapat' testi ({first} – {last}, 1 dakikalık fiyat, 100 $ hesap)", "",
          f"Spread ons başına {SPREAD} $, kaldıraç 1:1000, stop-out %20, swap yok sayıldı. Yön: son 15 dakikanın yönü (kontrol: yazı-tura).", "",
          "| Senaryo | Yön | 30 günde batma % | 30 günü kârla bitirme % | 30 gün sonu medyan $ | Kazanma % | Günlük işlem | En kötü tek işlem $ | 1 yılda kaç kez sıfırlandı | 1 yıl net $ (yeniden yatırılanlar düşülmüş) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for name, by in res.items():
        for d, r in by.items():
            md.append(f"| {name} | {'son 15 dk yönü' if d == 'momentum' else 'yazı-tura'} | {r['ruined_pct']} | {r['profit_pct']} | "
                      f"{r['median_end']} | {r['win_rate']} | {r['trades_per_day']} | {r['worst_trade']} | {r['year_refills']} | {r['year_net']} |")
    with open(os.path.join(ROOT, "reports", "backtest_scalp_gold.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
