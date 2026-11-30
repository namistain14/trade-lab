"""Erdem 30.11: fast serial trading where take-profit and stop are set as multiples of the spread. XM's own gold
prices (per second) and spread, 0.01 lot (1 ounce), account 100 USD.
Entry: last close breaks the previous 1-minute high/low (serial), TR 10-12 and 16:30-19; a coin-flip entry as yardstick.
Exit: NET profit target = a x spread, NET stop = b x spread (spread already paid inside both numbers).
Stop inside a second fills at that second's worst price; a gap fills at the open.
Run: XM_DIR=... python lab/backtest_spread_stops.py -> reports/backtest_spread_stops.md
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_multi as m  # noqa: E402
import backtest_xm as bx  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = os.environ.get("BT_KEY", "GOLD")
MULT = [2, 3, 5, 10, 20]
START = 100.0


def run(data, sig, sp, tp_net, sl_net):
    O, H, L, C = data
    n, i, out = len(C), 1, []
    tp, sl = tp_net + sp, sl_net - sp          # distances on the mid price
    while i < n:
        if not m.IN[i]:
            i += 1
            continue
        d = sig(i)
        if d == 0:
            i += 1
            continue
        e, j, res = O[i], i, None
        while j < n:
            if d > 0:
                op, adv, fav = O[j] - e, L[j] - e, H[j] - e
            else:
                op, adv, fav = e - O[j], e - H[j], e - L[j]
            if op <= -sl:
                res = op
                break
            if adv <= -sl:
                res = adv
                break
            if fav >= tp:
                res = tp
                break
            j += 1
        if res is None:
            out.append(((C[-1] - e) if d > 0 else (e - C[-1])) - sp)
            break
        out.append(res - sp)
        i = j + 1
    return out


def main():
    z = np.load(os.path.join(bx.XM_DIR, KEY + ".npz"))
    days = [x for x in bx.days_of(z)]
    md = [f"# Kâr al ve stop spread'e göre: seri işlem, XM altın ({days[0][0]} – {days[-1][0]}, {len(days)} iş günü)", "",
          "0,01 lot (1 ons), hesap 100 $. Giriş: 1 dakikalık kırılım, TR 10:00–12:00 ve 16:30–19:00. "
          "Kâr al ve stop NET (spread ödendikten sonra) spread'in katı olarak. Hesap 5 $'ın altına inerse bitti sayılır.", "",
          "| Kâr al | Stop | İşlem/gün | Kazanan % | Başabaş için gereken % | 3 ay net $ | 100 $ ne oldu | Yazı-tura girişle 3 ay net $ |", "|---|---|---|---|---|---|---|---|"]
    for a in MULT:
        for b in MULT:
            tot, coin = [], []
            bal, dead = START, None
            for date, data, sp, _ in days:
                sp = sp or 0.55
                sg = m.signals(data[3], 60)
                o = run(data, sg.__getitem__, sp, a * sp, b * sp)
                rng = random.Random(date.toordinal())
                coin += run(data, lambda i: rng.choice((1, -1)), sp, a * sp, b * sp)
                tot += o
                if dead is None:
                    for v in o:
                        bal += v
                        if bal < 5:
                            dead = date
                            break
            win = 100 * sum(v > 0 for v in tot) / max(1, len(tot))
            fate = f"{dead.strftime('%d.%m')} günü bitti" if dead else f"{bal:.0f} $"
            md.append(f"| {a} × spread | {b} × spread | {len(tot) / len(days):.0f} | {win:.0f} | {100 * b / (a + b):.0f} | {sum(tot):+,.0f} | {fate} | {sum(coin):+,.0f} |")
            print(md[-1], flush=True)
    with open(os.path.join(ROOT, "reports", f"backtest_spread_stops{'' if KEY == 'GOLD' else '_' + KEY}.md"), "w") as f:
        f.write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
