# Proposal Proyek — Deteksi Trafik Kapal

## 1. Tema dan Sumber Kejadian

TODO: jelaskan tema proyek dan kaitkan kejadian dengan sumber kejadian bernama. Gunakan sitasi Harvard, misalnya: TODO_NAMA_PENULIS (TODO_TAHUN). Tambahkan referensi bibliografi lengkap setelah sumber terverifikasi.

## 2. Pertanyaan Terukur

TODO: nyatakan pertanyaan yang dapat dijawab dengan metrik, misalnya berapa presisi, recall, F1, dan IoU pada sekurang-kurangnya tiga tanggal citra?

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
6. Evaluasi: mencocokkan deteksi dengan kebenaran dasar dan menghitung metrik deteksi.
7. Visualisasi: menyusun peta, grafik distribusi ukuran, dan analisis kegagalan.

Tambahan opsional: eksperimen klasifikasi objek dengan machine learning (regresi logistik dan random forest) sebagai pembanding aturan konfirmasi VH (`notebooks/06_ml_eksperimen.ipynb`).

## 6. Pembagian Peran (Kelompok 9B)

- Muhammad Athif Azzaky (11231052): TODO_PERAN_1
- Muhammad Zaini (11241064): TODO_PERAN_2
- Terrano Jazil Fadiatmoko (11241082): TODO_PERAN_3

## 7. Rencana Kebenaran Dasar

Kebenaran dasar dibuat dengan alat pelabelan berbasis browser (`scripts/labeling_server.py`) yang memindai seluruh 25 petak per tanggal tanpa menampilkan hasil detektor. Hasilnya 295 titik pada 12 tanggal (34 kapal dan 261 bukan_kapal termasuk titik laut acak; tiga titik yang semula ragu diputuskan setelah ditinjau ulang), dibuat dalam dua gelombang: 6 tanggal pertama sebagai set pengembangan dan 6 tanggal sisanya sebagai set uji yang dilabel setelah pipeline dibekukan. Titik yang diragukan diberi label `ragu` dan dikeluarkan dari metrik utama; perubahan label dicatat di kolom `label_awal` dan `second_labeler`. Pedoman lengkap: `ground_truth/README.md`.

Pembagian pelabel: **pelabel utama** Muhammad Zaini melabeli ke-12 tanggal dan melakukan tinjauan ulang dengan panel referensi kedua; **pemeriksa silang buta** Muhammad Athif Azzaky melabeli ke-12 tanggal secara independen pada berkas terpisah (`ground_truth/ground_truth_athif.csv`) tanpa melihat label utama maupun hasil pipeline; **pemeriksa silang kedua** Terrano Jazil Fadiatmoko melakukan hal yang sama (`ground_truth/ground_truth_terra.csv`). Kesepakatan dihitung dengan `scripts/kesepakatan_pelabel.py`: dari 33 kapal utama dan 26 kapal pemeriksa (di luar zona tepi), 26 sama (kesepakatan positif 0,88), tanpa kapal yang dilabel bukan_kapal oleh pelabel lain. Perbedaan (5 `ragu` dan 2 tidak ditandai oleh pemeriksa) tercatat di `results/tables/03_beda_pelabel.csv`. Ke-25 kapal Terra semuanya cocok dengan label utama (kesepakatan positif 0,85); sembilan kapal yang tidak ditandainya sebagian besar kapal kedua dari pasangan kapal berdekatan. Label utama tidak diubah.
