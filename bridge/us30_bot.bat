@echo off & title US30 bot (kagit/demo) & cd /d "%~dp0" & (python -c "import sys" >nul 2>nul || (echo PYTHON KURULU DEGIL > us30_durum.txt & exit /b)) & python -m pip install -q --disable-pip-version-check MetaTrader5 numpy & python -x "%~f0" & exit /b
# US30 botu (Erdem'in bilgisayarinda calisir). Strateji: Dow Jones (US30Cash), sunucu saati 16:30-19:00 (TR 17:30-20:00)
# arasinda 1 dakikalik mumun kapanisi onceki 15 dakikanin en yuksegini/dusugunu kirarsa o yonde girer; 89,2 puanlik
# takip eden stop; 20:59'da (sunucu) kapatir; ayni anda tek islem. XM'in 3 aylik verisinde sinandi (trade-lab
# lab/search_xm.py ve lab/replay_us30.py).
# EMIR GUVENLIGI: GERCEK hesapta bu dosya HICBIR ZAMAN emir gondermez; islemleri yalnizca kagit uzerinde tutar
# (gercek alis/satis fiyatiyla). DEMO hesapta demo emri gonderir. Sifre ya da anahtar icermez, istemez.
import datetime
import json
import os
import sys
import time
import traceback

SYMBOL = "US30Cash"
LOT = 0.1
STOP = 89.2            # puan; testteki 2 R
WIN = 15               # dakika
DAY0 = 8 * 3600        # sunucu saati 08:00 = dakika 0 (testteki gibi)
ENTRY_FROM, ENTRY_TO = 510, 660   # sinyal mumu: 16:30 <= mum < 19:00
CLOSE_SOD = 20 * 3600 + 59 * 60   # 20:59 sunucu: acik islem kapatilir
MAX_SPREAD = 15.0      # puan; bundan genis farkta yeni islem acilmaz (normali 6)
MAGIC = 7300230
PAPER_START = 100.0
USD_PER_POINT_PER_LOT = 1.0

HERE = os.path.dirname(os.path.abspath(sys.argv[0])) if sys.argv and sys.argv[0] else os.getcwd()
LOG = os.path.join(HERE, "us30_gunluk.txt")
STATE = os.path.join(HERE, "us30_durum.json")
LOCK = os.path.join(HERE, "us30_kilit.txt")
NTFY = "https://ntfy.sh/KONU-ADI"      # gercek konu adi yalnizca bilgisayardaki kopyada (depo herkese acik); telefona bildirim: yalnizca kagit islem bilgisi gider, hesap bilgisi gitmez


# ---------------- strateji cekirdegi (MT5'siz; gecmis veriyle ayni kod sinanir) ----------------
class Engine:
    """Tick tick beslenir. on_tick -> None | ("open", yon) | ("close", neden)."""

    def __init__(self, stop=STOP, win=WIN):
        self.stop, self.win = stop, win
        self.day = None
        self.bars = {}          # dakika -> [o, h, l, c] (mid)
        self.cur = None         # su anki dakika
        self.last_close = None
        self.pos = None         # {"d": 1/-1, "e": giris mid, "best": en iyi lehte hareket, "m": giris dakikasi}

    def _finish(self, upto):
        """self.cur dahil, upto'ya kadar (haric) bos dakikalari son kapanisla doldurur."""
        if self.cur is None:
            return
        self.last_close = self.bars[self.cur][3]
        for m in range(self.cur + 1, upto):
            self.bars[m] = [self.last_close] * 4

    def _signal(self, i):
        """Kapanan i mumu icin: +1 / -1 / 0."""
        if not (ENTRY_FROM <= i < ENTRY_TO):
            return 0
        prev = [self.bars.get(k) for k in range(i - self.win, i)]
        if i not in self.bars or any(b is None for b in prev):
            return 0
        c = self.bars[i][3]
        if c > max(b[1] for b in prev):
            return 1
        if c < min(b[2] for b in prev):
            return -1
        return 0

    def on_tick(self, day, sod, mid):
        if day != self.day:           # yeni gun: her sey sifirlanir (islem gun sonunda zaten kapanmistir)
            self.day, self.bars, self.cur, self.last_close, self.pos = day, {}, None, None, None
        m = (sod - DAY0) // 60
        if m < 0:
            return None
        act = None
        if self.cur is None or m > self.cur:
            self._finish(m)
            closed = m - 1
            self.bars[m] = [mid, mid, mid, mid]
            self.cur = m
            if self.pos is None and sod < CLOSE_SOD:
                d = self._signal(closed)
                if d:
                    self.pos = {"d": d, "e": mid, "best": 0.0, "m": m}
                    return ("open", d)
        else:
            b = self.bars[m]
            if mid > b[1]:
                b[1] = mid
            if mid < b[2]:
                b[2] = mid
            b[3] = mid
        if self.pos is not None:
            p = self.pos
            move = p["d"] * (mid - p["e"])
            sl = max(-self.stop, p["best"] - self.stop)
            if move <= sl:
                self.pos = None
                return ("close", "stop")
            if sod >= CLOSE_SOD:
                self.pos = None
                return ("close", "gun sonu")
            if move > p["best"]:
                p["best"] = move
        return act

    def stop_level(self):
        """Stop'un mid fiyat karsiligi (acik islem varsa)."""
        p = self.pos
        return None if p is None else p["e"] + p["d"] * max(-self.stop, p["best"] - self.stop)


# ---------------- canli kisim ----------------
def log(*a):
    line = datetime.datetime.now().strftime("%d.%m %H:%M:%S ") + " ".join(str(x) for x in a)
    print(line, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def notify(title, text, tags="chart_with_upwards_trend"):
    """Telefona bildirim (ntfy). Islem dongusunu bekletmemek icin ayri bir is parcaciginda; hata olursa sessizce gecer."""
    import threading
    import urllib.request

    def go():
        try:
            req = urllib.request.Request(NTFY, data=text.encode("utf-8"), headers={"Title": title, "Tags": tags})
            urllib.request.urlopen(req, timeout=15).read()
        except Exception:  # noqa: BLE001
            pass
    threading.Thread(target=go, daemon=True).start()


def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"paper_balance": PAPER_START, "trades": [], "open": None}


def save_state(st):
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, STATE)


def already_running():
    try:
        with open(LOCK) as f:
            pid = int(f.read().strip())
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if h:
            ctypes.windll.kernel32.CloseHandle(h)
            return pid != os.getpid()
    except Exception:  # noqa: BLE001
        pass
    with open(LOCK, "w") as f:
        f.write(str(os.getpid()))
    return False


def main():
    import MetaTrader5 as mt5
    if already_running():
        print("Bot zaten calisiyor; ikinci kopya acilmadi.")
        return
    st = load_state()

    def connect():
        if mt5.terminal_info() is None and not mt5.initialize():
            return False
        return mt5.account_info() is not None and mt5.symbol_select(SYMBOL, True)

    while not connect():
        log("MT5'e baglanilamadi, 30 sn sonra tekrar:", mt5.last_error())
        time.sleep(30)
    acc, info = mt5.account_info(), mt5.symbol_info(SYMBOL)
    demo = acc.trade_mode == 0          # 0 = demo, 2 = gercek
    send_orders = demo                   # GERCEK hesapta asla emir yok
    digits = info.digits

    def filled(req, fn):
        res = None
        for fill in (mt5.ORDER_FILLING_IOC, mt5.ORDER_FILLING_FOK, mt5.ORDER_FILLING_RETURN):
            res = fn({**req, "type_filling": fill})
            if res is None or res.retcode != 10030:
                break
        return res

    log("=== US30 BOTU === hesap turu:", "DEMO (demo emri gonderilir)" if demo else "GERCEK (emir GONDERILMEZ, kagit uzerinde)",
        "| lot", LOT, "| stop", STOP, "| kagit bakiye %.2f" % st["paper_balance"])
    tick = mt5.symbol_info_tick(SYMBOL)
    if tick and tick.ask:
        margin = mt5.order_calc_margin(mt5.ORDER_TYPE_BUY, SYMBOL, LOT, tick.ask)
        chk = filled({"action": mt5.TRADE_ACTION_DEAL, "symbol": SYMBOL, "volume": LOT, "type": mt5.ORDER_TYPE_BUY,
                      "price": tick.ask, "deviation": 30, "magic": MAGIC, "type_time": mt5.ORDER_TIME_GTC}, mt5.order_check)
        log("kontrol: fark %.1f puan | %.1f lot teminati %s $ | serbest teminat %.2f | sunucu emri: %s" % (
            tick.ask - tick.bid, LOT, "%.2f" % margin if margin is not None else "?", acc.margin_free,
            "gecerli" if chk is not None and chk.retcode == 0 else (chk.comment if chk else mt5.last_error())))
    eng = Engine()
    # isinma: bugunun 08:00'den bu yana tick'leri (mumlar testteki gibi olussun)
    last_msc = 0
    if tick:
        day_start = tick.time - tick.time % 86400 + DAY0
        hist = mt5.copy_ticks_range(SYMBOL, datetime.datetime.fromtimestamp(day_start, datetime.timezone.utc),
                                    datetime.datetime.fromtimestamp(tick.time + 1, datetime.timezone.utc), mt5.COPY_TICKS_INFO)
        n = 0
        if hist is not None:
            for t in hist:
                if t["bid"] > 0 and t["ask"] > 0:
                    sec = int(t["time_msc"] // 1000)
                    eng.on_tick(sec // 86400, sec % 86400, (t["bid"] + t["ask"]) / 2)
                    last_msc = int(t["time_msc"])
                    n += 1
        eng.pos = None      # isinmadaki sanal islem tasinmaz; yalnizca mumlar kullanilir
        log("isinma: %d tick, %d dakikalik mum hazir" % (n, len(eng.bars)))
    if st.get("open"):
        log("UYARI: onceki calismadan acik kalan kagit islem siliniyor (bot kapaliyken takip edilemedi):", st["open"])
        st["open"] = None
        save_state(st)
    ticket = None
    broker_sl = None
    last_beat = 0

    def open_trade(d, bid, ask):
        nonlocal ticket, broker_sl
        price = ask if d > 0 else bid
        st["open"] = {"t": datetime.datetime.now().isoformat(timespec="seconds"), "d": d, "price": price, "spread": round(ask - bid, 2)}
        log("GIRIS %s @ %.2f (fark %.1f)" % ("ALIS" if d > 0 else "SATIS", price, ask - bid))
        notify("US30 GIRIS: %s" % ("ALIS" if d > 0 else "SATIS"), "Fiyat %.2f\nStop %.2f (%.0f puan, yaklaşık %.2f $)\n%s" % (
            price, price - d * STOP, STOP, STOP * LOT, "Demo emri" if send_orders else "Kâğıt işlem, gerçek emir yok"),
            "green_circle" if d > 0 else "red_circle")
        if send_orders:
            sl = round(price - d * STOP * 1.25, digits)     # koruyucu stop: bot/PC dursa bile araci kurumda durur
            req = {"action": mt5.TRADE_ACTION_DEAL, "symbol": SYMBOL, "volume": LOT, "price": price, "sl": sl,
                   "type": mt5.ORDER_TYPE_BUY if d > 0 else mt5.ORDER_TYPE_SELL, "deviation": 50, "magic": MAGIC,
                   "comment": "US30", "type_time": mt5.ORDER_TIME_GTC}
            res = filled(req, mt5.order_send)
            if res is not None and res.retcode in (10008, 10009):
                ticket, broker_sl = res.order, sl
                st["open"]["price"] = res.price or price
                log("  demo emri acildi, bilet", ticket, "fiyat", res.price)
            else:
                log("  DEMO EMRI REDDEDILDI:", (res.retcode, res.comment) if res else mt5.last_error(), "-> islem iptal")
                st["open"] = None
                eng.pos = None
        save_state(st)

    def close_trade(why, bid, ask):
        nonlocal ticket, broker_sl
        o = st.get("open")
        if not o:
            return
        d = o["d"]
        price = bid if d > 0 else ask
        if send_orders and ticket is not None:
            pos = [p for p in (mt5.positions_get(symbol=SYMBOL) or []) if p.magic == MAGIC]
            for p in pos:
                req = {"action": mt5.TRADE_ACTION_DEAL, "symbol": SYMBOL, "volume": p.volume, "position": p.ticket,
                       "type": mt5.ORDER_TYPE_SELL if p.type == mt5.POSITION_TYPE_BUY else mt5.ORDER_TYPE_BUY,
                       "price": price, "deviation": 50, "magic": MAGIC, "comment": "US30 kapat", "type_time": mt5.ORDER_TIME_GTC}
                res = filled(req, mt5.order_send)
                if res is not None and res.retcode in (10008, 10009):
                    price = res.price or price
                else:
                    log("  KAPATMA BASARISIZ, tekrar denenecek:", (res.retcode, res.comment) if res else mt5.last_error())
        pts = d * (price - o["price"])
        usd = pts * LOT * USD_PER_POINT_PER_LOT
        st["paper_balance"] = round(st["paper_balance"] + usd, 2)
        st["trades"].append({"in": o["t"], "out": datetime.datetime.now().isoformat(timespec="seconds"), "d": d,
                             "entry": o["price"], "exit": price, "points": round(pts, 1), "usd": round(usd, 2), "why": why})
        st["open"] = None
        ticket = broker_sl = None
        save_state(st)
        log("CIKIS (%s) @ %.2f | %+.1f puan = %+.2f $ | bakiye %.2f | toplam islem %d" % (
            why, price, pts, usd, st["paper_balance"], len(st["trades"])))
        today = datetime.date.today().isoformat()
        day = [x for x in st["trades"] if x["out"][:10] == today]
        notify("US30 CIKIS: %+.2f $" % usd, "%s @ %.2f (%s)\n%+.1f puan\nBugün: %d işlem, %+.2f $\nBakiye: %.2f $" % (
            "Alış kapandı" if d > 0 else "Satış kapandı", price, why, pts, len(day), sum(x["usd"] for x in day), st["paper_balance"]),
            "white_check_mark" if usd > 0 else "x")

    log("calisiyor. Giris saatleri sunucu 16:30-19:00 (TR 17:30-20:00). Bu pencere acik kalmali.")
    notify("US30 botu basladi", "%s\nİşlem saatleri TR 17:30–20:00\nKâğıt bakiye: %.2f $" % (
        "Demo hesap: demo emri gönderir" if send_orders else "Gerçek hesap: emir göndermez, kâğıt üzerinde tutar", st["paper_balance"]), "rocket")
    last_note = time.time()
    while True:
        try:
            if not connect():
                log("MT5 baglantisi yok, tekrar denenecek")
                time.sleep(15)
                continue
            frm = datetime.datetime.fromtimestamp((last_msc + 1) / 1000, datetime.timezone.utc) if last_msc else \
                datetime.datetime.fromtimestamp(time.time() - 60, datetime.timezone.utc)
            ticks = mt5.copy_ticks_from(SYMBOL, frm, 20000, mt5.COPY_TICKS_INFO)
            if ticks is not None and len(ticks):
                for t in ticks:
                    msc = int(t["time_msc"])
                    if msc <= last_msc or t["bid"] <= 0 or t["ask"] <= 0:
                        continue
                    last_msc = msc
                    bid, ask = float(t["bid"]), float(t["ask"])
                    sec = msc // 1000
                    had = eng.pos is not None
                    act = eng.on_tick(sec // 86400, sec % 86400, (bid + ask) / 2)
                    if act and act[0] == "open":
                        if ask - bid > MAX_SPREAD:
                            log("giris atlandi: fark cok genis (%.1f puan)" % (ask - bid))
                            eng.pos = None
                        else:
                            open_trade(act[1], bid, ask)
                    elif act and act[0] == "close":
                        close_trade(act[1], bid, ask)
                    elif had and eng.pos is None and st.get("open"):     # gun degisimiyle sifirlandi
                        close_trade("gun degisti", bid, ask)
                # demo: araci kurumdaki koruyucu stopu takip ettir
                if send_orders and ticket is not None and eng.pos is not None:
                    d = eng.pos["d"]
                    want = round(eng.stop_level() - d * STOP * 0.25, digits)
                    if broker_sl is None or d * (want - broker_sl) >= 10:
                        for p in (mt5.positions_get(symbol=SYMBOL) or []):
                            if p.magic == MAGIC:
                                r = mt5.order_send({"action": mt5.TRADE_ACTION_SLTP, "symbol": SYMBOL, "position": p.ticket, "sl": want, "tp": 0.0})
                                if r is not None and r.retcode in (10008, 10009):
                                    broker_sl = want
                if send_orders and ticket is not None and not [p for p in (mt5.positions_get(symbol=SYMBOL) or []) if p.magic == MAGIC]:
                    log("  islem araci kurumda kapanmis (koruyucu stop)")
                    tk = mt5.symbol_info_tick(SYMBOL)
                    ticket = None
                    eng.pos = None
                    close_trade("koruyucu stop", tk.bid, tk.ask)
            if time.time() - last_beat > 900:
                last_beat = time.time()
                tk = mt5.symbol_info_tick(SYMBOL)
                sod = (last_msc // 1000) % 86400
                log("calisiyor | sunucu %02d:%02d | fiyat %s | acik islem: %s | bugunku mum %d | kagit bakiye %.2f | islem %d" % (
                    sod // 3600, sod % 3600 // 60, tk.bid if tk else "?", "var" if eng.pos else "yok", len(eng.bars),
                    st["paper_balance"], len(st["trades"])))
                o = st.get("open")
                if o and tk and eng.pos is not None:      # acik islem varken 15 dakikada bir ara durum
                    live = o["d"] * ((tk.bid if o["d"] > 0 else tk.ask) - o["price"])
                    notify("US30 acik islem: %+.2f $" % (live * LOT), "%s @ %.2f, şu an %.2f\n%+.1f puan\nStop şu an %.2f" % (
                        "Alış" if o["d"] > 0 else "Satış", o["price"], tk.bid if o["d"] > 0 else tk.ask, live, eng.stop_level()), "hourglass")
                elif 16 * 3600 + 1800 <= sod < 19 * 3600 and time.time() - last_note > 3500:
                    last_note = time.time()
                    notify("US30 botu calisiyor", "Açık işlem yok, sinyal bekliyor.\nBakiye: %.2f $" % st["paper_balance"], "eyes")
        except KeyboardInterrupt:
            break
        except Exception:  # noqa: BLE001
            log("hata (devam ediliyor):", traceback.format_exc()[-400:])
            notify("US30 botu: hata", traceback.format_exc()[-300:], "warning")
            time.sleep(5)
        time.sleep(0.5)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001
        log("BOT DURDU:", traceback.format_exc()[-600:])
