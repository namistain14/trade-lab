@echo off & title XM veri (yalnizca okur) & cd /d "%~dp0" & (python -c "import sys" >nul 2>nul || (echo PYTHON KURULU DEGIL > xm_veri_durum.txt & exit /b)) & python -m pip install -q --disable-pip-version-check MetaTrader5 numpy & python -x "%~f0" & exit /b
# XM veri disa aktarma (Erdem'in bilgisayarinda calisir). YALNIZCA OKUR: emir gondermez, hesap ayari degistirmez,
# sifre ya da anahtar icermez ve istemez. MetaTrader 5'ten altin, endeks, petrol ve kriptonun son ~3 aylik
# tick gecmisini (alis/satis fiyati) alir, saniyelik ozet haline getirir ve bu dosyanin yanindaki xm_veri klasorune yazar.
# Hesap numarasi, isim, bakiye YAZILMAZ.
import datetime
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(sys.argv[0]))
OUT = os.path.join(HERE, "xm_veri")
STATUS = os.path.join(HERE, "xm_veri_durum.txt")
SYMBOLS = ["GOLD", "US100Cash", "GER40Cash", "US30Cash", "OILCash", "BRENTCash", "BTCUSD", "ETHUSD"]
DAYS_BACK = 92
H_FROM, H_TO = 8, 21          # sunucu saati: UTC 06:00-17:30 araligini yaz ve kis saatinde kapsar
lines = []


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    lines.append(line)
    with open(STATUS, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    import numpy as np
    import MetaTrader5 as mt5
    os.makedirs(OUT, exist_ok=True)
    if not mt5.initialize():
        say("MT5'e baglanilamadi:", mt5.last_error())
        return
    acc = mt5.account_info()
    say("baglandi |", acc.server if acc else "?", "|", "GERCEK" if acc and acc.trade_mode == 2 else "DEMO", "| kaldirac", acc.leverage if acc else "?")
    # sunucu saati ile UTC arasindaki fark (piyasa aciksa son tick'ten)
    ref = [t.time for t in (mt5.symbol_info_tick(s) for s in ("BTCUSD", "EURUSD", "GOLD")) if t]
    off = round((max(ref) - time.time()) / 3600) if ref else None
    say("sunucu saati farki (saat):", off)
    today = datetime.datetime.now(datetime.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    for name in SYMBOLS:
        try:
            if not mt5.symbol_select(name, True):
                say(name, ": sembol yok")
                continue
            info = mt5.symbol_info(name)
            tick = mt5.symbol_info_tick(name)
            pt = info.point
            say("%s | fiyat %s | su anki fark %.5g | en kucuk lot %s | lot adimi %s | sozlesme %s | 1 lot 1 puan = %s %s | stop mesafesi %s puan" % (
                name, tick.bid if tick else "?", (tick.ask - tick.bid) if tick else -1, info.volume_min, info.volume_step,
                info.trade_contract_size, info.trade_tick_value, info.currency_profit, info.trade_stops_level))
            T, O, H, L, C, S, N = [], [], [], [], [], [], []
            got_days = 0
            for back in range(DAYS_BACK, -1, -1):
                d0 = today - datetime.timedelta(days=back)
                if d0.weekday() >= 5 and not name.endswith("USD"):
                    continue
                a = d0 + datetime.timedelta(hours=H_FROM)
                b = d0 + datetime.timedelta(hours=H_TO)
                ticks = None
                for _ in range(3):
                    ticks = mt5.copy_ticks_range(name, a, b, mt5.COPY_TICKS_INFO)
                    if ticks is not None and len(ticks):
                        break
                    time.sleep(1.5)
                if ticks is None or len(ticks) == 0:
                    continue
                bid, ask = ticks["bid"], ticks["ask"]
                ok = (bid > 0) & (ask > 0)
                if not ok.any():
                    continue
                bid, ask = bid[ok], ask[ok]
                sec = (ticks["time_msc"][ok] // 1000).astype(np.int64)
                mid = (bid + ask) / 2
                st = np.flatnonzero(np.diff(sec, prepend=sec[0] - 1))
                en = np.r_[st[1:] - 1, len(sec) - 1]
                cnt = en - st + 1
                T.append(sec[st].astype(np.uint32))
                O.append(np.rint(mid[st] / pt * 2).astype(np.int32))      # yarim puan hassasiyeti
                C.append(np.rint(mid[en] / pt * 2).astype(np.int32))
                H.append(np.rint(np.maximum.reduceat(mid, st) / pt * 2).astype(np.int32))
                L.append(np.rint(np.minimum.reduceat(mid, st) / pt * 2).astype(np.int32))
                S.append(np.minimum(np.rint(np.add.reduceat(ask - bid, st) / cnt / pt), 65535).astype(np.uint16))
                N.append(np.minimum(cnt, 65535).astype(np.uint16))
                got_days += 1
            if not T:
                say(name, ": tick gecmisi gelmedi")
                continue
            t = np.concatenate(T)
            sp = np.concatenate(S).astype(np.float64) * pt
            np.savez_compressed(os.path.join(OUT, name + ".npz"), t=t, o=np.concatenate(O), h=np.concatenate(H),
                                l=np.concatenate(L), c=np.concatenate(C), s=np.concatenate(S), n=np.concatenate(N),
                                point=np.array([pt]), offset=np.array([off if off is not None else -99]),
                                vmin=np.array([info.volume_min]), vstep=np.array([info.volume_step]),
                                contract=np.array([info.trade_contract_size]), tickval=np.array([info.trade_tick_value]))
            first = datetime.datetime.fromtimestamp(int(t[0]), datetime.timezone.utc).strftime("%d.%m.%Y")
            last = datetime.datetime.fromtimestamp(int(t[-1]), datetime.timezone.utc).strftime("%d.%m.%Y")
            say("   -> %d gun, %s - %s, %d saniye | fark: ortanca %.5g, ortalama %.5g, %%90'i su degerin altinda: %.5g" % (
                got_days, first, last, len(t), float(np.median(sp)), float(sp.mean()), float(np.percentile(sp, 90))))
        except Exception:  # noqa: BLE001
            say(name, ": hata", traceback.format_exc()[-300:])
    mt5.shutdown()
    say("BITTI")


try:
    main()
except Exception:  # noqa: BLE001
    say("HATA", traceback.format_exc()[-600:])
