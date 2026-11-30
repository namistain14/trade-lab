"""Erdem 30.11: what would the "Hayatta Kalan" (S3) agent's own entry rules have done on XM's prices and spreads?
Only the CODE part of lab/council.py can be replayed: the candidate rule (1-hour trend by EMA50/EMA200, then a
15-minute RSI pullback turning back, or a 15-minute close beyond the 12-hour high/low). The three-model vote that
filters these candidates cannot be replayed, so this is "every candidate taken", an upper bound on trade count.
Stops/targets are what the models are allowed to choose: stop >= 0.35% of price (tested: 0.35%, 0.6%, 1.0%),
target = 1.5x or 2x the stop; symbol cooldown 90 minutes; one position per market; XM's real spread charged.
Limits of the replay: data covers server hours 08-21 only, so trades close at 21:00 instead of running up to
24 hours, and the 1-hour averages are built from those hours only.
Result unit: R = the amount risked per trade (the agent risks 1% of the account, so on 100 USD: 1 R = 1 USD).
Run: XM_DIR=... python lab/backtest_s3_rules.py -> reports/backtest_s3_rules.md
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_xm as sx  # noqa: E402
from backtest_xm import NAMES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB = sx.NB


def ema(a, n):
    out = np.empty(len(a)); k = 2 / (n + 1); out[0] = a[0]
    for i in range(1, len(a)):
        out[i] = a[i] * k + out[i - 1] * (1 - k)
    return out


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up, dn = np.maximum(d, 0), np.maximum(-d, 0)
    au, ad = np.empty(len(c)), np.empty(len(c))
    au[0], ad[0] = up[0], dn[0]
    for i in range(1, len(c)):
        au[i] = (au[i - 1] * (n - 1) + up[i]) / n
        ad[i] = (ad[i - 1] * (n - 1) + dn[i]) / n
    return 100 - 100 / (1 + au / np.where(ad > 0, ad, 1e-12))


def main():
    md = ["# \"Hayatta Kalan\" ajanının giriş kuralları XM verisinde ne yapardı?", "",
          "Yalnızca kod kısmı (aday kuralı) tekrar oynatıldı: 1 saatlik trend yönünde, 15 dakikalıkta geri çekilme dönüşü ya da 12 saatlik "
          "zirve/dip kırılımı. Üç modelin oylaması tekrar oynatılamaz; burada **her aday işleme alınmış** sayılır. "
          "Sonuç birimi R = işlem başına riske atılan tutar (ajan hesabın %1'ini riske atar; 100 $'lık hesapta 1 R = 1 $). "
          "XM'in gerçek spread'i düşüldü. İşlemler gün sonunda (sunucu 21:00) kapatıldı.", "",
          "| Ürün | Stop % / hedef | Aday (3 ay) | Kazanan % | 1. ay R | 2. ay R | 3. ay R | Toplam R | Geri çekilme kuralı R (işlem) | Kırılım kuralı R (işlem) |", "|---|---|---|---|---|---|---|---|---|---|"]
    best = []
    for key, name in NAMES:
        fp = os.path.join(sx.XM_DIR, key + ".npz")
        if not os.path.exists(fp):
            continue
        days = sx.load(key)
        n = len(days)
        O = np.concatenate([d[1] for d in days]); H = np.concatenate([d[2] for d in days])
        L = np.concatenate([d[3] for d in days]); C = np.concatenate([d[4] for d in days]); S = np.concatenate([d[5] for d in days])
        c15 = C[14::15]; h15 = H.reshape(-1, 15).max(axis=1); l15 = L.reshape(-1, 15).min(axis=1)
        c60 = C[59::60]
        e50, e200 = ema(c60, 50), ema(c60, 200)
        r15 = rsi(c15)
        cands = []   # (minute index of entry, direction, kind)
        for b in range(max(49, 200 * 4), len(c15) - 1):
            hidx = (b + 1) * 15 // 60 - 1          # last fully closed 1-hour bar
            if hidx < 200:
                continue
            px1 = c60[hidx]
            t1 = "up" if px1 > e200[hidx] and e50[hidx] > e200[hidx] else "down" if px1 < e200[hidx] and e50[hidx] < e200[hidx] else "mixed"
            hi, lo = h15[b - 48:b].max(), l15[b - 48:b].min()
            kind = d = None
            if t1 == "up" and r15[b - 1] < 40 and r15[b] > r15[b - 1]:
                kind, d = "pull", 1
            elif t1 == "down" and r15[b - 1] > 60 and r15[b] < r15[b - 1]:
                kind, d = "pull", -1
            elif t1 == "up" and c15[b] > hi:
                kind, d = "break", 1
            elif t1 == "down" and c15[b] < lo:
                kind, d = "break", -1
            if kind:
                m = (b + 1) * 15
                if m % NB < NB - 60 and m % NB != 0:     # not in the last hour, not across the day boundary
                    cands.append((m, d, kind))
        rows = []
        for sp_ in (0.35, 0.6, 1.0):
            for rr in (1.5, 2.0):
                res, free, cool = [], 0, -10 ** 9
                for m, d, kind in cands:
                    if m < free or m < cool + 90:
                        continue
                    cool = m
                    e = O[m]; stop = e * sp_ / 100; tgt = stop * rr
                    end = (m // NB + 1) * NB - 1
                    out = None
                    j = m
                    while j <= end:
                        op = d * (O[j] - e); adv = (L[j] - e) if d > 0 else (e - H[j]); fav = (H[j] - e) if d > 0 else (e - L[j])
                        if op <= -stop:
                            out = op; break
                        if adv <= -stop:
                            out = -stop; break
                        if fav >= tgt:
                            out = tgt; break
                        j += 1
                    if out is None:
                        j = end; out = d * (C[j] - e)
                    res.append((m // NB, kind, (out - S[m]) / stop))
                    free = j + 1
                seg = [sum(r for dd, _, r in res if a <= dd < b_) for a, b_ in ((0, n // 3), (n // 3, 2 * n // 3), (2 * n // 3, n))]
                pk = [(sum(r for _, k, r in res if k == kk), sum(1 for _, k, _ in res if k == kk)) for kk in ("pull", "break")]
                rows.append((sp_, rr, len(res), 100 * sum(r > 0 for _, _, r in res) / max(1, len(res)), seg, pk))
        for sp_, rr, nt, win, seg, pk in rows:
            md.append(f"| {name} | {sp_} / {rr}x | {nt} | {win:.0f} | {seg[0]:+.1f} | {seg[1]:+.1f} | {seg[2]:+.1f} | **{sum(seg):+.1f}** | {pk[0][0]:+.1f} ({pk[0][1]}) | {pk[1][0]:+.1f} ({pk[1][1]}) |")
        print(name, [(r[0], r[1], r[2], round(sum(r[4]), 1), [round(x, 1) for x in r[4]]) for r in rows], flush=True)
    with open(os.path.join(ROOT, "reports", "backtest_s3_rules.md"), "w") as f:
        f.write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
