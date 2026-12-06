# Proposal Proyek — Deteksi Trafik Kapal

## 1. Tema dan Sumber Kejadian

Proyek ini memantau trafik kapal di koridor Masalembo, Laut Jawa, dengan citra radar Sentinel-1. Koridor ini menghubungkan Jawa, Kalimantan, dan Sulawesi, dan dikenal rawan kecelakaan karena arus dari beberapa perairan bertemu di sana. Kecelakaan besar yang tercatat antara lain KMP Tampomas II (1981), KM Senopati Nusantara (2006), dan kebakaran KMP Mutiara Sentosa I (2017) (Marup, 2026).

Kejadian yang menjadi pemicu proyek adalah tenggelamnya KMP Virgo Transport 8 di perairan Masalembo pada dini hari 13 September 2026. Kapal berangkat dari Surabaya menuju Banjarmasin pada 12 September dengan 243 orang dan 89 kendaraan menurut manifes (Fauzi, 2026). Hingga 15 September, 108 orang selamat, 6 meninggal, dan 129 masih dicari, sementara Basarnas memperluas area pencarian dari sekitar 2.600 menjadi 4.600 mil laut (Fatir, 2026). Amnesty International Indonesia mencatat jeda sekitar tiga jam antara cuaca buruk yang dialami kapal (±01.00 WIB) dan permintaan bantuan ke Kantor SAR Banjarmasin (±04.10 WIB), dan mendesak investigasi independen (Antara, 2026).

Kejadian ini menunjukkan perlunya gambaran independen tentang berapa banyak kapal yang melintas di koridor tersebut dan seberapa padat lalu lintasnya. Radar apertur sintetis dapat merekam kapal pada malam hari dan dalam cuaca berawan, dan deteksi kapal Sentinel-1 dengan CFAR sudah pernah diuji di Laut Jawa (Fitriani, Gaol dan Kushardono, 2019). Proyek ini menerapkan pendekatan serupa pada satu AOI di koridor Masalembo selama 12 akuisisi Juli–Desember 2026, termasuk akuisisi 10 dan 22 September yang mengapit tanggal kejadian. Proyek tidak merekonstruksi kecelakaan itu; tujuannya mengukur trafik kapal di koridor tempat kecelakaan terjadi.

## 2. Pertanyaan Terukur

Semua pertanyaan dijawab pada AOI yang sama untuk 12 tanggal citra, dengan pencocokan deteksi ke kebenaran dasar dalam toleransi 10 px (100 m) dan zona tepi 40 px diabaikan.

1. Berapa precision, recall, F1, dan IoU objek pipeline akhir (CFAR + morfologi + konfirmasi VH) pada set pengembangan (6 tanggal) dan set uji (6 tanggal, dilabel setelah pipeline dibekukan)?
2. Berapa selisih F1 antara segmentasi Otsu dan CA-CFAR Gamma pada citra yang sama, dan berapa alarm palsu yang dihilangkan oleh morfologi dan oleh konfirmasi VH?
3. Seberapa stabil F1 bila Pfa CFAR, ukuran jendela guard/training, dan toleransi pencocokan diubah?
4. Apakah klasifikasi objek dengan regresi logistik atau random forest (validasi leave-one-date-out) memberi F1 lebih tinggi daripada aturan konfirmasi VH?
5. Berapa jumlah kapal per akuisisi, kepadatan kapal per 100 km² per akuisisi, dan sebaran panjang kapal (m) di AOI?
6. Seberapa konsisten kebenaran dasar, diukur dengan kesepakatan positif kelas kapal antara pelabel utama dan dua pemeriksa buta?

## 3. AOI

AOI berupa persegi 20 × 20 km di laut terbuka koridor Masalembo, Laut Jawa, berpusat di 114,5576° BT, 5,2161° LS. Lokasi dipilih dengan `scripts/cari_aoi_ramai.py` sebagai kandidat terpadat yang seluruhnya laut. AOI disimpan sebagai `aoi/aoi.geojson` (EPSG:4326); citra diproses dalam UTM 50S (EPSG:32750).

## 4. Rencana Tanggal Citra

Dua belas akuisisi Sentinel-1D IW GRDH (VV + VH), lintasan yang sama setiap 12 hari, pukul ±22.00 UTC: 2026-07-12, 2026-07-24, 2026-08-05, 2026-08-17, 2026-08-29, 2026-09-10, 2026-09-22, 2026-10-04, 2026-10-16, 2026-11-09, 2026-11-21, dan 2026-12-03. Rincian produk ada di `data/scene_table.csv`.

## 5. Rancangan Tujuh Tahap

1. Eksplorasi: memeriksa statistik, histogram, dan konsistensi tiap band serta antartanggal.
2. Prapemrosesan: mengubah intensitas ke dB, membuang tepi 40 px (AOI tanpa daratan), menandai tanggal laut sangat tenang, dan membandingkan filter speckle (Lee 7×7 terbaik, tetapi CFAR memakai citra asli agar asumsi Gamma berlaku).
3. Segmentasi: membandingkan metode Otsu dan CFAR buatan mahasiswa pada AOI yang sama.
4. Morfologi: membersihkan komponen biner dan melakukan connected component labeling.
5. Ekstraksi fitur: menghitung bentuk, intensitas, dan tekstur tiap objek dalam satuan fisik.
6. Evaluasi: mencocokkan deteksi dengan kebenaran dasar dan menghitung metrik deteksi. Kebenaran dasar dilabel manual dengan alat pelabelan berbasis browser tanpa melihat hasil detektor, dibagi menjadi 6 tanggal pengembangan dan 6 tanggal uji yang dilabel setelah pipeline dibekukan, dan diperiksa silang secara buta oleh dua anggota lain (pedoman: `ground_truth/README.md`).
7. Visualisasi: menyusun peta, grafik distribusi ukuran, dan analisis kegagalan.

Tambahan opsional: eksperimen klasifikasi objek dengan machine learning (regresi logistik dan random forest) sebagai pembanding aturan konfirmasi VH (`notebooks/06_ml_eksperimen.ipynb`).

## 6. Pembagian Peran (Kelompok 9B)

- Muhammad Athif Azzaky (11231052): TODO_PERAN_1
- Muhammad Zaini (11241064): TODO_PERAN_2
- Terrano Jazil Fadiatmoko (11241082): TODO_PERAN_3

## Daftar Pustaka

Antara (2026) 'Amnesty desak investigasi independen kecelakaan KMP Virgo di Masalembo', *Republika Online*, 16 September. Tersedia di: https://news.republika.co.id/berita/tlf0kl1130000/amnesty-desak-investigasi-independen-kecelakaan-kmp-virgo-di-masalembo (Diakses: 7 Desember 2026).

Fatir, M.D. (2026) 'Investigasi menyeluruh kecelakaan KMP Virgo', *ANTARA News Makassar*, 16 September. Tersedia di: https://makassar.antaranews.com/berita/638221/investigasi-menyeluruh-kecelakaan-kmp-virgo (Diakses: 7 Desember 2026).

Fauzi, A. (2026) 'KMP Virgo Transport 8 tenggelam, 107 orang selamat dan 6 meninggal', *Suara.com*, 13 September. Tersedia di: https://www.suara.com/bisnis/2026/09/13/173707/kmp-virgo-transport-8-tenggelam-107-orang-selamat-dan-6-meninggal (Diakses: 7 Desember 2026).

Fitriani, S.P., Gaol, J.L. dan Kushardono, D. (2019) 'Fishing-vessel detection using synthetic aperture radar (SAR) Sentinel-1 (case study: Java Sea)', *International Journal of Remote Sensing and Earth Sciences*, 16(2), hlm. 131–142. doi:10.30536/j.ijreses.2019.v16.a3235.

Marup, M. (2026) 'Riwayat panjang tragedi di Segitiga Bermuda Indonesia', *Metrotvnews.com*, 17 September. Tersedia di: https://www.metrotvnews.com/read/bw6C2rXv-riwayat-panjang-tragedi-di-segitiga-bermuda-indonesia (Diakses: 7 Desember 2026).
