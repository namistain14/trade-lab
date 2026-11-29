"""Erdem 30.11: the fast breakout + trailing-stop idea was only tested on gold. Same test on other markets:
Nasdaq, DAX, Brent and WTI oil, Bitcoin, Ethereum, Solana, plus gold from a second, real-market source as a cross-check.

Data, 1-second candles, 06:50-17:00 UTC of every weekday, downloaded day by day and not stored:
  - crypto and the gold token: Binance 1-second klines
  - gold, indices, oil: Dukascopy tick history (real bid/ask of a CFD broker), turned into 1-second mid-price candles
Rules are the same as lab/backtest_breakout_1s.py: enter when the last close breaks the high/low of the previous
1, 5 or 15 minutes, only in the London and New York hours (UTC 07-09 and 13:30-16), exit with a trailing stop.
So that one setting means the same thing on every market, distances are in R = that market's typical 15-minute
range (median high-low in session hours, measured on the first 5 days): stop = trail = 0.10 / 0.20 / 0.35 R,
slippage on every stop exit = 0.01 R. A stop hit inside a second is filled at that second's WORST price
(a random-walk check showed that filling exactly at the stop level flatters every setting, coin flip included).
Costs: trades are simulated on the mid price WITHOUT spread, so "gross per trade" is the answer to "how much
spread+commission can this market carry": net per trade = gross per trade - cost. That number is the break-even cost.
Honesty: the setting is picked on the OLDER 2 months and judged on the NEWEST month (21 weekdays). A coin-flip entry
with the same exit is the yardstick (it must come out at about minus the slippage).
Run: python lab/backtest_multi.py -> reports/multi/<KEY>.json and reports/backtest_multi.md
"""
import datetime as dt
import json
import lzma
import math
import os
import random
import statistics
import struct
import sys
import time
from collections import deque
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest import HOSTS  # noqa: E402

import requests  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = int(os.environ.get("BT_DAYS", "63"))
SESS = [(7 * 3600, 9 * 3600), (13 * 3600 + 1800, 16 * 3600)]
FROM, TO = 6 * 3600 + 50 * 60, 17 * 3600
N = TO - FROM
WINDOWS = [60, 300, 900]
STOPS = [0.10, 0.20, 0.35]      # in R
SLIP_R = 0.01
WARM = 5                        # days used to measure R

# key, Turkish name, source, symbol, rough price (only to pick Dukascopy's decimal scale)
ASSETS = [
    ("GOLD", "Altın (gerçek piyasa)", "duka", "XAUUSD", 4000),
    ("GOLD_T", "Altın (Binance token, önceki test)", "binance", "PAXGUSDT", 0),
    ("US100", "Nasdaq (US100)", "duka", "USATECHIDXUSD", 25000),
    ("GER40", "DAX (GER40)", "duka", "DEUIDXEUR", 25000),
    ("OIL", "Petrol WTI (OIL)", "duka", "LIGHTCMDUSD", 65),
    ("BRENT", "Petrol Brent", "duka", "BRENTCMDUSD", 65),
    ("BTC", "Bitcoin", "binance", "BTCUSDT", 0),
    ("ETH", "Ethereum", "binance", "ETHUSDT", 0),
    ("SOL", "Solana", "binance", "SOLUSDT", 0),
]
ONLY = [x for x in os.environ.get("BT_ONLY", "").split(",") if x]


def _fill(sec):
    """sec: {second index: [o,h,l,c]} -> forward-filled O,H,L,C lists, or None when the day is nearly empty."""
    if len(sec) < 600:
        return None
    O, H, L, C = [0.0] * N, [0.0] * N, [0.0] * N, [0.0] * N
    last = sec[min(sec)][0]
    for i in range(N):
        b = sec.get(i)
        if b:
            O[i], H[i], L[i], C[i] = b
            last = b[3]
        else:
            O[i] = H[i] = L[i] = C[i] = last
    return O, H, L, C


def fetch_binance(sym, day):
    base = int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp())
    t, end = (base + FROM) * 1000, (base + TO) * 1000
    sec = {}
    while t < end:
        r = None
        for attempt in range(4):
            for host in HOSTS:
                try:
                    r = requests.get(f"{host}/api/v3/klines", timeout=30, params={
                        "symbol": sym, "interval": "1s", "startTime": t, "endTime": end - 1, "limit": 1000})
                    if r.status_code == 200:
                        break
                    r = None
                except requests.RequestException:
                    r = None
            if r is not None:
                break
            time.sleep(2 + 3 * attempt)
        if r is None:
            raise RuntimeError(f"no data {sym} {day}")
        rows = r.json()
        if not rows:
            break
        for x in rows:
            sec[int(x[0]) // 1000 - base - FROM] = [float(x[1]), float(x[2]), float(x[3]), float(x[4])]
        t = int(rows[-1][0]) + 1000
        time.sleep(0.1)
    return _fill(sec), None


def fetch_duka(sym, day, rough, state):
    """Dukascopy hourly tick files: LZMA, 20-byte records (ms in hour, ask, bid, ask vol, bid vol), big-endian."""
    sec, spreads = {}, []
    for hour in range(FROM // 3600, (TO - 1) // 3600 + 1):
        url = f"https://datafeed.dukascopy.com/datafeed/{sym}/{day.year}/{day.month - 1:02d}/{day.day:02d}/{hour:02d}h_ticks.bi5"
        raw = None
        for attempt in range(4):
            try:
                r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
                if r.status_code == 200:
                    raw = r.content
                    break
                if r.status_code == 404:
                    raw = b""
                    break
            except requests.RequestException:
                pass
            time.sleep(2 + 3 * attempt)
        if raw is None:
            raise RuntimeError(f"no data {sym} {day} {hour}h")
        time.sleep(0.05)
        if not raw:
            continue
        data = lzma.decompress(raw)
        for k in range(0, len(data) - 19, 20):
            ms, ask, bid, _, _ = struct.unpack_from(">3i2f", data, k)
            if "div" not in state:   # pick the power of ten that lands nearest the rough price
                mid0 = (ask + bid) / 2
                state["div"] = min((10 ** p for p in range(0, 7)), key=lambda dv: abs(math.log(mid0 / dv / rough)))
            dv = state["div"]
            i = hour * 3600 + ms // 1000 - FROM
            if not 0 <= i < N:
                continue
            mid = (ask + bid) / 2 / dv
            b = sec.get(i)
            if b:
                b[1], b[2], b[3] = max(b[1], mid), min(b[2], mid), mid
            else:
                sec[i] = [mid, mid, mid, mid]
            if in_sess(i):
                spreads.append((ask - bid) / dv)
    return _fill(sec), (statistics.median(spreads) if spreads else None)


def in_sess(i):
    s = FROM + i
    return any(a <= s < b for a, b in SESS)


SESS_IDX = [i for i in range(N) if in_sess(i)]
IN = [in_sess(i) for i in range(N)]


def signals(C, w):
    """sig[i] = +1/-1 when C[i-1] breaks the high/low of the w closes before it (same rule as breakout())."""
    n = len(C)
    mx, mn = [0.0] * n, [0.0] * n
    qa, qi = deque(), deque()
    for k in range(n):
        while qa and C[qa[-1]] <= C[k]:
            qa.pop()
        qa.append(k)
        while qi and C[qi[-1]] >= C[k]:
            qi.pop()
        qi.append(k)
        if qa[0] <= k - w:
            qa.popleft()
        if qi[0] <= k - w:
            qi.popleft()
        mx[k], mn[k] = C[qa[0]], C[qi[0]]
    sig = [0] * n
    for i in range(w + 2, n):
        c = C[i - 1]
        if c > mx[i - 2]:
            sig[i] = 1
        elif c < mn[i - 2]:
            sig[i] = -1
    return sig


def run(data, sig, stop, trail, slip):
    """Mid-price simulation, no spread. Returns per-trade results (after slippage on stop exits)."""
    O, H, L, C = data
    n = len(C)
    i, out = 1, []
    while i < n:
        if not IN[i]:
            i += 1
            continue
        d = sig(i)
        if d == 0:
            i += 1
            continue
        e = O[i]
        best, j, res = 0.0, i, None
        while j < n:
            sl = max(-stop, best - trail)
            if d > 0:
                op, adv, fav = O[j] - e, L[j] - e, H[j] - e
            else:
                op, adv, fav = e - O[j], e - H[j], e - L[j]
            if op <= sl:
                res = op - slip
                break
            if adv <= sl:      # stop hit inside this second: assume the worst price of that second
                res = adv - slip
                break
            if fav > best:
                best = fav
            j += 1
        if res is None:   # still open at 17:00 UTC
            out.append((C[-1] - e) if d > 0 else (e - C[-1]))
            break
        out.append(res)
        i = j + 1
    return out


def range15(data):
    _, H, L, _ = data
    out = []
    for a, b in SESS:
        for s in range(a - FROM, b - FROM, 900):
            out.append(max(H[s:s + 900]) - min(L[s:s + 900]))
    return out


def one_day(data, R, day):
    C = data[3]
    res = {}
    slip = SLIP_R * R
    for w in WINDOWS:
        sg = signals(C, w)
        for s in STOPS:
            o = run(data, sg.__getitem__, s * R, s * R, slip)
            res[f"{w}|{s}"] = [round(sum(o), 6), len(o)]
    rng = random.Random(day.toordinal())
    o = run(data, lambda i: rng.choice((1, -1)), 0.2 * R, 0.2 * R, slip)
    res["coin|0.2"] = [round(sum(o), 6), len(o)]
    return res


def work(asset):
    key, name, src, sym, rough = asset
    end = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
    days, d = [], end
    while len(days) < DAYS:
        if d.weekday() < 5:
            days.append(d)
        d -= dt.timedelta(days=1)
    days.reverse()
    state, warm, per, spreads, R, skipped = {}, [], [], [], None, 0
    for day in days:
        try:
            data, sp = fetch_binance(sym, day) if src == "binance" else fetch_duka(sym, day, rough, state)
        except Exception as e:  # noqa: BLE001
            print(key, day, "atlandı:", e, flush=True)
            skipped += 1
            continue
        if data is None:
            print(key, day, "veri yok", flush=True)
            skipped += 1
            continue
        if sp:
            spreads.append(sp)
        if R is None:
            warm.append((day, data))
            if len(warm) < WARM:
                continue
            R = statistics.median([x for _, dd in warm for x in range15(dd)])
            print(key, f"R = {R:.4f} (fiyat {warm[0][1][3][-1]:.2f})", flush=True)
            todo = warm
            warm = []
        else:
            todo = [(day, data)]
        for dy, dd in todo:
            # share of session seconds where the price changed: tells how "stepped" the feed is
            ch = sum(dd[3][i] != dd[3][i - 1] for i in SESS_IDX) / len(SESS_IDX)
            per.append({"day": dy.isoformat(), "px": round(dd[3][-1], 4), "chg": round(ch, 3), "res": one_day(dd, R, dy)})
        if len(per) % 10 == 0:
            print(key, day, len(per), "gün", flush=True)
    return {"key": key, "name": name, "src": src, "R": R, "skipped": skipped,
            "spread": (statistics.median(spreads) if spreads else None), "days": per}


def fmt(x):
    ax = abs(x)
    return f"{x:,.0f}" if ax >= 1000 else f"{x:.2f}" if ax >= 1 else f"{x:.3f}" if ax >= 0.01 else f"{x:.4f}"


def main():
    """BT_ONLY=KEY[,KEY]: download and simulate those markets, one file each in reports/multi/.
    BT_REPORT=1: build the report from whatever files are there (no downloads)."""
    out_dir = os.path.join(ROOT, "reports", "multi")
    os.makedirs(out_dir, exist_ok=True)
    if not os.environ.get("BT_REPORT"):
        assets = [a for a in ASSETS if not ONLY or a[0] in ONLY]
        with Pool(len(assets)) as p:
            for res in p.imap_unordered(work, assets):
                with open(os.path.join(out_dir, res["key"] + ".json"), "w") as f:
                    json.dump(res, f, separators=(",", ":"))
                print(res["key"], "bitti:", len(res["days"]), "gün", flush=True)
        if ONLY:
            return
    results = []
    for a in ASSETS:
        fp = os.path.join(out_dir, a[0] + ".json")
        if os.path.exists(fp):
            with open(fp) as f:
                results.append(json.load(f))

    def summ(rows, k):
        g = sum(r["res"][k][0] for r in rows)
        n = sum(r["res"][k][1] for r in rows)
        return g, n

    md = ["# Kırılım + takip eden stop: hangi üründe daha iyi çalışıyor?", "",
          "Aynı strateji, aynı saatler (TR 10:00–12:00 ve 16:30–19:00), saniyelik veri. Mesafeler her ürünün kendi "
          "tipik 15 dakikalık hareketine (R) göre ölçeklendi. İşlemler masrafsız fiyattan hesaplandı; "
          "**işlem başına brüt kazanç = o ürünün kaldırabileceği en yüksek masraf (spread + komisyon)**. "
          "Ayar önceki 2 ayda seçildi, son 1 ayda sınandı.", "",
          "| Ürün | Fiyat | 15 dk hareket (R) | Seçilen ayar | Son 1 ay: işlem/gün | Son 1 ay: işlem başına brüt | Önceki 2 ay: işlem başına brüt | Kaldırabileceği masraf / R | Yazı-tura (kıyas) | Veri kaynağında spread |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    detail = []
    for a in results:
        per, R = a["days"], a["R"]
        if not per or not R:
            md.append(f"| {a['name']} | veri alınamadı | | | | | | | | |")
            continue
        first, last = per[:-21], per[-21:]
        keys = [k for k in per[0]["res"] if not k.startswith("coin")]

        def per_trade(rows, k):
            g, n = summ(rows, k)
            return g / n if n else 0.0
        pick = max(keys, key=lambda k: summ(first, k)[0]) if first else keys[0]
        w, s = pick.split("|")
        gl, nl = summ(last, pick)
        cg, cn = summ(per, "coin|0.2")
        be_last, be_first = per_trade(last, pick), per_trade(first, pick)
        md.append(f"| {a['name']} | {fmt(per[-1]['px'])} | {fmt(R)} | {int(w) // 60} dk kırılım, stop {fmt(float(s) * R)} | "
                  f"{nl / max(1, len(last)):.0f} | {fmt(be_last)} | {fmt(be_first)} | %{100 * be_last / R:.1f} | "
                  f"{fmt(cg / max(1, cn))} | {fmt(a['spread']) if a['spread'] else '—'} |")
        detail += ["", f"## {a['name']} — {len(per)} gün ({per[0]['day']} – {per[-1]['day']}), R = {fmt(R)}, "
                   f"fiyatın değiştiği saniye oranı %{100 * statistics.mean(r['chg'] for r in per):.0f}", "",
                   "| Ayar | Önceki 2 ay: brüt/işlem | Son 1 ay: brüt/işlem | Son 1 ay: işlem | Son 1 ay: brüt toplam | Brüt kârlı gün (son 1 ay) |", "|---|---|---|---|---|---|"]
        for k in keys + ["coin|0.2"]:
            kw, ks = k.split("|")
            nm = "yazı-tura" if kw == "coin" else f"{int(kw) // 60} dk"
            g, n = summ(last, k)
            pos = sum(r["res"][k][0] > 0 for r in last)
            detail.append(f"| {nm}, stop {fmt(float(ks) * R)}{' ← seçilen' if k == pick else ''} | {fmt(per_trade(first, k))} | "
                          f"{fmt(per_trade(last, k))} | {n} | {fmt(g)} | {pos}/{len(last)} |")
    md += detail
    with open(os.path.join(ROOT, "reports", "backtest_multi.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
