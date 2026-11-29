"""Erdem 29.11: XM takes about 0.30 USD per ounce, so tune the take-profit and stop for THAT cost.
Same data and rules as backtest_breakout_1s.py (1-second gold, London + New York opening hours, 1 ounce, stop
slippage 0.05), but many exit settings: trailing stops of different sizes, and fixed take-profit + stop pairs.
Settings are ranked on the older 2 months and the winners are judged on the newest month they never saw.
Then: start with 50 USD and grow the size with the account (0.01 lot per X USD of balance, at most 0.20 lot).
Run: python lab/backtest_breakout_tune.py -> reports/backtest_breakout_tune.md (+ .json)
"""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_breakout_1s as bb  # noqa: E402

ROOT = bb.ROOT
COST = float(os.environ.get("BT_COST", "0.30"))
DAYS = int(os.environ.get("BT_DAYS", "63"))
WINDOWS = [60, 180, 300, 600, 900]
EXITS = ([("trail", 0.5, 0.5), ("trail", 0.5, 1.0), ("trail", 1.0, 0.5)] +
         [("trail", s, t) for s in (1.0, 2.0, 3.0) for t in (1.0, 2.0, 3.0)] +
         [("fixed", s, tp) for s in (1.0, 1.5, 2.0, 3.0) for tp in (1.5, 2.0, 3.0, 4.0, 6.0) if tp >= s])
CAP_OZ = 20   # 0.20 lot


def run(data, sig, cost, kind, stop, x):
    """kind 'trail': stop then trail x behind the best price; 'fixed': stop and take-profit x."""
    O, H, L, C = data
    half, n = cost / 2, len(C)
    i, out = 1, []
    while i < n:
        if not bb.in_sess(i):
            i += 1
            continue
        d = sig(i)
        if d == 0:
            i += 1
            continue
        e = O[i] + half if d > 0 else O[i] - half
        best, j, res = 0.0, i, None
        while j < n:
            sl = max(-stop, best - x) if kind == "trail" else -stop
            op = (O[j] - half - e) if d > 0 else (e - O[j] - half)
            adv = (L[j] - half - e) if d > 0 else (e - H[j] - half)
            if op <= sl:
                res = op - bb.SLIP
                break
            if adv <= sl:
                res = sl - bb.SLIP
                break
            fav = (H[j] - half - e) if d > 0 else (e - L[j] - half)
            if kind == "fixed" and fav >= x:
                res = x
                break
            best = max(best, fav)
            j += 1
        if res is None:
            out.append((C[-1] - half - e) if d > 0 else (e - C[-1] - half))
            break
        out.append(res)
        i = j + 1
    return out


def key(w, kind, s, x):
    return f"{w}|{kind}|{s}|{x}"


def label(k):
    w, kind, s, x = k.split("|")
    ent = f"{int(w) // 60} dk kırılımı"
    ex = f"stop {float(s):g} $, kârı {float(x):g} $ geriden takip" if kind == "trail" else f"stop {float(s):g} $, kâr al {float(x):g} $"
    return f"{ent} · {ex}"


def grow(rows, k, per_usd, start=50.0, cap=CAP_OZ):
    bal, peak, dd, months, maxoz, worst = start, start, 0.0, {}, 1, 0.0
    for r in rows:
        oz = min(cap, max(1, int(bal // per_usd)))
        pnl = r["res"][k][0] * oz
        bal = max(0.0, bal + pnl)
        worst = min(worst, pnl)
        maxoz = max(maxoz, oz)
        peak = max(peak, bal)
        dd = max(dd, (peak - bal) / peak)
        months[r["day"][:7]] = bal
        if bal < 5:   # cannot even open 0.01 lot any more: the account is gone
            bal = 0.0
            months[r["day"][:7]] = 0.0
            break
    return bal, dd, months, maxoz, worst


def main():
    end = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
    days, d = [], end
    while len(days) < DAYS:
        if d.weekday() < 5:
            days.append(d)
        d -= dt.timedelta(days=1)
    days.reverse()
    per = []
    for day in days:
        try:
            data = bb.fetch_day(day)
        except Exception as e:  # noqa: BLE001
            print(day, "atlandı:", e, flush=True)
            continue
        if data is None:
            continue
        C = data[3]
        res = {}
        for w in WINDOWS:
            sig = bb.breakout(C, w)
            for kind, s, x in EXITS:
                o = run(data, sig, COST, kind, s, x)
                res[key(w, kind, s, x)] = [round(sum(o), 2), len(o), sum(v > 0 for v in o)]
        per.append({"day": day.isoformat(), "res": res})
        top = max(res.items(), key=lambda kv: kv[1][0])
        print(day, "en iyi", top[0], top[1], flush=True)
    with open(os.path.join(ROOT, "reports", "backtest_breakout_tune.json"), "w") as f:
        json.dump({"cost": COST, "days": per}, f, separators=(",", ":"))

    keys = list(per[0]["res"].keys())
    train, test = per[:-21], per[-21:]

    def s(rows, k):
        net = sum(r["res"][k][0] for r in rows)
        tr = sum(r["res"][k][1] for r in rows)
        win = sum(r["res"][k][2] for r in rows)
        pos = sum(r["res"][k][0] > 0 for r in rows)
        return net, tr, win, pos

    ranked = sorted(keys, key=lambda k: s(train, k)[0], reverse=True)
    md = [f"# Altın kırılım: {COST:.2f} $ masrafa göre kâr al / stop ayarı ({per[0]['day']} – {per[-1]['day']}, {len(per)} iş günü)", "",
          "1 ons (0,01 lot) başına. TR 10:00–12:00 ve 16:30–19:00. Stop kayması 0,05 $. Sıralama önceki 2 aya göre; son 1 ay hiç görülmedi.", "",
          "| Sıra | Ayar | Önceki 2 ay $ | Son 1 ay $ (hiç görmediği) | Kârlı gün (son 1 ay) | 3 ay toplam $ | Günlük işlem | Kazanma % |",
          "|---|---|---|---|---|---|---|---|"]
    for i, k in enumerate(ranked[:15], 1):
        a, b, c = s(train, k), s(test, k), s(per, k)
        md.append(f"| {i} | {label(k)} | {a[0]:+.1f} | {b[0]:+.1f} | {b[3]}/{len(test)} | {c[0]:+.1f} | {c[1] / len(per):.0f} | {100 * c[2] / max(1, c[1]):.1f} |")
    md += ["", f"En kötü 5 ayar (önceki 2 ay): " + "; ".join(f"{label(k)} {s(train, k)[0]:+.0f} $" for k in ranked[-5:]), ""]
    best = ranked[0]
    md += [f"## 50 $ ile başla, hesap büyüdükçe lotu büyüt (en fazla 0,20 lot) — ayar: {label(best)}", "",
           "| Büyütme kuralı | Ay sonu bakiyeleri | 3 ay sonra | En büyük düşüş | En kötü gün | En büyük lot |", "|---|---|---|---|---|---|"]
    for per_usd in (50, 100, 200, None):
        if per_usd is None:
            bal, dd, months, maxoz, worst = grow(per, best, 10 ** 12)
            name = "büyütme yok (hep 0,01 lot)"
        else:
            bal, dd, months, maxoz, worst = grow(per, best, per_usd)
            name = f"her {per_usd} $ için 0,01 lot"
        md.append(f"| {name} | {' → '.join(f'{v:,.0f} $' for v in months.values())} | {bal:,.0f} $ | %{100 * dd:.0f} | {worst:+,.0f} $ | {maxoz / 100:.2f} |")
    with open(os.path.join(ROOT, "reports", "backtest_breakout_tune.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
