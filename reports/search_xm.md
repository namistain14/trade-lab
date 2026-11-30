# XM verisiyle geniş strateji taraması (1 dakikalık mumlar, gerçek spread)

Her üründe 1.320 ayar denendi. Bir ayarın sayılması için spread düşüldükten sonra **1. ayda ve 2. ayda** kârlı olması ve her birinde en az 40 işlem yapması gerekiyor. Sonra hiç görmediği **3. ayda** sınanıyor.

| Ürün | Gün | 15 dk hareket (R) | XM spread | Denenen ayar | 1. ve 2. ayda kârlı | Bunlardan 3. ayda da kârlı | Kıyas: tüm ayarlardan 3. ayda kârlı |
|---|---|---|---|---|---|---|---|
| Altın (GOLD) | 65 | 8.58 | 0.5485 | 1320 | 33 | 20 | 213 |
| Nasdaq (US100Cash) | 65 | 37.82 | 2.9 | 1320 | 23 | 8 | 214 |
| Dow Jones (US30Cash) | 65 | 44.6 | 6 | 1320 | 31 | 12 | 121 |
| DAX (GER40Cash) | 65 | 32.68 | 2.6 | 1320 | 28 | 12 | 183 |
| Petrol WTI (OILCash) | 65 | 0.355 | 0.05275 | 1320 | 43 | 17 | 71 |
| Petrol Brent (BRENTCash) | 65 | 0.3575 | 0.05293 | 1320 | 35 | 6 | 58 |
| Bitcoin (BTCUSD) | 65 | 213.2 | 40 | 1320 | 22 | 10 | 90 |
| Ethereum (ETHUSD) | 65 | 8.195 | 3 | 1320 | 3 | 0 | 14 |

## İlk iki ayda en iyi çıkan ayarlar ve 3. aydaki sonuçları

Net = spread düşülmüş, 1 birim (altın ve petrolde 0,01 lot; endeks ve kriptoda 1 kontrat) için fiyat puanı.

| Ürün | Strateji | Saat (sunucu) | Stop / hedef (R) | 1. ay net (işlem) | 2. ay net (işlem) | **3. ay net (işlem)** | 3. ay kârlı gün |
|---|---|---|---|---|---|---|---|
| Altın (GOLD) | 60 dk kırılımın tersine | öğlen 12-16:30 | 2.0 / takip | +246 (55) | +55.51 (46) | **+93.57** (54) | 11/22 |
| Altın (GOLD) | 120 dk ortalamadan 3.0 sapma: ortalamaya dönüş | tüm gün | 2.0 / 2.0 | +56.68 (60) | +211 (51) | **+29.56** (65) | 11/22 |
| Altın (GOLD) | 120 dk ortalamadan 2.0 sapma: ortalamaya dönüş | tüm gün | 2.0 / 2.0 | +20.56 (125) | +213.8 (86) | **-164.3** (121) | 8/22 |
| Altın (GOLD) | 15 dk kırılımın tersine | New York 16:30-19 | 2.0 / 1.0 | +183 (101) | +46.4 (73) | **-246.7** (81) | 7/22 |
| Altın (GOLD) | 5 dk kırılımın tersine | New York 16:30-19 | 2.0 / 1.0 | +182.7 (113) | +16.55 (75) | **-313.5** (95) | 4/22 |
| Altın (GOLD) | 60 dk kırılımın tersine | tüm gün | 2.0 / 1.0 | +51.71 (231) | +133.2 (162) | **-284.9** (197) | 7/22 |
| Altın (GOLD) | 120 dk ortalamadan 2.0 sapma: ortalamaya dönüş | tüm gün | 2.0 / takip | +17.22 (121) | +137.5 (77) | **+67.1** (113) | 13/22 |
| Altın (GOLD) | 20 dk ortalamadan 2.0 sapma: aynı yönde | öğlen 12-16:30 | 2.0 / takip | +74.47 (57) | +77.67 (46) | **+148.9** (58) | 15/22 |
| Nasdaq (US100Cash) | 30 dk kırılımın tersine | tüm gün | 2.0 / 2.0 | +88.58 (188) | +1403 (249) | **-2653** (468) | 9/22 |
| Nasdaq (US100Cash) | 30 dk kırılımın tersine | tüm gün | 2.0 / takip | +1062 (153) | +325.8 (227) | **-3389** (479) | 8/22 |
| Nasdaq (US100Cash) | 15 dk kırılımın tersine | öğlen 12-16:30 | 2.0 / 2.0 | +50.66 (57) | +1188 (81) | **+187.8** (143) | 9/22 |
| Nasdaq (US100Cash) | 30 dk kırılımın tersine | öğlen 12-16:30 | 1.0 / takip | +659.4 (119) | +574.1 (167) | **+88.97** (249) | 10/22 |
| Nasdaq (US100Cash) | 15 dk kırılımın tersine | öğlen 12-16:30 | 1.0 / takip | +885.3 (142) | +296 (194) | **+342.5** (302) | 11/22 |
| Nasdaq (US100Cash) | 30 dk kırılımın tersine | öğlen 12-16:30 | 1.0 / 2.0 | +89.05 (92) | +911.9 (130) | **+238.2** (195) | 13/22 |
| Nasdaq (US100Cash) | 30 dk kırılımın tersine | öğlen 12-16:30 | 2.0 / 2.0 | +124 (58) | +808.3 (80) | **+245.3** (127) | 8/22 |
| Nasdaq (US100Cash) | 15 dk kırılımın tersine | öğlen 12-16:30 | 1.0 / 2.0 | +275.5 (93) | +627.6 (137) | **+434.6** (226) | 13/22 |
| Dow Jones (US30Cash) | 20 dk ortalamadan 2.0 sapma: aynı yönde | New York 16:30-19 | 2.0 / takip | +1029 (77) | +2242 (83) | **+2598** (110) | 12/22 |
| Dow Jones (US30Cash) | 15 dk kırılım yönünde | New York 16:30-19 | 2.0 / takip | +839.2 (87) | +2056 (95) | **+1498** (149) | 12/22 |
| Dow Jones (US30Cash) | 20 dk ortalamadan 2.0 sapma: aynı yönde | New York 16:30-19 | 1.0 / 2.0 | +1195 (119) | +1354 (136) | **+900** (185) | 11/22 |
| Dow Jones (US30Cash) | 15 dk kırılım yönünde | tüm gün | 2.0 / takip | +513.2 (206) | +1922 (255) | **-1790** (412) | 9/22 |
| Dow Jones (US30Cash) | 30 dk kırılım yönünde | New York 16:30-19 | 2.0 / takip | +289.2 (77) | +1813 (76) | **+1900** (110) | 11/22 |
| Dow Jones (US30Cash) | 20 dk ortalamadan 2.0 sapma: aynı yönde | tüm gün | 2.0 / takip | +854.5 (186) | +987.7 (242) | **-182.2** (343) | 11/22 |
| Dow Jones (US30Cash) | 5 dk kırılım yönünde | New York 16:30-19 | 2.0 / takip | +270.4 (102) | +1551 (111) | **+1859** (204) | 13/22 |
| Dow Jones (US30Cash) | 20 dk ortalamadan 2.0 sapma: aynı yönde | New York 16:30-19 | 2.0 / 2.0 | +522.1 (101) | +1283 (115) | **+1221** (158) | 12/22 |
| DAX (GER40Cash) | 20 dk ortalamadan 2.0 sapma: ortalamaya dönüş | tüm gün | 2.0 / takip | +709.6 (157) | +1080 (173) | **+802.9** (228) | 13/22 |
| DAX (GER40Cash) | 20 dk ortalamadan 2.0 sapma: ortalamaya dönüş | Londra 10-12 | 2.0 / takip | +662.1 (48) | +791.9 (52) | **-5.663** (71) | 12/22 |
| DAX (GER40Cash) | 120 dk kırılımın tersine | tüm gün | 2.0 / takip | +84.38 (124) | +1072 (125) | **-350.2** (179) | 11/22 |
| DAX (GER40Cash) | 5 dk kırılımın tersine | Londra 10-12 | 2.0 / takip | +183.4 (60) | +908.7 (57) | **+589.3** (70) | 12/22 |
| DAX (GER40Cash) | 5 dk kırılım yönünde | Londra 10-12 | 2.0 / takip | +264.4 (57) | +801.7 (61) | **+240.9** (75) | 10/22 |
| DAX (GER40Cash) | 60 dk ortalamadan 2.0 sapma: aynı yönde | Londra 10-12 | 2.0 / takip | +227 (40) | +769.9 (40) | **+225.1** (47) | 7/22 |
| DAX (GER40Cash) | 120 dk kırılımın tersine | Londra 10-12 | 2.0 / takip | +272.4 (45) | +629.1 (42) | **+554.5** (48) | 12/22 |
| DAX (GER40Cash) | 20 dk ortalamadan 2.0 sapma: ortalamaya dönüş | öğlen 12-16:30 | 2.0 / takip | +625.2 (53) | +87.78 (73) | **+375.5** (78) | 12/22 |
| Petrol WTI (OILCash) | 60 dk ortalamadan 2.0 sapma: aynı yönde | New York 16:30-19 | 2.0 / takip | +10.38 (40) | +7.291 (43) | **-2.003** (45) | 10/22 |
| Petrol WTI (OILCash) | 20 dk ortalamadan 2.0 sapma: aynı yönde | New York 16:30-19 | 2.0 / takip | +6.564 (55) | +10.87 (49) | **+2.629** (56) | 12/22 |
| Petrol WTI (OILCash) | 30 dk kırılım yönünde | New York 16:30-19 | 2.0 / takip | +6.265 (49) | +10.2 (49) | **+0.4636** (55) | 10/22 |
| Petrol WTI (OILCash) | 15 dk kırılım yönünde | tüm gün | 2.0 / 2.0 | +7.521 (224) | +7.083 (197) | **-9.41** (203) | 11/22 |
| Petrol WTI (OILCash) | 60 dk kırılım yönünde | tüm gün | 2.0 / 2.0 | +6.68 (186) | +7.456 (168) | **-9.596** (173) | 8/22 |
| Petrol WTI (OILCash) | 15 dk kırılım yönünde | New York 16:30-19 | 2.0 / takip | +4.909 (56) | +8.109 (54) | **+0.4715** (59) | 11/22 |
| Petrol WTI (OILCash) | 30 dk kırılım yönünde | New York 16:30-19 | 1.0 / 2.0 | +4.45 (71) | +8.508 (75) | **-1.418** (80) | 9/22 |
| Petrol WTI (OILCash) | 120 dk ortalamadan 2.0 sapma: ortalamaya dönüş | New York 16:30-19 | 2.0 / takip | +5.371 (43) | +6.683 (42) | **-8.276** (48) | 7/22 |
| Petrol Brent (BRENTCash) | 60 dk ortalamadan 2.0 sapma: ortalamaya dönüş | öğlen 12-16:30 | 2.0 / 2.0 | +8.315 (72) | +6.145 (71) | **-4.954** (88) | 6/22 |
| Petrol Brent (BRENTCash) | 20 dk ortalamadan 2.0 sapma: aynı yönde | New York 16:30-19 | 2.0 / takip | +2.248 (55) | +12.14 (46) | **+3.12** (59) | 11/22 |
| Petrol Brent (BRENTCash) | 30 dk kırılım yönünde | New York 16:30-19 | 2.0 / takip | +0.9977 (52) | +11.72 (44) | **+0.6182** (58) | 10/22 |
| Petrol Brent (BRENTCash) | 120 dk kırılımın tersine | öğlen 12-16:30 | 2.0 / takip | +7.44 (59) | +4.969 (56) | **-7.409** (69) | 6/22 |
| Petrol Brent (BRENTCash) | 60 dk kırılımın tersine | öğlen 12-16:30 | 2.0 / 2.0 | +11.76 (76) | +0.09395 (67) | **-3.032** (80) | 8/22 |
| Petrol Brent (BRENTCash) | 20 dk ortalamadan 2.0 sapma: aynı yönde | Londra 10-12 | 2.0 / 2.0 | +4.594 (46) | +7.264 (50) | **+0.6297** (53) | 10/22 |
| Petrol Brent (BRENTCash) | 20 dk ortalamadan 2.0 sapma: aynı yönde | New York 16:30-19 | 2.0 / 2.0 | +3.025 (60) | +8.648 (64) | **+2.478** (59) | 12/22 |
| Petrol Brent (BRENTCash) | 15 dk kırılım yönünde | New York 16:30-19 | 2.0 / takip | +0.5338 (58) | +10.77 (49) | **-0.665** (66) | 10/22 |
| Bitcoin (BTCUSD) | 60 dk ortalamadan 2.0 sapma: ortalamaya dönüş | New York 16:30-19 | 2.0 / takip | +4562 (65) | +1315 (54) | **-6884** (94) | 8/22 |
| Bitcoin (BTCUSD) | 30 dk kırılımın tersine | akşam 19-21 | 2.0 / 1.0 | +3513 (57) | +1618 (53) | **+1791** (72) | 14/22 |
| Bitcoin (BTCUSD) | 20 dk ortalamadan 2.0 sapma: aynı yönde | New York 16:30-19 | 2.0 / 2.0 | +4446 (80) | +583.1 (71) | **-152** (111) | 10/22 |
| Bitcoin (BTCUSD) | 15 dk kırılımın tersine | akşam 19-21 | 2.0 / 1.0 | +1739 (62) | +3099 (67) | **-1493** (79) | 10/22 |
| Bitcoin (BTCUSD) | 5 dk kırılımın tersine | akşam 19-21 | 1.0 / 2.0 | +2768 (72) | +1677 (58) | **-868.5** (71) | 10/22 |
| Bitcoin (BTCUSD) | 15 dk kırılımın tersine | akşam 19-21 | 1.0 / 2.0 | +925 (64) | +3435 (55) | **-1387** (67) | 8/22 |
| Bitcoin (BTCUSD) | 60 dk ortalamadan 2.0 sapma: ortalamaya dönüş | tüm gün | 2.0 / takip | +707.3 (165) | +3271 (140) | **+2402** (179) | 13/22 |
| Bitcoin (BTCUSD) | 5 dk kırılımın tersine | akşam 19-21 | 2.0 / 1.0 | +1843 (74) | +1928 (61) | **+1651** (101) | 12/22 |
| Ethereum (ETHUSD) | 20 dk ortalamadan 2.0 sapma: ortalamaya dönüş | akşam 19-21 | 2.0 / 2.0 | +67.14 (44) | +79.5 (40) | **-155.9** (39) | 4/22 |
| Ethereum (ETHUSD) | 15 dk kırılımın tersine | akşam 19-21 | 2.0 / 2.0 | +6.146 (43) | +91.03 (45) | **-162.8** (42) | 5/22 |
| Ethereum (ETHUSD) | 5 dk kırılımın tersine | akşam 19-21 | 2.0 / 2.0 | +2.636 (45) | +76.49 (44) | **-141.9** (42) | 6/22 |

## En tutarlı bulgu: Dow Jones, New York açılışında hareket yönünde, geniş takip eden stop

Sunucu saati 16:30–19:00 (TR 17:30–20:00) arası giriş, stop = 2 R (yaklaşık 89 puan) ve fiyatı takip eder, gün sonunda kapanır.
Net puan (XM spread'i 6 puan düşülmüş, 1 kontrat = 1 lot; 0,1 lot için 10'a böl ve dolar oku). 65 iş günü, 3 ay.

| Giriş sinyali | 1. ay (işlem) | 2. ay (işlem) | 3. ay (işlem) | İşlem başına | Kârlı gün | En büyük düşüş | En kötü gün |
|---|---|---|---|---|---|---|---|
| 5 dk kırılım | +270 (102) | +1.551 (111) | +1.859 (204) | +8,8 | 37/65 | 840 | −494 |
| 15 dk kırılım | +839 (87) | +2.056 (95) | +1.498 (149) | +13,3 | 41/65 | 394 | −384 |
| 30 dk kırılım | +289 (77) | +1.813 (76) | +1.900 (110) | +15,2 | 38/65 | 872 | −255 |
| 60 dk kırılım | −198 (63) | +1.394 (60) | +2.944 (72) | +21,2 | 36/65 | 552 | −300 |
| 20 dk ortalamadan 2 sapma, aynı yönde | +1.029 (77) | +2.242 (83) | +2.598 (110) | +21,7 | 40/65 | 604 | −266 |

Uyarılar: stop 1 R'ye daraltılınca kâr kayboluyor; aynı kural Nasdaq'ta yalnızca 3. ayda, DAX'ta zayıf çalışıyor;
10.000'den fazla ayar arasından seçildi ve yalnızca 65 gün var. Gerçek paradan önce demo hesapta canlı sınanmalı.
