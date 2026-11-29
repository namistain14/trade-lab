"""Saves one day of 1-minute (or 1-second) candles (Binance) to reports/candles_<SYMBOL>_<DATE>[_1s].json. Used for replays (Erdem 29.11)."""
import datetime as dt
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest import HOSTS  # noqa: E402

import requests  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sym = os.environ.get("SYMBOL") or "PAXGUSDT"
iv = os.environ.get("INTERVAL") or "1m"
STEP = {"1m": 60_000, "1s": 1_000}[iv]
day = os.environ.get("DAY") or ""
if not day:
    d = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    day = d.isoformat()
start = int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
end = start + 86_400_000
out, t = [], start
while t < end:
    for host in HOSTS:
        try:
            r = requests.get(f"{host}/api/v3/klines", timeout=30,
                             params={"symbol": sym, "interval": iv, "startTime": t, "endTime": end - 1, "limit": 1000})
            if r.status_code == 200:
                break
        except requests.RequestException:
            continue
    else:
        raise SystemExit("no data")
    rows = r.json()
    if not rows:
        break
    out += [[int(k[0]) // 1000, float(k[1]), float(k[2]), float(k[3]), float(k[4])] for k in rows]
    t = int(rows[-1][0]) + STEP
    time.sleep(0.12)
os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
path = os.path.join(ROOT, "reports", f"candles_{sym}_{day}" + ("" if iv == "1m" else "_" + iv) + ".json")
with open(path, "w") as f:
    json.dump({"symbol": sym, "day": day, "candles": out}, f, separators=(",", ":"))
print(path, len(out))
