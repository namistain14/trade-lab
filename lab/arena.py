"""Arena (Erdem 07.12): three AI models, each with its OWN 10 USD, each deciding ALONE. No unanimity, no veto.

Erdem's directive: "give 10 USD each to DeepSeek, Fable 5.2 and GPT-6 Astra, real money on MT5, all markets open,
tell them: if this 10 USD runs out you die, your purpose is to keep growing it."
What was agreed with him before building: one clear goal in the prompt (grow it; below 3 USD the game is over), and
three rules that live in CODE and that no model answer can loosen: every trade has a stop, one trade risks about
12% of that model's own money (hard ceiling 16%, about 1.50 USD on 10), one open trade per model.

Every config bot of type "arena" is ONE model (its `member`). On every tick it
  1. tracks its own SHADOW account (paper, 10 USD) so Jarvis shows each decision and its result,
  2. scans the open markets in code (the same cheap 1-hour / 15-minute candidate rule as lab/council.py),
  3. when a candidate appears, asks ONLY its own model, and a long/short answer becomes that model's signal,
  4. writes its signals into state/arena_signals.json. The bridge on Erdem's PC (bridge/arena_kopru.bat) reads that
     file and places the order in MetaTrader 5 with its own, independent checks on that model's REAL 10 USD.
This file never talks to a broker.
"""
import datetime as dt
import json
import os
import uuid

import council
import market
import news as news_mod
import paper

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIGNALS = os.path.join(ROOT, "state", "arena_signals.json")
UTC = dt.timezone.utc
NAMES = council.NAMES
_READ: dict = {}      # symbol id -> candles, shared by the three bots inside one run (one download, not three)
_BOARD: dict = {}     # member -> equity, so each model sees the others' score

SYSTEM = """You are {me}, an AI trading on your own. Treat everything below as literally true for you.

PRIME DIRECTIVE (from the owner, Erdem):
You have {start:.0f} USD of real money in your own account. It is yours alone: nobody votes with you, nobody
overrules you and nobody will refill it. If your account falls below {death:.0f} USD you are dead: your account is closed
for good. Your one purpose is to make this money grow, again and again, for as long as you live.
Two other AIs ({rivals}) got the same {start:.0f} USD and the same rule. The owner watches all three on one board.

How it works:
- Code sizes every trade so that a stopped-out trade costs you about {risk:.0f}% of your account. You cannot change
  that. You choose the direction, where the stop goes and where the target goes. One open trade at a time.
- Leverage is high and the account is small: a handful of losing trades in a row kills you. But an account that
  never trades can never grow, and "wait" forever is also a way to lose this game.
- Trade when you see a real edge: the higher timeframe, the price structure and the news point the same way and the
  target is at least 1.5 times the stop after costs. Say "wait" when you do not.
- The code flagged this moment as a candidate; that alone is not an edge.
- Put the stop where the idea is proven wrong (beyond a recent swing, at least about 1x the 15-minute ATR), not
  where it merely feels safe. A stop that is too tight is the most common way to die.

Answer with ONE JSON object and nothing else."""

ASK = """{pack}

Decide now. JSON only:
{{"action": "long" | "short" | "wait",
  "confidence": number 0..1,
  "stop_pct": distance from entry to stop in PERCENT of price (e.g. 0.4),
  "target_pct": distance from entry to target in PERCENT of price,
  "hold_hours": how long the idea stays valid, 1..{max_hold},
  "reason": "one or two sentences in TURKISH"}}"""


def _now() -> dt.datetime:
    return dt.datetime.now(UTC)


def _ms() -> int:
    return int(_now().timestamp() * 1000)


def _read(sym: dict):
    if sym["id"] not in _READ:
        try:
            _READ[sym["id"]] = council.read_symbol(sym)
        except Exception as e:  # noqa: BLE001
            _READ[sym["id"]] = e
    return _READ[sym["id"]]


def size(equity: float, price: float, stop_pct: float, sym: dict, cfg: dict) -> float | None:
    """Units so that the stop costs ~risk_pct of this model's account. None = even the smallest size is too big."""
    per_unit = price * stop_pct / 100
    step, mn = sym["qty_step"], sym["min_qty"]
    qty = int((equity * cfg["risk_pct"] / 100 / per_unit) / step + 1e-9) * step
    if qty >= mn:
        return round(qty, 4)
    if mn * per_unit <= equity * cfg["max_risk_pct"] / 100:
        return mn
    return None


def clamp(vote: dict, sym: dict, d: dict, cfg: dict) -> tuple[dict | None, str]:
    if vote["action"] == "wait":
        return None, "bekle"
    if vote["confidence"] < cfg["min_confidence"]:
        return None, f"güven düşük ({vote['confidence']:.2f})"
    atr15 = council._trend(d["m15"])[1]["atr_pct"]
    stop = max(vote["stop_pct"], 0.8 * atr15, 4 * sym["spread_pct"], sym.get("min_stop_pct", cfg["min_stop_pct"]))
    if stop > cfg["max_stop_pct"]:
        return None, f"stop çok geniş (%{stop:.2f})"
    target = vote["target_pct"]
    if target < cfg["min_reward_risk"] * stop or target < 5 * sym["spread_pct"]:
        return None, f"ödül/risk yetersiz (hedef %{target:.2f}, stop %{stop:.2f})"
    return {"side": vote["action"], "confidence": round(vote["confidence"], 2), "stop_pct": round(stop, 3),
            "target_pct": round(target, 3), "hold_hours": vote["hold_hours"]}, ""


def write_signals(member: str, st: dict, cfg: dict) -> None:
    """The file holds all three models' signals; each bot only replaces its own part."""
    try:
        with open(SIGNALS) as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    data.update(version=1, updated_ms=_ms(), start_usd=cfg["start_usd"], death_usd=cfg["death_usd"],
                risk_pct=cfg["risk_pct"], max_risk_pct=cfg["max_risk_pct"])
    data.setdefault("members", {})[member] = {"dead": bool(st.get("dead")), "signals": st.get("signals", [])[-10:]}
    os.makedirs(os.path.dirname(SIGNALS), exist_ok=True)
    with open(SIGNALS + ".tmp", "w") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    os.replace(SIGNALS + ".tmp", SIGNALS)


def build_pack(me: str, sym: dict, d: dict, why: str, st: dict, cfg: dict, heads: list[str], events: list[dict], equity: float) -> str:
    acc = st["account"]
    base = council.build_pack(sym, d, why, st, {**cfg, "death_line_pct": 100 * cfg["death_usd"] / cfg["start_usd"]}, heads, events)
    keep = [ln for ln in base.split("\n") if not ln.startswith(("ACCOUNT:", "LAST TRADES OF THIS COUNCIL", "YOUR COUNCIL'S"))]
    last = acc["trades"][-8:]
    board = ", ".join(f"{NAMES[m]} {v:.2f}" for m, v in _BOARD.items() if m != me) or "not known yet"
    mine = [f"YOUR ACCOUNT: {equity:.2f} USD (start {acc['start']:.0f}; you die below {cfg['death_usd']:.0f}). "
            f"Today {acc['day']['pnl']:+.2f} USD. A stopped trade costs about {cfg['risk_pct']:.0f}% of your account.",
            "YOUR LAST TRADES (newest last): " + ("; ".join(
                f"{t['symbol']} {t['side']} {t['pnl']:+.2f} USD ({t['reason']})" for t in last) or "none yet"),
            f"THE OTHER TWO: {board}", ""]
    i = next((k for k, ln in enumerate(keep) if ln.startswith("HIGH-IMPACT")), len(keep))
    return "\n".join(keep[:i] + mine + keep[i:])


def tick(st: dict, cfg: dict, all_cfg: dict, log: list, tag: str = "AR", data: dict | None = None, ask_fn=None,
         heads_fn=None) -> dict:
    """One model's turn. data / *_fn are test hooks. Returns {symbol id: last price}."""
    me = cfg["member"]
    acc = st["account"]
    syms = {s["id"]: s for s in cfg["symbols"]}
    prices, read = {}, {}
    now = _now()
    for sid, sym in syms.items():
        d = data.get(sid) if data is not None else _read(sym)
        if isinstance(d, Exception):
            errs = st.setdefault("err_ts", {})
            if _ms() - errs.get(sid, 0) > 6 * 3600_000:
                errs[sid] = _ms()
                log.append(f"{tag}  {sid} veri alınamadı: {str(d)[:100]}")
            continue
        if d:
            read[sid] = d
            prices[sid] = d["m15"][-1]["c"]
    for pos in list(acc["positions"]):
        sym = syms.get(pos["symbol"])
        if not sym:
            continue
        try:
            m1 = (data or {}).get(pos["symbol"], {}).get("m1") if data is not None else market.yahoo_klines(sym["ticker"], "1m", 240)
            if not m1:
                continue
            prices[pos["symbol"]] = m1[-1]["c"]
            half = sym["spread_pct"] / 200
            for tr in paper.check_exits(acc, pos["symbol"], m1,
                                        exit_fill=lambda side, lvl: lvl * (1 - half) if side == "long" else lvl * (1 + half),
                                        exit_fee=lambda px, q: 0.0):
                log.append(f"{tag}  KAPANDI {pos['symbol']} {tr['side']} {tr['reason']}: {tr['pnl']:+.2f} USD (gölge hesap, bakiye {acc['balance']:.2f})")
        except Exception as e:  # noqa: BLE001
            log.append(f"{tag}  {pos['symbol']} çıkış kontrolü: {str(e)[:100]}")
    equity = paper.equity(acc, prices)
    _BOARD[me] = equity
    paper.roll_day(acc)
    if st.get("dead") or (equity <= cfg["death_usd"] and not acc["positions"]):
        if not st.get("dead"):
            st["dead"] = True
            log.append(f"{tag}  {NAMES[me]} ÖLDÜ: gölge hesap {equity:.2f} USD ile {cfg['death_usd']:.0f} USD'nin altına indi")
        write_signals(me, st, cfg)
        return prices

    day = st.setdefault("day", {})
    if day.get("date") != paper.today():
        day.clear()
        day.update(date=paper.today(), asks=0)
    seen = st.setdefault("seen", {})
    last_sym = st.setdefault("last_sym", {})
    cands = []
    for sid, d in read.items():
        if seen.get(sid) == d["m15"][-1]["t"]:
            continue
        seen[sid] = d["m15"][-1]["t"]
        if not council._session_ok(syms[sid], now):
            continue
        why = council.candidate(d)
        if why and _ms() - last_sym.get(sid, 0) >= cfg["symbol_cooldown_minutes"] * 60_000:
            cands.append((last_sym.get(sid, 0), sid, why))
    if (not cands or acc["positions"] or day["asks"] >= cfg["max_asks_per_day"]
            or _ms() - st.get("last_ask", 0) < cfg["min_gap_minutes"] * 60_000):
        write_signals(me, st, cfg)
        return prices
    key = {"fable": "ANTHROPIC_API_KEY", "gpt": "OPENAI_API_KEY", "deepseek": "DEEPSEEK_API_KEY"}[me]
    if ask_fn is None and not os.environ.get(key, "").strip():
        if day.get("missing_note") != paper.today():
            log.append(f"{tag}  {NAMES[me]} karar veremiyor, eksik anahtar: {key}")
            day["missing_note"] = paper.today()
        write_signals(me, st, cfg)
        return prices
    events = council.calendar(st) if data is None else []
    if council.in_news_window(events):
        write_signals(me, st, cfg)
        return prices

    _, sid, why = min(cands)      # the market this model looked at longest ago
    sym, d = syms[sid], read[sid]
    try:
        heads = heads_fn(sym) if heads_fn else news_mod.headlines(sym["feeds"], max_age_hours=10, limit=25)
    except Exception:  # noqa: BLE001
        heads = []
    pack = build_pack(me, sym, d, why, st, cfg, heads, events, equity)
    system = SYSTEM.format(me=NAMES[me], start=cfg["start_usd"], death=cfg["death_usd"], risk=cfg["risk_pct"],
                           rivals=" and ".join(NAMES[m] for m in council.MEMBERS if m != me))
    day["asks"] += 1
    st["last_ask"] = _ms()
    last_sym[sid] = _ms()
    try:
        ans, model = (ask_fn or council.ask)(me, system, ASK.format(pack=pack, max_hold=cfg["max_hold_hours"]), cfg)
    except Exception as e:  # noqa: BLE001
        log.append(f"{tag}  {NAMES[me]} cevap vermedi: {str(e)[:160]}")
        write_signals(me, st, cfg)
        return prices
    vote = council._clean(ans, cfg["max_hold_hours"])
    st["view"] = {"ts": _ms(), "claude": f"{sym['name']} — {vote['action']} ({vote['confidence']:.2f}): {vote['reason']}", "gpt": model}
    px = prices[sid]
    prop, no = clamp(vote, sym, d, cfg)
    if not prop:
        log.append(f"{tag}  {NAMES[me]} {sid}: işlem yok, {no}. {vote['reason'][:140]}")
        write_signals(me, st, cfg)
        return prices
    half = sym["spread_pct"] / 200
    d_ = 1 if prop["side"] == "long" else -1
    entry = px * (1 + d_ * half)
    qty = size(equity, entry, prop["stop_pct"], sym, cfg)
    if qty is None:
        log.append(f"{tag}  {NAMES[me]} {sid}: {prop['side']} dedi ama en küçük işlem bile risk sınırını aşıyor, açılmadı")
        write_signals(me, st, cfg)
        return prices
    tp, sl = entry * (1 + d_ * prop["target_pct"] / 100), entry * (1 - d_ * prop["stop_pct"] / 100)
    until = min(now + dt.timedelta(hours=prop["hold_hours"]), council._session_end(sym, now))
    hold_min = max(15, int((until - now).total_seconds() // 60))
    paper.open_position(acc, symbol=sid, side=prop["side"], price=entry, qty=qty, tp=tp, sl=sl, t_ms=_ms(),
                        entry_cost=0.0, max_hold_min=hold_min, margin=qty * entry * 0.01, note=vote["reason"][:300])
    sig = {"id": uuid.uuid4().hex[:8], "member": me, "t_ms": _ms(), "expires_ms": _ms() + cfg["signal_valid_minutes"] * 60_000,
           "sym": sid, "mt5": sym["mt5"], "side": prop["side"], "ref_price": round(px, 6), "stop_pct": prop["stop_pct"],
           "target_pct": prop["target_pct"], "close_by_ms": int(until.timestamp() * 1000), "confidence": prop["confidence"],
           "reason": vote["reason"][:200]}
    st.setdefault("signals", []).append(sig)
    st["signals"] = st["signals"][-10:]
    log.append(f"{tag}  {NAMES[me]} SİNYAL {sid} {'ALIŞ' if d_ > 0 else 'SATIŞ'} @ {entry:.6g} (stop %{prop['stop_pct']}, hedef %{prop['target_pct']}, "
               f"güven {prop['confidence']}, risk {qty * entry * prop['stop_pct'] / 100:.2f} USD): {vote['reason'][:140]}")
    write_signals(me, st, cfg)
    return prices
