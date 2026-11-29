"""Erdem 29.11: "close as soon as it is in profit, close as soon as it is in loss, again and again; read the candles
perfectly to pick buy or sell". Tested on 1-second gold prices (reports/candles_PAXGUSDT_<day>_1s.json).

Rule: open, then close as soon as the trade's own P/L (after the 0.30 USD spread) reaches +M or -M, then open again.
Every trade starts at -0.30 (the spread), so for M <= 0.30 the loss side is hit at once; for bigger M the price has to
move M+0.30 our way to win but only M-0.30 against us to lose. Win and loss are equal, so break-even is a 50% win
rate. Direction signals: common "read the candles" rules plus a coin flip as the yardstick.
Run: python lab/backtest_flip.py  -> prints a table and writes reports/backtest_flip_gold.md
"""
import glob
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPREAD = 0.30
HALF = SPREAD / 2
MOVES = [0.10, 0.25, 0.50, 1.00, 2.00]
TRADING = (0, 21 * 3600 + 55 * 60)   # UTC seconds of the day when spot gold trades on a Friday-like day


def load():
    days = []
    for p in sorted(glob.glob(os.path.join(ROOT, "reports", "candles_PAXGUSDT_*_1s.json"))):
        d = json.load(open(p))
        c = d["candles"]
        days.append((d["day"], [x[1] for x in c], [x[2] for x in c], [x[3] for x in c], [x[4] for x in c]))
    return days


def ema(xs, n):
    k, e, out = 2 / (n + 1), xs[0], []
    for x in xs:
        e = x * k + e * (1 - k)
        out.append(e)
    return out


def signals(C):
    e10, e60 = ema(C, 10), ema(C, 60)
    rng = random.Random(7)

    def mom(n):
        return lambda i: (C[i - 1] > C[i - 1 - n]) - (C[i - 1] < C[i - 1 - n])

    def rev(n):
        return lambda i: -mom(n)(i)

    def candle1m(i):  # colour of the last closed 1-minute candle
        k = (i // 60) * 60
        if k < 60:
            return 0
        return (C[k - 1] > C[k - 60]) - (C[k - 1] < C[k - 60])

    return {
        "yazı-tura": lambda i: rng.choice((1, -1)),
        "son 5 sn yönü": mom(5),
        "son 15 sn yönü": mom(15),
        "son 60 sn yönü": mom(60),
        "son 5 dk yönü": mom(300),
        "son 60 sn tersine": rev(60),
        "hızlı/yavaş ortalama (10 sn / 60 sn)": lambda i: (e10[i - 1] > e60[i - 1]) - (e10[i - 1] < e60[i - 1]),
        "son 1 dk mumunun rengi": candle1m,
    }


def run(day, sig, M):
    _, O, H, L, C = day
    n = min(len(C), TRADING[1])
    i, wins, losses, net = 301, 0, 0, 0.0
    while i < n:
        d = sig(i)
        if d == 0:
            i += 1
            continue
        e = O[i] + HALF if d > 0 else O[i] - HALF        # pay half the spread on entry
        tp = e + d * M
        sl = e - d * M
        j = i
        res = None
        while j < n:
            bid_l, ask_h = L[j] - HALF, H[j] + HALF          # exits pay the other half
            if d > 0:
                if bid_l <= sl:
                    res = -M - 0.0
                    break
                if H[j] - HALF >= tp:
                    res = M
                    break
            else:
                if ask_h >= sl:
                    res = -M
                    break
                if L[j] + HALF <= tp:
                    res = M
                    break
            j += 1
        if res is None:
            break
        # res is the move between entry and exit prices, both already including the spread
        if res > 0:
            wins += 1
        else:
            losses += 1
        net += res
        i = j + 1
    return wins, losses, net


def main():
    days = load()
    rows = []
    for M in MOVES:
        be = 50.0
        for name in signals(days[0][4]):
            W = Lo = 0
            net = 0.0
            for day in days:
                w, l_, nt = run(day, signals(day[4])[name], M)
                W, Lo, net = W + w, Lo + l_, net + nt
            n = W + Lo
            rows.append((M, name, n, 100 * W / max(1, n), be, net / len(days), net / max(1, n)))
            print(f"M={M:.2f} {name:38s} işlem {n:6d}  kazanma %{100 * W / max(1, n):5.1f}  başabaş %{be:5.1f}  "
                  f"günlük net {net / len(days):8.2f} $  işlem başı {net / max(1, n):6.3f} $", flush=True)
    md = [f"# Altın: 'artıya geçince kapat, eksiye geçince kapat' testi ({', '.join(d[0] for d in days)}, 1 saniyelik fiyat)", "",
          "1 ons (0,01 lot), spread 0,30 $. İşlemin kendi kâr/zararı +M ya da −M olunca kapat, hemen yenisini aç. Kazanç ve kayıp eşit, yani kâr için %50'den fazla kazanmak gerekir.", "",
          "| Kapatma eşiği M | Yön kuralı | İşlem | Kazanma % | Günlük net $ (1 ons) | İşlem başı $ |",
          "|---|---|---|---|---|---|"]
    for M, name, n, wr, be, d, per in rows:
        md.append(f"| {M:.2f} $ | {name} | {n} | {wr:.1f} | {d:.2f} | {per:.3f} |")
    with open(os.path.join(ROOT, "reports", "backtest_flip_gold.md"), "w") as f:
        f.write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
