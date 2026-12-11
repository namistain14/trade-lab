# trade-lab — SANAL işlem denemesi

> ⚠️ Bu tamamen **sanal (paper) trading**. Hiçbir borsaya emir gitmez, gerçek para yoktur.
> Son güncelleme: 11.12.2026 13:56 (İstanbul)

## Bot A — Kripto 1 saatlik trend (x1)

| | Bugün | Toplam |
|---|---|---|
| Net kâr/zarar | +78.98 $ | +272.52 $ |
| İşlem sayısı | 1 | 7 |
| Kazanma oranı | %100.0 | %71.4 |
| Ödenen komisyon/spread | 1.67 $ | 11.63 $ |

**Hesap değeri: 5,272.52 $** (başlangıç 5,000 $, +272.52 $ / %+5.45)

Son işlemler:

| Kapanış | Parite | Yön | Sonuç | Neden |
|---|---|---|---|---|
| 11.12 09:31 | BTCUSDT | short | +78.98 $ | take profit |
| 09.12 12:47 | ETHUSDT | short | +59.32 $ | time limit |
| 09.12 12:47 | BTCUSDT | short | -11.75 $ | time limit |
| 24.11 06:06 | BNBUSDT | short | +72.47 $ | take profit |
| 23.11 16:57 | SOLUSDT | short | -31.47 $ | stop |

## Bot B5 — Altın: Claude + GPT hemfikir (x10, 25.000 $ pozisyon)

| | Bugün | Toplam |
|---|---|---|
| Net kâr/zarar | +69.00 $ | -108.24 $ |
| İşlem sayısı | 1 | 203 |
| Kazanma oranı | %100.0 | %45.3 |
| Ödenen komisyon/spread | 12.04 $ | 2427.29 $ |

**Hesap değeri: 4,891.76 $** (başlangıç 5,000 $, -108.24 $ / %-2.16)

Son haber analizi (11.12 13:53): Claude puan **-0.10**, güven 0.35 — Haberler karışık: Fed faiz artırımı beklentileri, inatçı ABD enflasyonu ve güçlü doların yedinci haftalık yükselişi altın üzerinde baskı yaratıyor, ancak petrol ve tahvil getirilerindeki düşüş ile hisse satışı kısa vadede altını destekleyebiliyor. Savaş kaynaklı güvenli liman talebi ise petrol fiyatlarındaki gerilemeyle zayıflıyor; bu nedenle net etki hafif negatif ama belirsiz.

GPT (gpt-6-luna): puan **+0.15**, güven 0.43 — Dolar ve tahvil getirilerindeki kısa vadeli geri çekilme, hisse satışları ve Ukrayna’daki saldırılar altına sınırlı destek veriyor. Ancak Fed’in faiz artırımı beklentileri ve doların haftalık güçlenişi bu desteği dengeliyor; haber akışı çelişkili olduğundan görünüm temkinli biçimde hafif pozitif.

Son işlemler:

| Kapanış | Parite | Yön | Sonuç | Neden |
|---|---|---|---|---|
| 11.12 09:31 | PAXGUSDT | short | +69.00 $ | take profit |
| 09.12 17:31 | PAXGUSDT | short | -56.01 $ | stop |
| 09.12 12:47 | PAXGUSDT | short | -205.24 $ | stop (gap) |
| 09.12 05:02 | PAXGUSDT | short | -57.80 $ | stop (gap) |
| 08.12 03:37 | PAXGUSDT | short | -125.51 $ | stop (gap) |

## Bot B5P — Brent petrol: Claude + GPT hemfikir (x10, 25.000 $ pozisyon)

| | Bugün | Toplam |
|---|---|---|
| Net kâr/zarar | +0.00 $ | -123.04 $ |
| İşlem sayısı | 0 | 4 |
| Kazanma oranı | %0.0 | %25.0 |
| Ödenen komisyon/spread | 0.00 $ | 70.51 $ |

**Hesap değeri: 4,876.96 $** (başlangıç 5,000 $, -123.04 $ / %-2.46)

Son haber analizi (02.12 16:41): Claude puan **+0.50**, güven 0.50 — Hürmüz Boğazı'ndaki tanker saldırıları ve mayın iddiaları arz riskini artırdığı için Brent'i destekleyici yönde. Ancak Brent'teki yükselişin büyük kısmı zaten 96 dolar civarında fiyatlanmış durumda ve Ukrayna haberleri doğrudan petrol arzını etkilemiyor; bu nedenle güven orta düzeyde tutuldu.

Son işlemler:

| Kapanış | Parite | Yön | Sonuç | Neden |
|---|---|---|---|---|
| 10.11 08:01 | BZ=F | short | -67.46 $ | stop (gap) |
| 06.11 22:41 | BZ=F | long | -63.26 $ | stop (gap) |
| 06.11 08:11 | BZ=F | long | -58.75 $ | stop |
| 02.11 23:09 | BZ=F | short | +66.43 $ | take profit |

## Bot B6 — ABD hisse (Alpaca sanal): Claude + GPT hemfikir, 1:4

| | Bugün | Toplam |
|---|---|---|
| Net kâr/zarar | +0.00 $ | +22641.90 $ |
| İşlem sayısı | 0 | 84 |
| Kazanma oranı | %0.0 | %51.2 |
| Ödenen komisyon/spread | 0.00 $ | 0.00 $ |

**Hesap değeri: 124,823.44 $** (başlangıç 100,000 $, +24823.44 $ / %+24.82)

Son işlemler:

| Kapanış | Parite | Yön | Sonuç | Neden |
|---|---|---|---|---|
| 10.12 23:47 | SPY | short | +3097.50 $ | seans sonu |
| 10.12 23:47 | QQQ | long | -2383.36 $ | seans sonu |
| 10.12 23:47 | AAPL | long | -1746.03 $ | seans sonu |
| 08.12 07:35 | NVDA | long | -456.66 $ | stop |
| 07.12 19:43 | AAPL | long | -1284.50 $ | stop |

## Bot S3 — Hayatta Kalan: Fable 5.2 + GPT-6 Astra + DeepSeek oybirliği (sinyal)

| | Bugün | Toplam |
|---|---|---|
| Net kâr/zarar | +0.00 $ | +0.00 $ |
| İşlem sayısı | 0 | 0 |
| Kazanma oranı | %0.0 | %0.0 |
| Ödenen komisyon/spread | 0.00 $ | 0.00 $ |

**Hesap değeri: 100.00 $** (başlangıç 100 $, +0.00 $ / %+0.00)

## Arena — Fable 5.2 (kendi 10 $'ı, tek başına karar)

| | Bugün | Toplam |
|---|---|---|
| Net kâr/zarar | +0.00 $ | -1.56 $ |
| İşlem sayısı | 0 | 3 |
| Kazanma oranı | %0.0 | %0.0 |
| Ödenen komisyon/spread | 0.00 $ | 0.00 $ |

**Hesap değeri: 8.44 $** (başlangıç 10 $, -1.56 $ / %-15.59)

Son işlemler:

| Kapanış | Parite | Yön | Sonuç | Neden |
|---|---|---|---|---|
| 10.12 23:46 | GBPUSD | short | -0.10 $ | time limit |
| 07.12 19:33 | BRENT | long | -0.75 $ | stop |
| 07.12 18:10 | BRENT | long | -0.71 $ | stop |

## Arena — GPT-6 Astra (kendi 10 $'ı, tek başına karar)

| | Bugün | Toplam |
|---|---|---|
| Net kâr/zarar | +0.00 $ | +0.00 $ |
| İşlem sayısı | 0 | 0 |
| Kazanma oranı | %0.0 | %0.0 |
| Ödenen komisyon/spread | 0.00 $ | 0.00 $ |

**Hesap değeri: 10.00 $** (başlangıç 10 $, +0.00 $ / %+0.00)

## Arena — DeepSeek (kendi 10 $'ı, tek başına karar)

| | Bugün | Toplam |
|---|---|---|
| Net kâr/zarar | +0.00 $ | -1.71 $ |
| İşlem sayısı | 0 | 4 |
| Kazanma oranı | %0.0 | %0.0 |
| Ödenen komisyon/spread | 0.00 $ | 0.00 $ |

**Hesap değeri: 7.57 $** (başlangıç 10 $, -2.43 $ / %-24.28)

Açık pozisyonlar: SILVER short @ 44.01 (TP 43.43 / SL 44.23)

Son işlemler:

| Kapanış | Parite | Yön | Sonuç | Neden |
|---|---|---|---|---|
| 10.12 23:46 | GBPUSD | short | -0.10 $ | time limit |
| 08.12 15:50 | GBPUSD | short | -0.38 $ | time limit |
| 07.12 21:04 | EURUSD | short | -0.08 $ | time limit |
| 07.12 14:39 | BRENT | long | -1.15 $ | stop |

## Son olaylar

```
10.12 23:56 N  NEWS (9 new) score -0.50 conf 0.50: Fed'in faiz artırımı (0.25%) ve sıkı para politikası beklentisi altın için baskı yaratıyor; reel faiz ve dolar tarafı altın aleyhine çalışıyor. Ancak "yumuşak ABD enflasyon raporu" başlığı ve altındaki düşüş haberi çelişkili sinyaller içeriyor, savaş kaynaklı güvenli liman talebi ise zayıf kalıyor; bu nedenle güven orta seviyede tutuldu.
10.12 23:56 N  GPT  score -0.40 conf 0.55: Fed’in faiz artırdığı ve enflasyonun yüksek kaldığı yönündeki haberler, faizlerin daha uzun süre yüksek kalacağı beklentisini destekleyerek altın üzerinde baskı yaratıyor. Buna karşılık yeni “yumuşak enflasyon” haberi ve süregelen savaş riski tabloyu çelişkili kılıyor; kısa vadeli yön konusunda güve
11.12 00:08 N  NEWS (7 new) score -0.40 conf 0.50: Haberler karışık ama ağırlık altın için olumsuz: Fed'in faiz artırımı beklentileri ve güçlü dolar baskı yaratıyor, altın son saatlerde sert düşüş yaşadı. Savaş haberleri (Ukrayna, İran) güvenli liman talebi sağlasa da zaten fiyatlanmış ve etkisi sınırlı; yumuşak enflasyon raporu ile yüksek enflasyon/faiz artırımı başlıkları çelişkili olduğu için güven orta düzeyde.
11.12 00:08 N  GPT  score -0.42 conf 0.58: Altın fiyatındaki sert düşüş ve ABD verileri sonrası güçlenen dolar/yüksek faiz beklentileri kısa vadede aşağı yönlü baskı yaratıyor. Putin’in savaşın süreceği açıklaması destekleyici olsa da yeni bir tırmanış değil; enflasyon haberlerinin çelişkili olması güveni sınırlıyor.
11.12 13:30 A  CLOSE BTCUSDT short take profit: +78.98 USD
11.12 13:30 B5  CLOSE short take profit: +69.00 USD
11.12 13:30 N  NEWS (45 new) score -0.50 conf 0.60: Sıkı enflasyon verisi, Fed faiz artırımı beklentileri ve dolarda haftalık en uzun yükseliş seri altına baskı yapıyor; altın yakın zamanda yaklaşık %4 düştü. Jeopolitik tarafta İran savaşına karşı Kongre oylaması ve petrol fiyatındaki düşüş güvenli liman talebini sınırlıyor, bu nedenle etki belirgin biçimde negatif, ancak bazı başlıklar eski veya çelişkili olduğu için güven orta düzeyde.
11.12 13:30 N  GPT  score -0.50 conf 0.72: Yapışkan ABD enflasyonu faiz artırımı beklentilerini desteklerken doların güçlenmesi ve altındaki sert düşüşün sürmesi kısa vadede baskın biçimde negatif. Ukrayna’ya yönelik yeni füze saldırısı güvenli liman talebini artırabilir, ancak etkisi bu baskıyı sınırlıyor.
11.12 13:30 AF  Fable SILVER: işlem yok, bekle. Makro ve 1 saatlik trend aşağıyı gösteriyor ama 15 dakikalık sıçrama henüz gerçekten dönmedi; fiyat 44.5 civarındaki EMA direnç kümesine ula
11.12 13:30 AG  GPT SILVER: işlem yok, bekle. Saatlik düşüş eğilimi ve güçlü dolar haberleri satış yönünü desteklese de 15 dakikalık kapanışlar hâlâ yükselen bir yapı gösteriyor. RSI'ın 
11.12 13:30 AD  DeepSeek SİNYAL SILVER SATIŞ @ 44.0058 (stop %0.5, hedef %1.3, güven 0.65, risk 1.10 USD): 1 saatlik düşüş trendi içinde 15 dakikalık tepki RSI 77'den dönüyor; güçlü dolar ve şahin Fed gümüşü baskılıyor. Stop son zirve 44.175 üzeri
11.12 13:41 N  NEWS (11 new) score -0.50 conf 0.60: Sıkılaşma beklentileri (inflasyonun inatçı kalması, Fed faiz artırım bahisleri) ve yedi haftalık dolar yükselişi altın için baskılayıcı. İran savaşında de-eskalasyon umutları ve petrol fiyatlarının düşüşü de güvenli liman talebini zayıflatıyor; buna karşılık hisse senedi satışı ve tahvil rallisi ile Trump'ın Fed'i eleştirmesi kısmen destekleyici, bu yüzden güven orta düzeyde.
11.12 13:41 N  GPT  score -0.45 conf 0.68: Güçlü dolar ve inatçı ABD enflasyonunun faiz artışı beklentilerini beslemesi altın için baskı yaratıyor; İran savaşında gerilim düşüşü ve petrol fiyatlarındaki gerileme de güvenli liman talebini sınırlayabilir. Tahvil rallisi ve Rusya’nın Ukrayna’ya saldırısı bu baskıyı kısmen dengeliyor.
11.12 13:53 N  NEWS (15 new) score -0.10 conf 0.35: Haberler karışık: Fed faiz artırımı beklentileri, inatçı ABD enflasyonu ve güçlü doların yedinci haftalık yükselişi altın üzerinde baskı yaratıyor, ancak petrol ve tahvil getirilerindeki düşüş ile hisse satışı kısa vadede altını destekleyebiliyor. Savaş kaynaklı güvenli liman talebi ise petrol fiyatlarındaki gerilemeyle zayıflıyor; bu nedenle net etki hafif negatif ama belirsiz.
11.12 13:53 N  GPT  score +0.15 conf 0.43: Dolar ve tahvil getirilerindeki kısa vadeli geri çekilme, hisse satışları ve Ukrayna’daki saldırılar altına sınırlı destek veriyor. Ancak Fed’in faiz artırımı beklentileri ve doların haftalık güçlenişi bu desteği dengeliyor; haber akışı çelişkili olduğundan görünüm temkinli biçimde hafif pozitif.
```

Günlük analiz raporları: `reports/` klasörü. Ayarlar: `config.yaml`.
