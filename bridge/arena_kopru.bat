@echo off & title ARENA koprusu (3 model, her birine 10 $) & cd /d "%~dp0" & (python -c "import sys" >nul 2>nul || (echo PYTHON KURULU DEGIL & pause & exit /b)) & python -m pip install -q --disable-pip-version-check MetaTrader5 & python -x "%~f0" & pause & exit /b
# ARENA - MT5 koprusu (Erdem'in bilgisayarinda calisir). trade-lab'daki uc modelin (Fable, GPT, DeepSeek) kendi
# sinyallerini okur ve her modelin KENDI 10 dolarlik defterine gore emri zarar-durdur + hedef ile MetaTrader 5'e gonderir.
# Koddaki sert kurallar (sinyal dosyasi bunlari gevsetemez): her islemde stop zorunlu; bir islemin riski o modelin
# parasinin ~%12'si, en cok %16'si; model basina tek acik islem; modelin parasi 3 dolarin altina inerse o model kalici durur.
# CANLI islem yalnizca Erdem bu pencereye EVET yazarsa baslar. Sifre ya da anahtar icermez, istemez.
import datetime
import json
import math
import os
import sys
import threading
import time
import urllib.error
import urllib.request

API_URL = "https://api.github.com/repos/namistain14/trade-lab/contents/state/arena_signals.json"
RAW_URL = "https://raw.githubusercontent.com/namistain14/trade-lab/main/state/arena_signals.json"
NTFY = "https://ntfy.sh/KONU-ADI"      # gercek konu adi yalnizca bilgisayardaki kopyada (depo herkese acik)
MEMBERS = {"fable": 7301001, "gpt": 7301002, "deepseek": 7301003}      # her modelin islem kimligi (magic)
NAMES = {"fable": "Fable", "gpt": "GPT", "deepseek": "DeepSeek"}
SYMBOLS = ["GOLDm#", "SILVERm#", "EURUSDm#", "GBPUSDm#", "BRENTCash#", "OILCash#", "US500Cash#", "BTCUSD#", "ETHUSD#",
           "Nvidia", "Apple", "Tesla"]
START_USD, DEATH_USD = 10.0, 3.0
RISK_PCT, MAX_RISK_PCT = 12.0, 16.0
MIN_STOP_PCT, MAX_STOP_PCT, MIN_RR = 0.1, 3.0, 1.5
MAX_SIGNAL_AGE_MIN = 20
POLL_SECONDS = 60

HERE = os.path.dirname(os.path.abspath(sys.argv[0])) if sys.argv and sys.argv[0] else os.getcwd()
STATE_FILE = os.path.join(HERE, "arena_durum.json")
LOG_FILE = os.path.join(HERE, "arena_gunluk.txt")
LIVE = False
mt5 = None


def log(*a):
    line = datetime.datetime.now().strftime("%d.%m %H:%M:%S ") + " ".join(str(x) for x in a)
    print(line, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def notify(title, text, tags="chart_with_upwards_trend"):
    if "KONU-ADI" in NTFY:
        return

    def go():
        try:
            req = urllib.request.Request(NTFY, data=text.encode("utf-8"), headers={"Title": title, "Tags": tags})
            urllib.request.urlopen(req, timeout=15).read()
        except Exception:  # noqa: BLE001
            pass
    threading.Thread(target=go, daemon=True).start()


def new_state():
    return {"account": None, "epoch": None, "done": [], "open": {}, "dead": {}}


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return new_state()


def save_state(st):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, STATE_FILE)


# ---------------- sinyal dosyasi ----------------
_cache = {"etag": None, "data": None}


def fetch_signals():
    req = urllib.request.Request(API_URL, headers={"Accept": "application/vnd.github.raw+json", "User-Agent": "arena-kopru"})
    if _cache["etag"]:
        req.add_header("If-None-Match", _cache["etag"])
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            _cache["data"] = json.loads(r.read().decode("utf-8"))
            _cache["etag"] = r.headers.get("ETag")
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return _cache["data"]
        try:
            with urllib.request.urlopen(RAW_URL + "?t=%d" % int(time.time() // 60), timeout=20) as r:
                _cache["data"] = json.loads(r.read().decode("utf-8"))
        except Exception:  # noqa: BLE001
            return None
    except Exception:  # noqa: BLE001
        return None
    return _cache["data"]


# ---------------- MT5 yardimcilari ----------------
def connect():
    if mt5.terminal_info() is None and not mt5.initialize():
        return False
    return mt5.account_info() is not None


def server_now():
    return max((x.time for x in (mt5.symbol_info_tick(s) for s in ("BTCUSD#", "EURUSDm#", "GOLDm#")) if x), default=int(time.time()))


def fresh_tick(name, max_age=120):
    mt5.symbol_select(name, True)
    t = None
    for _ in range(6):
        t = mt5.symbol_info_tick(name)
        if t and t.ask and t.bid:
            break
        time.sleep(0.25)
    if not t or not t.ask or not t.bid:
        return None
    return t if server_now() - t.time <= max_age else None


def positions_of(member):
    return [p for p in (mt5.positions_get() or []) if p.magic == MEMBERS[member]]


def ledger(member, st):
    """Bu modelin GERCEK defteri: 10 $ + kapanan islemlerinin kar/zarari + acik isleminin anlik kar/zarari."""
    epoch = st.get("epoch") or 0
    frm = datetime.datetime.fromtimestamp(max(0, epoch - 86400), datetime.timezone.utc)
    to = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=2)
    deals = mt5.history_deals_get(frm, to) or []
    mine = [d for d in deals if d.magic == MEMBERS[member] and d.time >= epoch]
    realized = sum(d.profit + d.swap + d.commission + getattr(d, "fee", 0.0) for d in mine)
    floating = sum(p.profit + p.swap for p in positions_of(member))
    closed = sorted((d.time, d.profit + d.swap + d.commission + getattr(d, "fee", 0.0)) for d in mine if d.entry == 1)
    return {"equity": START_USD + realized + floating, "balance": START_USD + realized, "closed": closed}


def with_filling(req, fn):
    res = None
    for fill in (mt5.ORDER_FILLING_IOC, mt5.ORDER_FILLING_FOK, mt5.ORDER_FILLING_RETURN):
        res = fn({**req, "type_filling": fill})
        if res is None or res.retcode != 10030:
            break
    return res


def plan(member, name, side, stop_pct, target_pct, equity, free_margin):
    """Emrin tum sayilarini hesaplar. (istek, aciklama, risk $) ya da (None, neden, 0) doner."""
    info = mt5.symbol_info(name)
    if info is None:
        return None, "sembol bulunamadi", 0
    if info.trade_mode != 4:
        return None, "sembol isleme kapali", 0
    tick = fresh_tick(name)
    if tick is None:
        return None, "piyasa kapali (taze fiyat yok)", 0
    long_ = side == "long"
    otype = mt5.ORDER_TYPE_BUY if long_ else mt5.ORDER_TYPE_SELL
    price = tick.ask if long_ else tick.bid
    d = 1 if long_ else -1
    sl = round(price * (1 - d * stop_pct / 100), info.digits)
    tp = round(price * (1 + d * target_pct / 100), info.digits)
    spread_pct = (tick.ask - tick.bid) / tick.bid * 100
    if target_pct < 5 * spread_pct or spread_pct > 0.25 * stop_pct:
        return None, "alis-satis farki cok genis (%%%.3f)" % spread_pct, 0
    min_dist = info.trade_stops_level * info.point
    if abs(price - sl) <= min_dist or abs(tp - price) <= min_dist:
        return None, "stop/hedef araci kurumun en az mesafesinden yakin", 0
    loss1 = mt5.order_calc_profit(otype, name, 1.0, price, sl)
    if loss1 is None or loss1 >= 0:
        return None, "risk hesaplanamadi", 0
    per_lot = abs(loss1)
    step, vmin = info.volume_step, info.volume_min
    lots = math.floor(equity * RISK_PCT / 100 / per_lot / step + 1e-9) * step
    if lots < vmin:
        lots = vmin
    lots = round(min(lots, info.volume_max), 6)
    risk = lots * per_lot
    if risk > equity * MAX_RISK_PCT / 100 + 1e-9:
        return None, "en kucuk islem bile risk sinirini asiyor (%.2f $ > %.2f $)" % (risk, equity * MAX_RISK_PCT / 100), 0
    margin = mt5.order_calc_margin(otype, name, lots, price)
    if margin is None or margin > 0.5 * free_margin or margin > equity:
        return None, "teminat yetersiz", 0
    req = {"action": mt5.TRADE_ACTION_DEAL, "symbol": name, "volume": lots, "type": otype, "price": price, "sl": sl,
           "tp": tp, "deviation": 30, "magic": MEMBERS[member], "comment": "AR " + member, "type_time": mt5.ORDER_TIME_GTC}
    text = "%s %s %.2f lot @ %s, stop %s, hedef %s, risk %.2f $, teminat %.2f $, fark %%%.3f" % (
        name, "ALIS" if long_ else "SATIS", lots, price, sl, tp, risk, margin, spread_pct)
    return req, text, risk


def close_position(p, why):
    tick = mt5.symbol_info_tick(p.symbol)
    if not tick:
        return False
    is_buy = p.type == mt5.POSITION_TYPE_BUY
    req = {"action": mt5.TRADE_ACTION_DEAL, "symbol": p.symbol, "volume": p.volume, "position": p.ticket,
           "type": mt5.ORDER_TYPE_SELL if is_buy else mt5.ORDER_TYPE_BUY, "price": tick.bid if is_buy else tick.ask,
           "deviation": 30, "magic": p.magic, "comment": "AR kapat", "type_time": mt5.ORDER_TIME_GTC}
    res = with_filling(req, mt5.order_send)
    ok = res is not None and res.retcode in (10008, 10009)
    log("KAPATMA", p.symbol, why, "->", "tamam" if ok else "BASARISIZ %s" % (res.comment if res else mt5.last_error(),))
    return ok


def moved_since(name, t_ms):
    age = int((time.time() * 1000 - t_ms) // 60000)
    rates = mt5.copy_rates_from_pos(name, mt5.TIMEFRAME_M1, 0, age + 3)
    if rates is None or len(rates) < 2:
        return 0.0
    return (rates[-1]["close"] / rates[0]["open"] - 1) * 100


def board(st):
    return " | ".join("%s %.2f $%s" % (NAMES[m], ledger(m, st)["equity"], " (OLDU)" if st["dead"].get(m) else "") for m in MEMBERS)


def self_test(acc):
    log("--- KABLO TESTI (emir GONDERILMEZ, yalnizca sunucuya 'bu emir gecerli mi' diye sorulur) ---")
    for name in SYMBOLS:
        req, text, _ = plan("fable", name, "long", 0.5, 1.0, START_USD, acc.margin_free)
        if req is None:
            log("  %-11s : %s" % (name, text))
            continue
        res = with_filling(req, mt5.order_check)
        verdict = "GECERLI" if res is not None and res.retcode == 0 else "RED: %s" % ((res.retcode, res.comment) if res else mt5.last_error(),)
        log("  %-11s : %s -> %s" % (name, text, verdict))
    log("--- test bitti ---")


def handle(sig, st, acc):
    sid, m = sig["id"], sig.get("member")
    now_ms = time.time() * 1000
    st["done"] = (st["done"] + [sid])[-300:]
    if m not in MEMBERS:
        return log("sinyal", sid, "bilinmeyen model", m)
    who = NAMES[m]
    if now_ms > sig["expires_ms"] or now_ms - sig["t_ms"] > MAX_SIGNAL_AGE_MIN * 60000:
        return log(who, "sinyal", sid, sig["sym"], "gec kaldi, atlandi")
    name = sig["mt5"]
    if name not in SYMBOLS:
        return log(who, "sinyal", sid, "izinli olmayan sembol", name)
    if sig["side"] not in ("long", "short"):
        return log(who, "sinyal", sid, "gecersiz yon")
    stop_pct, target_pct = float(sig["stop_pct"]), float(sig["target_pct"])
    if not (MIN_STOP_PCT <= stop_pct <= MAX_STOP_PCT) or target_pct < MIN_RR * stop_pct:
        return log(who, "sinyal", sid, "stop/hedef kural disi, atlandi")
    if st["dead"].get(m):
        return log(who, "sinyal", sid, "ACILMADI: bu model oldu (parasi %.0f $'in altina indi)" % DEATH_USD)
    if positions_of(m):
        return log(who, "sinyal", sid, "ACILMADI: acik islemi var")
    led = ledger(m, st)
    if led["equity"] <= DEATH_USD:
        st["dead"][m] = True
        log(who, "OLDU: parasi %.2f $ ile %.0f $'in altina indi. Bu model artik islem acamaz." % (led["equity"], DEATH_USD))
        notify("ARENA: %s oldu" % who, "Parası %.2f $'a indi; artık işlem açamaz.\n%s" % (led["equity"], board(st)), "skull")
        return
    drift = moved_since(name, sig["t_ms"])
    if abs(drift) > 0.4 * stop_pct:
        return log(who, "sinyal", sid, "fiyat sinyalden beri %%%.2f oynadi, atlandi" % drift)
    req, text, risk = plan(m, name, sig["side"], stop_pct, target_pct, led["equity"], acc.margin_free)
    if req is None:
        return log(who, "sinyal", sid, sig["sym"], "ACILMADI:", text)
    req["comment"] = "AR %s %s" % (m[:4], sid)
    if not LIVE:
        res = with_filling(req, mt5.order_check)
        return log(who, "TEST MODU (emir gonderilmedi):", text, "| sunucu:", "gecerli" if res is not None and res.retcode == 0 else (res.comment if res else "?"))
    if not mt5.terminal_info().trade_allowed:
        return log(who, "EMIR GONDERILEMEDI: MT5'te 'Algoritmik Ticaret' dugmesi kapali.", text)
    res = with_filling(req, mt5.order_send)
    if res is not None and res.retcode in (10008, 10009):
        st["open"][str(res.order)] = {"m": m, "close_by": sig.get("close_by_ms") or (now_ms + 24 * 3600000), "sym": name}
        log(who, "EMIR ACILDI:", text, "| fiyat", res.price, "| bilet", res.order)
        notify("ARENA %s: %s %s" % (who, "ALIS" if sig["side"] == "long" else "SATIS", sig["sym"]),
               "%s\nRisk %.2f $ (kendi parası %.2f $)\nGerekçe: %s" % (text, risk, led["equity"], sig.get("reason", "")),
               "green_circle" if sig["side"] == "long" else "red_circle")
    else:
        log(who, "EMIR REDDEDILDI:", text, "|", (res.retcode, res.comment) if res else mt5.last_error())


def main():
    global LIVE, mt5
    import MetaTrader5 as _mt5
    mt5 = _mt5
    if not mt5.initialize():
        print("MT5'e baglanilamadi:", mt5.last_error())
        print("MetaTrader 5 acik ve hesaba giris yapilmis olmali.")
        return
    acc, term = mt5.account_info(), mt5.terminal_info()
    st = load_state()
    if st.get("account") not in (None, acc.login):
        log("Farkli bir hesap acik; onceki kayit kullanilmiyor.")
        st = new_state()
    st["account"] = acc.login
    st.setdefault("dead", {})
    log("=== ARENA KOPRUSU === Fable, GPT ve DeepSeek: her birine %.0f $, %.0f $'in altina inen olur" % (START_USD, DEATH_USD))
    log("hesap ***%s | %s | %s | bakiye %.2f, varlik %.2f %s | kaldirac 1:%s" % (
        str(acc.login)[-3:], acc.server, "GERCEK" if acc.trade_mode == 2 else "DEMO", acc.balance, acc.equity, acc.currency, acc.leverage))
    log("islem basina risk: modelin parasinin %%%.0f'si (en cok %%%.0f) | model basina tek acik islem | her islemde stop ve hedef" % (RISK_PCT, MAX_RISK_PCT))
    log("'Algoritmik Ticaret' dugmesi:", "ACIK" if term.trade_allowed else "KAPALI (canli mod icin acilmali)")
    others = [p for p in (mt5.positions_get() or []) if p.magic not in MEMBERS.values()]
    if others:
        log("UYARI: bu hesapta baska robot/elle acilmis %d islem var. Ayni parayi paylasirlar; arena icin ayri hesap daha saglikli." % len(others))
    if acc.equity < 3 * START_USD:
        log("UYARI: hesapta %.2f $ var; uc modele %.0f'ar $ icin en az %.0f $ gerekir." % (acc.equity, START_USD, 3 * START_USD))
    self_test(acc)
    if st.get("epoch"):
        log("kayitli defterler:", board(st))
    if os.environ.get("ARENA_TEST"):       # arena_test.bat: yalnizca kablo testi, soru sormadan cikar
        log("yalnizca test: cikiliyor")
        return
    print()
    ans = input("CANLI islem icin EVET yaz ve Enter'a bas. Yalnizca test icin dogrudan Enter'a bas: ").strip().upper()
    LIVE = ans == "EVET"
    if LIVE and not st.get("epoch"):
        st["epoch"] = server_now()
    save_state(st)
    log("MOD:", "CANLI - gercek emir gonderilecek" if LIVE else "TEST - emir gonderilmeyecek")
    log("Sinyal bekleniyor. Bu pencere acik kalmali; kapatirsan kopru durur. (Acik islemlerin stop/hedefi araci kurumda durur.)")
    notify("ARENA koprusu basladi", "Mod: %s\n%s" % ("CANLI" if LIVE else "TEST (emir yok)", board(st) if st.get("epoch") else "Üç modele 10'ar $"), "rocket")
    last_beat = 0
    while True:
        try:
            if not connect():
                log("MT5 baglantisi yok, tekrar denenecek")
                time.sleep(POLL_SECONDS)
                continue
            acc = mt5.account_info()
            live_tickets = {str(p.ticket): p for m in MEMBERS for p in positions_of(m)}
            for ticket, o in list(st["open"].items()):
                p = live_tickets.get(ticket)
                if p is None:
                    st["open"].pop(ticket)
                    led = ledger(o["m"], st)
                    last = led["closed"][-1][1] if led["closed"] else 0.0
                    log(NAMES[o["m"]], "islem kapandi (%s): %+.2f $ | parasi %.2f $ |" % (o.get("sym", ""), last, led["equity"]), board(st))
                    notify("ARENA %s: %+.2f $" % (NAMES[o["m"]], last), "%s kapandı.\n%s" % (o.get("sym", ""), board(st)),
                           "white_check_mark" if last > 0 else "x")
                    if led["equity"] <= DEATH_USD and not st["dead"].get(o["m"]):
                        st["dead"][o["m"]] = True
                        log(NAMES[o["m"]], "OLDU: parasi %.2f $" % led["equity"])
                        notify("ARENA: %s oldu" % NAMES[o["m"]], board(st), "skull")
                elif time.time() * 1000 >= o["close_by"] and LIVE:
                    close_position(p, "sure doldu")
            data = fetch_signals()
            if data:
                for m, part in (data.get("members") or {}).items():
                    for sig in part.get("signals", []):
                        if sig.get("id") and sig["id"] not in st["done"]:
                            handle(sig, st, acc)
            save_state(st)
            if time.time() - last_beat > 1800:
                last_beat = time.time()
                log("calisiyor | mod %s | hesap varlik %.2f |" % ("CANLI" if LIVE else "TEST", acc.equity), board(st) if st.get("epoch") else "defterler canli modda baslar")
        except KeyboardInterrupt:
            break
        except Exception as e:  # noqa: BLE001
            log("hata (devam ediliyor):", repr(e)[:200])
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
