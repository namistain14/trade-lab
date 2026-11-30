# Kırılım + takip eden stop: hangi üründe daha iyi çalışıyor?

Aynı strateji, aynı saatler (TR 10:00–12:00 ve 16:30–19:00), saniyelik veri. Mesafeler her ürünün kendi tipik 15 dakikalık hareketine (R) göre ölçeklendi. İşlemler masrafsız fiyattan hesaplandı; **işlem başına brüt kazanç = o ürünün kaldırabileceği en yüksek masraf (spread + komisyon)**. Ayar önceki 2 ayda seçildi, son 1 ayda sınandı.

| Ürün | Fiyat | 15 dk hareket (R) | Seçilen ayar | Son 1 ay: işlem/gün | Son 1 ay: işlem başına brüt | Önceki 2 ay: işlem başına brüt | Kaldırabileceği masraf / R | Yazı-tura (kıyas) | Veri kaynağında spread |
|---|---|---|---|---|---|---|---|---|---|
| Altın (Binance token, önceki test) | 3,623 | 8.31 | 1 dk kırılım, stop 0.831 | 194 | 0.172 | 0.108 | %2.1 | 0.0088 | — |
| Bitcoin | 59,958 | 247.25 | 1 dk kırılım, stop 24.72 | 285 | 2.03 | 7.62 | %0.8 | -1.13 | — |
| Ethereum | 1,670 | 9.82 | 1 dk kırılım, stop 0.982 | 290 | -0.027 | 0.067 | %-0.3 | -0.135 | — |
| Solana | 72.03 | 0.485 | 1 dk kırılım, stop 0.170 | 79 | -0.0063 | 0.0030 | %-1.3 | -0.0059 | — |

## Altın (Binance token, önceki test) — 63 gün (2026-09-02 – 2026-11-27), R = 8.31, fiyatın değiştiği saniye oranı %12

| Ayar | Önceki 2 ay: brüt/işlem | Son 1 ay: brüt/işlem | Son 1 ay: işlem | Son 1 ay: brüt toplam | Brüt kârlı gün (son 1 ay) |
|---|---|---|---|---|---|
| 1 dk, stop 0.831 ← seçilen | 0.108 | 0.172 | 4065 | 699.31 | 18/21 |
| 1 dk, stop 1.66 | 0.048 | 0.148 | 2498 | 368.80 | 18/21 |
| 1 dk, stop 2.91 | -0.106 | 0.162 | 1362 | 221.30 | 12/21 |
| 5 dk, stop 0.831 | 0.112 | 0.189 | 1958 | 369.88 | 18/21 |
| 5 dk, stop 1.66 | 0.0048 | 0.188 | 1354 | 254.77 | 16/21 |
| 5 dk, stop 2.91 | -0.130 | 0.114 | 917 | 104.47 | 11/21 |
| 15 dk, stop 0.831 | 0.107 | 0.220 | 1126 | 247.24 | 16/21 |
| 15 dk, stop 1.66 | 0.0033 | 0.249 | 777 | 193.61 | 15/21 |
| 15 dk, stop 2.91 | -0.091 | 0.176 | 550 | 96.58 | 12/21 |
| yazı-tura, stop 1.66 | 0.022 | -0.0076 | 3341 | -25.38 | 11/21 |

## Bitcoin — 63 gün (2026-09-02 – 2026-11-27), R = 247.25, fiyatın değiştiği saniye oranı %63

| Ayar | Önceki 2 ay: brüt/işlem | Son 1 ay: brüt/işlem | Son 1 ay: işlem | Son 1 ay: brüt toplam | Brüt kârlı gün (son 1 ay) |
|---|---|---|---|---|---|
| 1 dk, stop 24.72 ← seçilen | 7.62 | 2.03 | 5985 | 12,167 | 16/21 |
| 1 dk, stop 49.45 | 8.02 | 1.15 | 3547 | 4,084 | 13/21 |
| 1 dk, stop 86.54 | 9.29 | 1.95 | 1900 | 3,701 | 14/21 |
| 5 dk, stop 24.72 | 7.68 | 1.43 | 2868 | 4,113 | 14/21 |
| 5 dk, stop 49.45 | 8.86 | 0.403 | 1865 | 751.28 | 13/21 |
| 5 dk, stop 86.54 | 10.72 | 2.92 | 1133 | 3,311 | 13/21 |
| 15 dk, stop 24.72 | 7.43 | 1.99 | 1725 | 3,426 | 12/21 |
| 15 dk, stop 49.45 | 8.37 | 2.28 | 1122 | 2,557 | 14/21 |
| 15 dk, stop 86.54 | 10.88 | 7.70 | 694 | 5,344 | 15/21 |
| yazı-tura, stop 49.45 | 0.775 | -3.57 | 5946 | -21,208 | 5/21 |

## Ethereum — 63 gün (2026-09-02 – 2026-11-27), R = 9.82, fiyatın değiştiği saniye oranı %62

| Ayar | Önceki 2 ay: brüt/işlem | Son 1 ay: brüt/işlem | Son 1 ay: işlem | Son 1 ay: brüt toplam | Brüt kârlı gün (son 1 ay) |
|---|---|---|---|---|---|
| 1 dk, stop 0.982 ← seçilen | 0.067 | -0.027 | 6084 | -161.71 | 9/21 |
| 1 dk, stop 1.96 | 0.079 | -0.042 | 3386 | -141.31 | 7/21 |
| 1 dk, stop 3.44 | 0.145 | -0.094 | 1741 | -163.18 | 11/21 |
| 5 dk, stop 0.982 | 0.083 | -0.0073 | 2843 | -20.69 | 10/21 |
| 5 dk, stop 1.96 | 0.103 | -0.0008 | 1768 | -1.41 | 10/21 |
| 5 dk, stop 3.44 | 0.210 | 0.087 | 1059 | 92.65 | 11/21 |
| 15 dk, stop 0.982 | 0.083 | 0.020 | 1706 | 34.03 | 11/21 |
| 15 dk, stop 1.96 | 0.111 | 0.077 | 1069 | 82.75 | 11/21 |
| 15 dk, stop 3.44 | 0.217 | 0.239 | 670 | 160.40 | 14/21 |
| yazı-tura, stop 1.96 | -0.072 | -0.234 | 5605 | -1,313 | 2/21 |

## Solana — 63 gün (2026-09-02 – 2026-11-27), R = 0.485, fiyatın değiştiği saniye oranı %45

| Ayar | Önceki 2 ay: brüt/işlem | Son 1 ay: brüt/işlem | Son 1 ay: işlem | Son 1 ay: brüt toplam | Brüt kârlı gün (son 1 ay) |
|---|---|---|---|---|---|
| 1 dk, stop 0.049 | 0.0006 | -0.0037 | 6060 | -22.20 | 6/21 |
| 1 dk, stop 0.097 | 0.0016 | -0.0047 | 3222 | -14.99 | 7/21 |
| 1 dk, stop 0.170 ← seçilen | 0.0030 | -0.0063 | 1654 | -10.46 | 8/21 |
| 5 dk, stop 0.049 | 0.0010 | -0.0037 | 2838 | -10.37 | 6/21 |
| 5 dk, stop 0.097 | 0.0029 | -0.0033 | 1677 | -5.51 | 9/21 |
| 5 dk, stop 0.170 | 0.0034 | -0.0042 | 1026 | -4.28 | 9/21 |
| 15 dk, stop 0.049 | -0.0003 | -0.0022 | 1699 | -3.67 | 7/21 |
| 15 dk, stop 0.097 | 0.0025 | -0.0017 | 1018 | -1.72 | 11/21 |
| 15 dk, stop 0.170 | 0.0016 | 0.0005 | 636 | 0.295 | 12/21 |
| yazı-tura, stop 0.097 | -0.0052 | -0.0072 | 4960 | -35.63 | 4/21 |
