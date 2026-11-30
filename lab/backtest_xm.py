"""Erdem 30.11: the same breakout + trailing-stop test as lab/backtest_multi.py, but on XM's OWN prices and spreads.
Input: the files bridge/xm_veri.bat writes on Erdem's PC (xm_veri/<SYMBOL>.npz: per-second mid o/h/l/c in half points,
mean spread in points, server-time seconds). They are market data only (no account data) but are NOT stored in the repo.
Server time is UTC+3 until the EU clock change (25.10.2026) and UTC+2 after it.
Run: XM_DIR=/path/to/xm_veri python lab/backtest_xm.py -> reports/backtest_xm.md (+ .json)
"""
import datetime as dt
import json
import os
import statistics
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backtest_multi as m  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XM_DIR = os.environ.get("XM_DIR", "xm_veri")
DST_END = dt.date(2026, 10, 25)
NAMES = [("GOLD", "Altın (GOLD)"), ("US100Cash", "Nasdaq (US100Cash)"), ("US30Cash", "Dow Jones (US30Cash)"),
         ("GER40Cash", "DAX (GER40Cash)"), ("OILCash", "Petrol WTI (OILCash)"), ("BRENTCash", "Petrol Brent (BRENTCash)"),
         ("BTCUSD", "Bitcoin (BTCUSD)"), ("ETHUSD", "Ethereum (ETHUSD)")]


def days_of(z):
    """Yields (date, (O,H,L,C) lists for 06:50-17:00 UTC, median session spread) per weekday."""
    pt = float(z["point"][0])
    t = z["t"].astype(np.int64)
    # server time -> UTC: try +3, and use +2 for days on/after the clock change
    cut = int(dt.datetime(DST_END.year, DST_END.month, DST_END.day, tzinfo=dt.timezone.utc).timestamp()) + 3 * 3600
    utc = np.where(t < cut, t - 3 * 3600, t - 2 * 3600)
    day = utc // 86400
    sod = utc % 86400
    px = {k: z[k].astype(np.float64) * pt / 2 for k in "ohlc"}
    sp = z["s"].astype(np.float64) * pt
    for d in np.unique(day):
        date = dt.date(1970, 1, 1) + dt.timedelta(days=int(d))
        if date.weekday() >= 5:
            continue
        sel = (day == d) & (sod >= m.FROM) & (sod < m.TO)
        if sel.sum() < 600:
            continue
        idx = (sod[sel] - m.FROM).astype(int)
        sec = {int(i): [o, h, l, c] for i, o, h, l, c in zip(idx, px["o"][sel], px["h"][sel], px["l"][sel], px["c"][sel])}
        data = m._fill(sec)
        if data is None:
            continue
        ins = np.array([m.IN[i] for i in idx])
        yield date, data, (float(np.median(sp[sel][ins])) if ins.any() else None), int(ins.sum())


def main():
    out, md_rows, detail = [], [], []
    today = dt.datetime.now(dt.timezone.utc).date()
    for key, name in NAMES:
        fp = os.path.join(XM_DIR, key + ".npz")
        if not os.path.exists(fp):
            continue
        z = np.load(fp)
        alld = [x for x in days_of(z) if x[0] < today]
        if len(alld) < 30:
            continue
        R = statistics.median([x for _, dd, _, _ in alld[:m.WARM] for x in m.range15(dd)])
        per = []
        for date, dd, sp, act in alld:
            per.append({"day": date.isoformat(), "px": dd[3][-1], "sp": sp, "act": act, "res": m.one_day(dd, R, date)})
        spread = statistics.median([r["sp"] for r in per if r["sp"] is not None])
        first, last = per[:-21], per[-21:]
        keys = [k for k in per[0]["res"] if not k.startswith("coin")]

        def tot(rows, k):
            return sum(r["res"][k][0] for r in rows), sum(r["res"][k][1] for r in rows)

        def pt_(rows, k):
            g, n = tot(rows, k)
            return g / n if n else 0.0
        pick = max(keys, key=lambda k: tot(first, k)[0] - tot(first, k)[1] * spread)   # best NET on the older 2 months
        w, s = pick.split("|")
        gl, nl = tot(last, pick)
        md_rows.append(f"| {name} | {m.fmt(per[-1]['px'])} | {m.fmt(R)} | **{m.fmt(spread)}** (R'nin %{100 * spread / R:.0f}'i) | "
                       f"{int(w) // 60} dk, stop {m.fmt(float(s) * R)} | {m.fmt(pt_(first, pick))} | {m.fmt(pt_(last, pick))} | "
                       f"**{m.fmt(pt_(last, pick) - spread)}** | {nl / len(last):.0f} | {m.fmt(pt_(per, 'coin|0.2'))} |")
        detail += ["", f"## {name} — {len(per)} gün ({per[0]['day']} – {per[-1]['day']}), R = {m.fmt(R)}, XM spread = {m.fmt(spread)}", "",
                   "| Ayar | Önceki 2 ay: brüt/işlem | Son 1 ay: brüt/işlem | Son 1 ay: net/işlem (spread düşülmüş) | Son 1 ay: işlem | 3 ay net toplam (1 birim) |", "|---|---|---|---|---|---|"]
        for k in keys + ["coin|0.2"]:
            kw, ks = k.split("|")
            nm = "yazı-tura" if kw == "coin" else f"{int(kw) // 60} dk"
            g, n = tot(per, k)
            detail.append(f"| {nm}, stop {m.fmt(float(ks) * R)}{' ← seçilen' if k == pick else ''} | {m.fmt(pt_(first, k))} | {m.fmt(pt_(last, k))} | "
                          f"{m.fmt(pt_(last, k) - spread)} | {tot(last, k)[1]} | {m.fmt(g - n * spread)} |")
        out.append({"key": key, "R": R, "spread": spread, "vmin": float(z["vmin"][0]), "contract": float(z["contract"][0]), "days": per})
        print(md_rows[-1], flush=True)
    md = ["# XM'in kendi fiyatı ve spread'iyle: kırılım + takip eden stop", "",
          "Veri: XM standart hesabın MT5 tick geçmişi (alış/satış), saniyelik. Saatler TR 10:00–12:00 ve 16:30–19:00. "
          "Mesafeler her ürünün tipik 15 dakikalık hareketine (R) göre. Stop, o saniyenin en kötü fiyatından dolar. "
          "Ayar önceki 2 ayda (spread düşüldükten sonra en iyi olan) seçildi, son 1 ayda sınandı. "
          "Brüt = spread'siz kazanç; net = brüt − XM'in o üründeki ortanca spread'i.", "",
          "| Ürün | Fiyat | 15 dk hareket (R) | XM spread (seans saatleri) | Seçilen ayar | Önceki 2 ay: brüt/işlem | Son 1 ay: brüt/işlem | Son 1 ay: NET/işlem | İşlem/gün | Yazı-tura brüt |",
          "|---|---|---|---|---|---|---|---|---|---|"] + md_rows + detail
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    with open(os.path.join(ROOT, "reports", "backtest_xm.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(ROOT, "reports", "backtest_xm.json"), "w") as f:
        json.dump({"assets": out}, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
