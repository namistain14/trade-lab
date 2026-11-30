"""Erdem 30.11: "find a fast-trading strategy that makes money". Wide search on XM's OWN 3 months of prices and spreads
(files from bridge/xm_veri.bat, not stored in the repo). 1-minute bars built from the per-second data, server hours 08-21.

Families (signal at a bar's close, entry at the next bar's open, one position at a time, flat at the end of the day):
  mom   : close breaks the high/low of the previous w minutes -> trade WITH the move
  fade  : same event -> trade AGAINST the move
  zfade : close is k standard deviations away from its w-minute average -> trade back toward the average
  ztrend: same event -> trade with it
Exits: stop 0.5/1/2 R; target 0.5/1/2 R or none (then the stop trails). R = the market's median 15-minute range.
Entry hours (server time): all, London 10-12, midday 12-16:30, New York 16:30-19, evening 19-21.
Costs: XM's real spread at the entry minute is charged on every trade; stop exits lose another 0.01 R; if stop and
target are both inside one minute the stop is assumed first; a gap past the stop fills at the open.
Honesty: 3 periods. A setting must make money (after spread) in month 1 AND month 2 with >= 40 trades each; only
then is it looked at in month 3, which played no part in choosing it.
Run: XM_DIR=... python lab/search_xm.py -> reports/search_xm.md (+ .json)
"""
import datetime as dt
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest_xm import NAMES, DST_END  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XM_DIR = os.environ.get("XM_DIR", "xm_veri")
SCALE = float(os.environ.get("XM_SCALE", "1"))   # what-if: multiply XM's spread (e.g. 0.29 = a raw-spread account)
ONLY = [x for x in os.environ.get("XM_ONLY", "").split(",") if x]
H0, H1 = 8, 21
NB = (H1 - H0) * 60
SESS = {"tüm gün": (0, NB), "Londra 10-12": (120, 240), "öğlen 12-16:30": (240, 510), "New York 16:30-19": (510, 660), "akşam 19-21": (660, NB)}
SESS_TR = {"tüm gün": "tüm gün", "Londra 10-12": "TR 11–13 (kışın)", "öğlen 12-16:30": "TR 13–17:30", "New York 16:30-19": "TR 17:30–20", "akşam 19-21": "TR 20–22"}
WINS = [5, 15, 30, 60, 120]
ZW, ZK = [20, 60, 120], [2.0, 3.0]
STOPS, TARGETS = [0.5, 1.0, 2.0], [0.5, 1.0, 2.0, None]
SLIP_R = 0.01


def load(key):
    z = np.load(os.path.join(XM_DIR, key + ".npz"))
    pt = float(z["point"][0])
    t = z["t"].astype(np.int64)                     # server-time seconds
    day, sod = t // 86400, t % 86400
    o, h, l, c = (z[k].astype(np.float64) * pt / 2 for k in "ohlc")
    s = z["s"].astype(np.float64) * pt
    today = int(dt.datetime.now(dt.timezone.utc).timestamp()) // 86400
    out = []
    for d in np.unique(day):
        date = dt.date(1970, 1, 1) + dt.timedelta(days=int(d))
        if date.weekday() >= 5 or d >= today:
            continue
        sel = (day == d) & (sod >= H0 * 3600) & (sod < H1 * 3600)
        if sel.sum() < 3000:
            continue
        b = ((sod[sel] - H0 * 3600) // 60).astype(int)
        st = np.flatnonzero(np.diff(b, prepend=-1))
        bi = b[st]
        O = np.full(NB, np.nan); H = O.copy(); L = O.copy(); C = O.copy(); S = O.copy()
        O[bi] = o[sel][st]
        C[bi] = c[sel][np.r_[st[1:] - 1, sel.sum() - 1]]
        H[bi] = np.maximum.reduceat(h[sel], st)
        L[bi] = np.minimum.reduceat(l[sel], st)
        S[bi] = np.add.reduceat(s[sel], st) / np.diff(np.r_[st, sel.sum()])
        # forward-fill empty minutes with the last close
        last, lasts = None, None
        for i in range(NB):
            if np.isnan(C[i]):
                if last is None:
                    continue
                O[i] = H[i] = L[i] = C[i] = last
                S[i] = lasts
            else:
                last, lasts = C[i], S[i]
        if np.isnan(C).sum() > 60:
            continue
        first = int(np.flatnonzero(~np.isnan(C))[0])
        for a in (O, H, L, C, S):
            a[:first] = a[first]
        out.append((date, O, H, L, C, S * SCALE))
    return out


def roll_max(a, w):
    out = np.full(len(a), np.nan)
    sw = np.lib.stride_tricks.sliding_window_view(a, w)
    out[w - 1:] = sw.max(axis=1)
    return out


def signals(day):
    _, O, H, L, C, S = day
    sig = {}
    for w in WINS:
        hi = roll_max(H, w)
        lo = -roll_max(-L, w)
        s = np.zeros(NB, dtype=np.int8)
        s[1:][C[1:] > hi[:-1]] = 1
        s[1:][C[1:] < lo[:-1]] = -1
        sig[f"mom|{w}"] = s
        sig[f"fade|{w}"] = -s
    for w in ZW:
        sw = np.lib.stride_tricks.sliding_window_view(C, w)
        mu = np.full(NB, np.nan); sd = mu.copy()
        mu[w - 1:], sd[w - 1:] = sw.mean(axis=1), sw.std(axis=1)
        zc = (C - mu) / np.where(sd > 0, sd, np.nan)
        for k in ZK:
            s = np.zeros(NB, dtype=np.int8)
            s[zc > k] = -1
            s[zc < -k] = 1
            sig[f"zfade|{w}|{k}"] = s
            sig[f"ztrend|{w}|{k}"] = -s
    return sig


def sim(day, s, lo_b, hi_b, stop, target, slip):
    """Returns net results per trade (spread and slippage paid)."""
    _, O, H, L, C, S = day
    out = []
    cand = np.flatnonzero(s[lo_b:hi_b]) + lo_b
    i_free = 0
    for i in cand:
        e_i = i + 1
        if e_i < i_free or e_i >= NB:
            continue
        d = int(s[i])
        e = O[e_i]
        cost = S[e_i]
        best = 0.0
        res = None
        j = e_i
        while j < NB:
            sl = -stop if target is not None else max(-stop, best - stop)
            if d > 0:
                op, adv, fav = O[j] - e, L[j] - e, H[j] - e
            else:
                op, adv, fav = e - O[j], e - H[j], e - L[j]
            if op <= sl:
                res = op - slip
                break
            if adv <= sl:
                res = sl - slip
                break
            if target is not None and fav >= target:
                res = target
                break
            if fav > best:
                best = fav
            j += 1
        if res is None:
            j = NB - 1
            res = (C[j] - e) if d > 0 else (e - C[j])
        out.append(res - cost)
        i_free = j + 1
    return out


def main():
    report, found = [], []
    for key, name in NAMES:
        fp = os.path.join(XM_DIR, key + ".npz")
        if not os.path.exists(fp) or (ONLY and key not in ONLY):
            continue
        days = load(key)
        n = len(days)
        if n < 45:
            continue
        R = float(np.median([d[2][a:a + 15].max() - d[3][a:a + 15].min() for d in days[:5] for a in range(0, NB, 15)]))
        spread = float(np.median([np.median(d[5]) for d in days]))
        cut1, cut2 = n // 3, 2 * n // 3
        sigs = [signals(d) for d in days]
        rows = []
        for sk in sigs[0]:
            for sn, (a, b) in SESS.items():
                for st in STOPS:
                    for tg in TARGETS:
                        per = [sim(days[k], sigs[k][sk], a, b, st * R, None if tg is None else tg * R, SLIP_R * R) for k in range(n)]
                        seg = []
                        for x, y in ((0, cut1), (cut1, cut2), (cut2, n)):
                            tr = [v for dd in per[x:y] for v in dd]
                            dn = [sum(dd) for dd in per[x:y]]
                            seg.append((sum(tr), len(tr), sum(v > 0 for v in dn), y - x))
                        rows.append((sk, sn, st, tg, seg))
        ok = [r for r in rows if r[4][0][0] > 0 and r[4][1][0] > 0 and r[4][0][1] >= 40 and r[4][1][1] >= 40]
        ok3 = [r for r in ok if r[4][2][0] > 0]
        allpos = sum(1 for r in rows if r[4][2][0] > 0 and r[4][2][1] >= 40)
        report.append((name, key, R, spread, len(rows), len(ok), len(ok3), allpos, n, days[0][0], days[-1][0]))
        print(name, "ayar", len(rows), "| 1. ve 2. ayda kârlı:", len(ok), "| 3. ayda da kârlı:", len(ok3), "| 3. ayda kârlı (hepsi içinde):", allpos, flush=True)
        for r in sorted(ok, key=lambda r: -(r[4][0][0] + r[4][1][0]) / R)[:8]:
            found.append((name, key, R, spread, r))
    def nm(sk):
        p = sk.split("|")
        return {"mom": f"{p[1]} dk kırılım yönünde", "fade": f"{p[1]} dk kırılımın tersine",
                "zfade": f"{p[1]} dk ortalamadan {p[-1]} sapma: ortalamaya dönüş", "ztrend": f"{p[1]} dk ortalamadan {p[-1]} sapma: aynı yönde"}[p[0]]
    md = ["# XM verisiyle geniş strateji taraması (1 dakikalık mumlar, gerçek spread)", "",
          "Her üründe 1.320 ayar denendi. Bir ayarın sayılması için spread düşüldükten sonra **1. ayda ve 2. ayda** kârlı olması "
          "ve her birinde en az 40 işlem yapması gerekiyor. Sonra hiç görmediği **3. ayda** sınanıyor.", "",
          "| Ürün | Gün | 15 dk hareket (R) | XM spread | Denenen ayar | 1. ve 2. ayda kârlı | Bunlardan 3. ayda da kârlı | Kıyas: tüm ayarlardan 3. ayda kârlı |", "|---|---|---|---|---|---|---|---|"]
    for name, key, R, sp, nr, a, b, c, n, d0, d1 in report:
        md.append(f"| {name} | {n} | {R:.4g} | {sp:.4g} | {nr} | {a} | {b} | {c} |")
    md += ["", "## İlk iki ayda en iyi çıkan ayarlar ve 3. aydaki sonuçları", "",
           "Net = spread düşülmüş, 1 birim (altın ve petrolde 0,01 lot; endeks ve kriptoda 1 kontrat) için fiyat puanı.", "",
           "| Ürün | Strateji | Saat (sunucu) | Stop / hedef (R) | 1. ay net (işlem) | 2. ay net (işlem) | **3. ay net (işlem)** | 3. ay kârlı gün |", "|---|---|---|---|---|---|---|---|"]
    js = []
    for name, key, R, sp, (sk, sn, st, tg, seg) in found:
        md.append(f"| {name} | {nm(sk)} | {sn} | {st} / {tg if tg else 'takip'} | {seg[0][0]:+.4g} ({seg[0][1]}) | {seg[1][0]:+.4g} ({seg[1][1]}) | "
                  f"**{seg[2][0]:+.4g}** ({seg[2][1]}) | {seg[2][2]}/{seg[2][3]} |")
        js.append({"key": key, "R": R, "spread": sp, "sig": sk, "sess": sn, "stop": st, "target": tg, "seg": seg})
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    with open(os.path.join(ROOT, "reports", "search_xm%s.md" % ("" if SCALE == 1 else "_x%s" % SCALE)), "w") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(ROOT, "reports", "search_xm%s.json" % ("" if SCALE == 1 else "_x%s" % SCALE)), "w") as f:
        json.dump({"summary": [list(map(str, r)) for r in report], "found": js}, f, separators=(",", ":"), default=float)
    print("\n".join(md))


if __name__ == "__main__":
    main()
