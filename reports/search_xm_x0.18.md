# XM verisiyle geniş strateji taraması (1 dakikalık mumlar, gerçek spread)

Her üründe 1.320 ayar denendi. Bir ayarın sayılması için spread düşüldükten sonra **1. ayda ve 2. ayda** kârlı olması ve her birinde en az 40 işlem yapması gerekiyor. Sonra hiç görmediği **3. ayda** sınanıyor.

| Ürün | Gün | 15 dk hareket (R) | XM spread | Denenen ayar | 1. ve 2. ayda kârlı | Bunlardan 3. ayda da kârlı | Kıyas: tüm ayarlardan 3. ayda kârlı |
|---|---|---|---|---|---|---|---|
| Altın (GOLD) | 65 | 8.58 | 0.09872 | 1320 | 113 | 56 | 405 |

## İlk iki ayda en iyi çıkan ayarlar ve 3. aydaki sonuçları

Net = spread düşülmüş, 1 birim (altın ve petrolde 0,01 lot; endeks ve kriptoda 1 kontrat) için fiyat puanı.

| Ürün | Strateji | Saat (sunucu) | Stop / hedef (R) | 1. ay net (işlem) | 2. ay net (işlem) | **3. ay net (işlem)** | 3. ay kârlı gün |
|---|---|---|---|---|---|---|---|
| Altın (GOLD) | 5 dk kırılımın tersine | tüm gün | 0.5 / takip | +223.1 (1448) | +141.5 (1104) | **+8.652** (1375) | 10/22 |
| Altın (GOLD) | 60 dk kırılımın tersine | tüm gün | 2.0 / 1.0 | +155.9 (231) | +206.3 (162) | **-196.4** (197) | 7/22 |
| Altın (GOLD) | 5 dk kırılımın tersine | öğlen 12-16:30 | 0.5 / takip | +190.8 (477) | +161.2 (363) | **-106** (479) | 9/22 |
| Altın (GOLD) | 60 dk kırılımın tersine | öğlen 12-16:30 | 2.0 / takip | +271.2 (55) | +76.15 (46) | **+117.9** (54) | 12/22 |
| Altın (GOLD) | 120 dk ortalamadan 2.0 sapma: ortalamaya dönüş | tüm gün | 2.0 / 2.0 | +77.38 (125) | +252.6 (86) | **-110** (121) | 8/22 |
| Altın (GOLD) | 60 dk ortalamadan 2.0 sapma: ortalamaya dönüş | tüm gün | 2.0 / 1.0 | +57.58 (224) | +271.7 (169) | **-208.7** (200) | 9/22 |
| Altın (GOLD) | 120 dk ortalamadan 3.0 sapma: ortalamaya dönüş | tüm gün | 2.0 / 2.0 | +84.44 (60) | +234 (51) | **+58.92** (65) | 11/22 |
| Altın (GOLD) | 15 dk kırılımın tersine | New York 16:30-19 | 2.0 / 1.0 | +228.3 (101) | +79.05 (73) | **-210.4** (81) | 7/22 |
