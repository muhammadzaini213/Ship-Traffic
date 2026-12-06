<!-- Draf laporan tertulis (brief: PDF 4–6 halaman, Nunito 11, spasi tunggal; template menyusul).
     Angka diambil dari results/tables. Bagian Hasil dan Kesimpulan wajib ditinjau tim sebelum dikumpulkan. -->

# Deteksi Kapal pada Citra Sentinel-1 di Koridor Masalembo dengan CA-CFAR dan Konfirmasi Polarisasi VH

**Kelompok 9B:** Muhammad Athif Azzaky (11231052), Muhammad Zaini (11241064), Terrano Jazil Fadiatmoko (11241082)
Program Studi Informatika, Institut Teknologi Kalimantan

## Abstrak

Koridor Masalembo di Laut Jawa merupakan jalur pelayaran Jawa–Kalimantan–Sulawesi yang rawan kecelakaan, terakhir tenggelamnya KMP Virgo Transport 8 pada 13 September 2026. Proyek ini membangun pipeline pengolahan citra untuk mendeteksi kapal pada 12 citra radar Sentinel-1 (VV dan VH, Juli–Desember 2026) di AOI laut terbuka 20 × 20 km. Pipeline terdiri atas konversi desibel dan masker tepi, perbandingan filter speckle, segmentasi CA-CFAR berdistribusi Gamma yang dibandingkan dengan Otsu, morfologi closing dan pelabelan komponen terhubung, ekstraksi fitur bentuk, intensitas, dan tekstur GLCM, serta konfirmasi pada kanal VH. Evaluasi terhadap 295 titik kebenaran dasar berlabel manual menghasilkan precision 0,94, recall 0,88, dan F1 0,91; F1 pada enam tanggal uji yang dilabel setelah pipeline dibekukan sebesar 0,95. Otsu gagal total (F1 < 0,01), sedangkan konfirmasi VH menurunkan alarm palsu dari 59 menjadi 2. Rata-rata terdeteksi 2,7 kapal per akuisisi (0,72 kapal per 100 km²) dengan median panjang 121 m.

**Kata kunci:** Sentinel-1, SAR, deteksi kapal, CFAR, Otsu, morfologi, Masalembo

## 1. Pendahuluan

### 1.1 Latar Belakang

Perairan Masalembo menghubungkan Jawa, Kalimantan, dan Sulawesi, dan dikenal rawan kecelakaan karena arus dari beberapa perairan bertemu di sana. Kecelakaan yang tercatat antara lain KMP Tampomas II (1981), KM Senopati Nusantara (2006), dan kebakaran KMP Mutiara Sentosa I (2017) (Marup, 2026). Pada dini hari 13 September 2026, KMP Virgo Transport 8 rute Surabaya–Banjarmasin tenggelam di perairan ini dengan 243 orang di dalamnya (Fauzi, 2026); hingga 15 September, 6 orang meninggal dan 129 masih dicari (Fatir, 2026).

Pemantauan lalu lintas kapal biasanya memakai AIS, tetapi tidak semua kapal memancarkannya. Citra radar apertur sintetis (SAR) merekam kapal pada malam hari dan dalam cuaca berawan, sehingga dapat memberi gambaran trafik yang tidak bergantung pada pemancar di kapal.

### 1.2 Tujuan

1. Membangun pipeline deteksi kapal dari citra Sentinel-1 dengan sedikitnya lima teknik pengolahan citra, dari prapemrosesan sampai ekstraksi fitur.
2. Membandingkan teknik pada tiap tahap (filter speckle, Otsu vs CFAR, aturan VH vs machine learning) dan mengukur efeknya dengan precision, recall, dan F1.
3. Memperkirakan jumlah, kepadatan, dan ukuran kapal di AOI selama 12 akuisisi.

### 1.3 Tinjauan Pustaka

Fitriani, Gaol dan Kushardono (2019) mendeteksi kapal ikan di Laut Jawa dengan CFAR pada Sentinel-1 dan mencocokkannya dengan data VMS; hanya 7,06% deteksi yang cocok dengan VMS, yang menunjukkan banyak kapal tidak terpantau oleh sistem pelacak. Pelich et al. (2019) memanfaatkan kedua polarisasi Sentinel-1 untuk deteksi kapal skala besar dan memvalidasinya dengan AIS, dengan tingkat deteksi di atas 80% untuk kapal lebih dari 60 m. Detektor CFAR menetapkan ambang adaptif dari statistik latar di sekitar setiap piksel sehingga laju alarm palsu tetap (Gandhi dan Kassam, 1988). Speckle pada SAR dapat diredam dengan filter statistik lokal Lee (Lee, 1980), sedangkan metode Otsu (Otsu, 1979) menjadi pembanding ambang global.

## 2. Metodologi

### 2.1 Data dan AOI

AOI berupa persegi 20 × 20 km di laut terbuka koridor Masalembo, berpusat di 114,5576° BT, 5,2161° LS, dipilih sebagai kandidat terpadat yang seluruhnya laut. Data terdiri atas 12 akuisisi Sentinel-1D IW GRDH (VV dan VH) dari lintasan yang sama setiap 12 hari, 12 Juli–3 Desember 2026, diproyeksikan ke UTM 50S dengan piksel 10 m (2.000 × 2.000 px).

Kebenaran dasar dibuat dengan alat pelabelan berbasis browser yang menampilkan citra per petak 4 × 4 km tanpa hasil detektor: 295 titik (34 kapal, 261 bukan_kapal). Enam tanggal pertama menjadi set pengembangan; enam tanggal sisanya menjadi set uji yang dilabel setelah pipeline dibekukan. Dua anggota melabel ulang secara buta; kesepakatan positif kelas kapal dengan label utama 0,88 dan 0,85.

### 2.2 Pipeline

| Tahap | Teknik | Parameter | Justifikasi |
|---|---|---|---|
| Prapemrosesan | Konversi intensitas ke dB | 10·log₁₀ | Rentang hamburan balik sangat lebar; dB memudahkan visualisasi dan statistik |
| Prapemrosesan | Masker tepi dan penanda laut tenang | tepi 40 px; median VV < −20 dB | Membuang artefak batas potongan; tanggal laut tenang dianalisis terpisah |
| Peningkatan kualitas | Filter speckle Lee vs median | jendela 3, 5, 7 | Mengukur peredaman speckle (ENL) dan kehilangan kontras kapal |
| Segmentasi | CA-CFAR Gamma vs Otsu | Pfa 10⁻⁶, ENL 3,7, guard 21 px, training 85 px | CFAR menyesuaikan ambang dengan latar laut lokal |
| Morfologi | Closing disk(1) + pelabelan komponen | komponen ≥ 5 px | Menyatukan fragmen kapal, membuang bintik speckle |
| Ekstraksi fitur | Bentuk, intensitas, tekstur GLCM | 13 fitur; GLCM 32 level, potongan 21 × 21 px | Menggambarkan objek dalam satuan fisik |
| Konfirmasi | Puncak VH lolos ambang CFAR | Pfa dan ENL sama | Kapal logam tetap terang di VH, riak laut tidak |

Guard 21 px dipilih lebih besar dari diameter kapal persentil 90 (≈ 10 px) agar kapal tidak ikut menaikkan estimasi latar. CFAR dijalankan pada citra asli, bukan citra hasil filter, karena filter membuat piksel saling berkorelasi sehingga asumsi distribusi Gamma tidak lagi berlaku (Bagian 3.1).

### 2.3 Evaluasi

Centroid deteksi dicocokkan satu-satu dengan titik kebenaran dasar pada tanggal yang sama dalam toleransi 10 px (100 m), di luar zona tepi 40 px. Metrik yang dihitung: precision, recall, F1, dan IoU objek, untuk tiap tahap pipeline (A Otsu, B CFAR mentah, C CFAR + morfologi, D C + konfirmasi VH). Sebagai bonus, regresi logistik dan random forest dibandingkan dengan aturan VH menggunakan validasi leave-one-date-out.

## 3. Hasil dan Pembahasan

### 3.1 Prapemrosesan dan Peningkatan Kualitas

Median VV laut berkisar −15,9 sampai −19,0 dB pada sembilan tanggal pertama, tetapi turun menjadi −21,1, −26,0, dan −26,2 dB pada 9 November, 21 November, dan 3 Desember. Ketiga tanggal ini ditandai laut sangat tenang; pada 3 Desember 11,9% piksel VV bernilai nol (di bawah noise floor).

| Filter | ENL laut | Perubahan kontras kapal (dB) |
|---|---|---|
| Asli | 3,7 | 0,0 |
| Lee 7 × 7 | 26,3 | −1,0 |
| Median 7 × 7 | 28,1 | −10,4 |

Lee 7 × 7 meningkatkan ENL dari 3,7 menjadi 26,3 dengan kehilangan kontras kapal hanya 1,0 dB, sedangkan median 7 × 7 menghapus kapal kecil (luas median objek turun menjadi 0 px). Lee 7 × 7 dipilih untuk visualisasi. Namun, ketika CFAR dijalankan pada citra Lee dengan ENL terukurnya (≈ 26), jumlah objek naik dari 30 menjadi 1.044 karena piksel hasil filter saling berkorelasi. Dengan ENL 3,7, citra Lee dan citra asli memberi jumlah objek yang sama, sehingga filter tidak menambah manfaat untuk deteksi dan CFAR memakai citra asli.

### 3.2 Segmentasi dan Morfologi

| Tahap | Deteksi | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| A. Otsu | 105.275 | 9 | 105.266 | 24 | 0,00 | 0,27 | 0,00 |
| B. CFAR mentah | 1.592 | 33 | 1.558 | 0 | 0,02 | 1,00 | 0,04 |
| C. CFAR + morfologi | 92 | 32 | 59 | 1 | 0,35 | 0,97 | 0,52 |
| D. C + konfirmasi VH | 32 | 29 | 2 | 4 | 0,94 | 0,88 | 0,91 |

![Otsu vs CFAR](../results/figures/03_otsu_vs_cfar.png)
*Gambar 1. Segmentasi Otsu dan CA-CFAR pada AOI 20 × 20 km.*

Ambang Otsu jatuh 0,5–2,9 dB di bawah median laut dan meloloskan 59–69% piksel: karena kapal hanya menempati sebagian sangat kecil citra, Otsu memisahkan dua sisi distribusi laut, bukan kapal dari laut, sehingga menghasilkan lebih dari 100 ribu objek. Menaikkan ambang Otsu sampai +10 dB pun tetap memberi 983 objek pada 3 Desember. CFAR menemukan semua kapal (recall 1,00) tetapi masih menyisakan banyak bintik speckle. Morfologi closing disk(1) dengan batas luas 5 px membuang 96% alarm palsu dengan kehilangan satu kapal.

Jumlah objek CFAR stabil terhadap ukuran jendela: guard 11–31 px dan training 61–121 px memberi 30–35 objek. Pada sembilan tanggal laut normal, Pfa 10⁻⁵ sampai 10⁻⁸ memberi jumlah objek yang hampir sama. Sebaliknya, pada laut tenang 3 Desember CFAR menghasilkan 53 objek, sebagian besar bintik di atas latar yang mendekati noise floor.

### 3.3 Ekstraksi Fitur

Tiga belas fitur dihitung untuk setiap objek: bentuk (luas, sumbu mayor dan minor, rasio aspek, kekompakan), intensitas (puncak VV dan VH, kontras terhadap latar, selisih VV−VH), dan tekstur GLCM (contrast, homogeneity, energy, correlation). Fitur dengan daya pisah tertinggi antara kapal dan bukan_kapal adalah puncak VV (AUC 0,998), intensitas rata-rata (0,997), kontras VV (0,983), dan puncak VH (0,976). Median kontras VH kapal 22,3 dB, sedangkan bukan_kapal 0,8 dB. Inilah dasar aturan konfirmasi VH: riak dan speckle yang terang di VV hampir tidak tampak di VH, sedangkan kapal tetap terang.

![Sebaran kontras VV dan VH](../results/figures/04_scatter_kontras_vv_vh.png)
*Gambar 2. Kontras VV terhadap VH; kapal dan bukan_kapal terpisah pada sumbu VH.*

Konfirmasi VH menghapus 57 dari 59 alarm palsu, hampir semuanya pada dua tanggal laut tenang (9 pada 21 November dan 48 pada 3 Desember). Dua alarm palsu tersisa pada tanggal laut normal memiliki kontras VH 15,5 dan 22,7 dB, mirip kapal. Harga dari aturan ini adalah tiga kapal yang VH-nya lemah ikut terbuang, sehingga recall turun dari 0,97 menjadi 0,88.

### 3.4 Analisis Komparatif

F1 pipeline akhir sebesar 0,89 pada set pengembangan dan 0,95 pada set uji, sehingga aturan yang dirancang pada enam tanggal pertama tidak overfit. Hasil juga tidak sensitif terhadap toleransi pencocokan di atas 10 px: toleransi 10, 20, dan 40 px memberi F1 yang sama (0,91), sedangkan 5 px memberi 0,84 karena centroid kapal panjang bergeser dari titik label.

| Model (leave-one-date-out) | F1 pengembangan | F1 uji |
|---|---|---|
| Aturan VH (pipeline utama) | 0,89 | 0,95 |
| Regresi logistik, 2 fitur | 0,89 | 0,95 |
| Regresi logistik, semua fitur | 0,89 | 0,95 |
| Random forest, semua fitur | 0,82 | 0,95 |

Regresi logistik menyamai aturan VH, dan random forest menambah empat alarm palsu pada set pengembangan. Dengan hanya 33 kapal, model yang lebih kompleks tidak memberi keuntungan, sehingga aturan VH yang sederhana dan mudah dijelaskan direkomendasikan.

Pipeline akhir mendeteksi 32 kapal pada 12 akuisisi (rata-rata 2,7 per akuisisi, 0,72 kapal per 100 km² per akuisisi), dengan median panjang 121 m (35–288 m). Jumlah per tanggal bervariasi antara 0 dan 8 kapal; kapal kerap muncul berpasangan atau berkelompok.

![Peta akhir](../results/figures/05_peta_akhir.png)
*Gambar 3. Sebaran 32 kapal hasil deteksi pada AOI selama 12 akuisisi.*

Keterbatasan utama: (1) pada laut sangat tenang VV mendekati noise floor sehingga kapal kecil dengan VH lemah terlewat; (2) objek yang lebih kecil dari 5 px (500 m²) dibuang oleh morfologi, sehingga kapal kecil sulit dideteksi pada resolusi 10 m; kapal terkecil yang terdeteksi sepanjang 35 m; (3) kebenaran dasar berasal dari interpretasi visual tanpa AIS, meski diperiksa dua pelabel buta.

## 4. Kesimpulan dan Saran

CA-CFAR Gamma pada citra asli, diikuti morfologi closing dan konfirmasi VH, mendeteksi kapal di koridor Masalembo dengan F1 0,91 (0,95 pada set uji). Otsu tidak layak untuk deteksi kapal di laut terbuka karena kapal terlalu kecil untuk membentuk puncak histogram. Filter Lee 7 × 7 paling baik untuk visualisasi tetapi tidak dipakai untuk CFAR. Fitur intensitas, terutama kontras VH, paling membedakan kapal dari bukan_kapal, dan aturan VH sederhana setara dengan regresi logistik serta lebih baik daripada random forest.

Saran pengembangan: (1) memvalidasi deteksi dengan data AIS; (2) menyesuaikan ambang VH secara khusus untuk tanggal laut tenang agar kapal dengan VH lemah tidak terbuang; (3) memperluas AOI dan periode pengamatan, termasuk menghitung trafik di sekitar waktu kecelakaan; (4) mencoba citra resolusi lebih tinggi untuk kapal kecil.

## Referensi

Fitriani, S.P., Gaol, J.L. dan Kushardono, D. (2019) 'Fishing-vessel detection using synthetic aperture radar (SAR) Sentinel-1 (case study: Java Sea)', *International Journal of Remote Sensing and Earth Sciences*, 16(2), hlm. 131–142. doi:10.30536/j.ijreses.2019.v16.a3235.

Gandhi, P.P. dan Kassam, S.A. (1988) 'Analysis of CFAR processors in nonhomogeneous background', *IEEE Transactions on Aerospace and Electronic Systems*, 24(4), hlm. 427–445.

Lee, J.S. (1980) 'Digital image enhancement and noise filtering by use of local statistics', *IEEE Transactions on Pattern Analysis and Machine Intelligence*, PAMI-2(2), hlm. 165–168.

Otsu, N. (1979) 'A threshold selection method from gray-level histograms', *IEEE Transactions on Systems, Man, and Cybernetics*, 9(1), hlm. 62–66.

Pelich, R., Chini, M., Hostache, R., Matgen, P., Lopez-Martinez, C., Nuevo, M., Ries, P. dan Eiden, G. (2019) 'Large-scale automatic vessel monitoring based on dual-polarization Sentinel-1 and AIS data', *Remote Sensing*, 11(9), 1078. doi:10.3390/rs11091078.

**Sumber berita (latar belakang kejadian)**

Fatir, M.D. (2026) 'Investigasi menyeluruh kecelakaan KMP Virgo', *ANTARA News Makassar*, 16 September. Tersedia di: https://makassar.antaranews.com/berita/638221/investigasi-menyeluruh-kecelakaan-kmp-virgo (Diakses: 7 Desember 2026).

Fauzi, A. (2026) 'KMP Virgo Transport 8 tenggelam, 107 orang selamat dan 6 meninggal', *Suara.com*, 13 September. Tersedia di: https://www.suara.com/bisnis/2026/09/13/173707/kmp-virgo-transport-8-tenggelam-107-orang-selamat-dan-6-meninggal (Diakses: 7 Desember 2026).

Marup, M. (2026) 'Riwayat panjang tragedi di Segitiga Bermuda Indonesia', *Metrotvnews.com*, 17 September. Tersedia di: https://www.metrotvnews.com/read/bw6C2rXv-riwayat-panjang-tragedi-di-segitiga-bermuda-indonesia (Diakses: 7 Desember 2026).

Data: Contains modified Copernicus Sentinel data 2026.
