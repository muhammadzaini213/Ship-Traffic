# Kebenaran dasar

Lakukan pelabelan manual untuk sekitar 100–200 objek kapal pada citra yang dipilih. Simpan hasil sebagai `ground_truth/ground_truth.csv` dengan kolom:

- `id`
- `date`
- `row`
- `col`
- `label`
- `labeler`
- `second_labeler`
- `label_awal` (diisi otomatis oleh alat labeling bila pemeriksa mengubah label pelabel pertama)

Kolom `second_labeler` disediakan untuk mode pemeriksa (`--review`) dan pada berkas akhir kosong, karena pemeriksaan silang dilakukan secara buta pada berkas terpisah (`ground_truth_athif.csv`, lihat tinjauan di bawah). Kolom `label_awal` menyimpan label sebelum tinjauan ulang.

## Metode

### Citra yang dilabeli

Gelombang pertama (**set pengembangan**, enam tanggal): lima tanggal laut normal yang memiliki kapal (2026-07-12, 2026-07-24, 2026-08-29, 2026-09-10, 2026-10-04) dan satu tanggal laut tenang (2026-12-03) sebagai pembanding. Gelombang kedua (**set uji**, enam tanggal sisanya: 2026-08-05, 2026-08-17, 2026-09-22, 2026-10-16, 2026-11-09, 2026-11-21) dilabel setelah pipeline dibekukan dan dipakai sebagai set uji terpisah. Pelabel set uji sudah pernah melihat peta akhir, sehingga pelabelannya tidak sepenuhnya buta terhadap model. Citra yang dibuka adalah `data/raw/S1_YYYYMMDD_VV.tif` (sigma0 linear, EPSG:32750, piksel 10 m).

### Alat dan cara pemindaian

1. **Alat utama:** jalankan `python scripts/labeling_server.py --labeler "Nama"` lalu buka `http://127.0.0.1:8765`.
   Alat ini menampilkan citra per petak 400 × 400 px (grid 5 × 5) dengan tepi konteks 24 px, rentang tampilan
   median−6 s.d. median+14 dB per tanggal, dan menyimpan setiap klik langsung ke `ground_truth/ground_truth.csv`.
   Petak yang sudah dipindai dicatat di `ground_truth/labeling_progress.json`. Tombol: `1` kapal, `2` bukan_kapal,
   `3` ragu, `N`/`→` petak berikutnya (menandai petak selesai), `Z` undo, `R` 10 titik laut acak, Shift+klik hapus.
   Titik kapal/ragu otomatis digeser ke piksel paling terang dalam radius 3 px agar pusat objek konsisten.
   Hasil CFAR sengaja tidak ditampilkan.
   **Panel referensi kedua** (pilihan *Panel kedua*, ditambahkan setelah set uji selesai dilabel) menampilkan petak yang sama
   dari data mentah dengan cara lain: VV berwarna (magma), VH, atau komposit R = VV, G = VH, B = VV − VH, dengan rentang
   median−2 s.d. median+20 dB agar laut lebih gelap. Klik bisa di panel mana pun dan posisi kursor ditandai di kedua panel.
   Titik tetap digeser ke piksel terang VV. Label yang dibuat atau diubah dengan bantuan VH ikut memakai informasi yang
   juga dipakai aturan konfirmasi VH, sehingga evaluasi langkah itu bisa sedikit optimistis; hal ini dicatat di laporan.
   **Tinjauan ulang (setelah evaluasi pertama):** pelabel meninjau ulang titik dengan panel kedua. Enam titik berubah
   label (label lama tercatat di `label_awal`), dua kapal kecil ditambahkan di 2026-10-16, dan klik ganda dihapus.
   Perubahan ke dua arah: sebagian membuat pipeline tampak lebih baik (objek kecil di dekat kapal besar), sebagian
   lebih buruk (tiga kapal ber-VH lemah yang ditolak konfirmasi VH). Karena pelabel sudah melihat hasil evaluasi,
   tinjauan ini tidak buta dan disebut sebagai keterbatasan.
   **Pemeriksaan silang oleh pelabel kedua (buta):** Athif melabeli ke-12 tanggal secara independen dengan berkas
   terpisah (`ground_truth_athif.csv`, 272 titik di luar zona tepi), tanpa melihat label utama maupun hasil pipeline.
   Perbandingan dengan `python scripts/kesepakatan_pelabel.py ground_truth/ground_truth_athif.csv`
   (`results/tables/03_kesepakatan_pelabel.csv`, `03_beda_pelabel.csv`): dari 33 kapal utama dan 26 kapal Athif,
   26 sama (kesepakatan positif 0,88). Tidak ada kapal yang dilabel bukan_kapal oleh pelabel lain; perbedaan
   hanya 5 kapal yang ditandai `ragu` oleh Athif (#6, #19, #232, #295, #296) dan 2 kapal yang tidak ditandainya
   (#20, #25, laut tenang 2026-12-03). Hampir semuanya objek yang juga berubah pada tinjauan ulang, yaitu objek kecil
   yang memang ambigu. Cohen's kappa tidak dihitung karena titik bukan_kapal tiap pelabel adalah sampel laut acak
   yang tidak berimpit. Label utama tidak diubah berdasarkan perbandingan ini.
   **Pemeriksa silang kedua (buta):** Terra melabeli ulang ke-12 tanggal (`ground_truth_terra.csv`, 145 titik).
   Berkas pertamanya dibuat pada citra AOI lain (pusat bawaan lama `make_aoi.py`), gagal cek AOI skrip, dan diganti.
   Pada berkas baru, ke-25 kapal Terra semuanya cocok dengan label utama (kesepakatan positif 0,85). Sembilan kapal
   utama tidak ditandainya: enam adalah kapal kedua dari pasangan kapal yang berdekatan 34–47 px (#9, #12, #17,
   #232, #295, #296; Terra hanya menandai satu kapal per pasangan), dua di laut tenang 2026-12-03 (#20, #25, juga
   tidak ditandai Athif), dan #19 (ditandai `ragu` oleh Athif). Skrip mencocokkan titik sebelum membuang zona tepi,
   sehingga kapal di garis batas (#14 pada kolom 39, klik Terra pada kolom 40) tetap berpasangan.
2. Alternatif tanpa server: jalankan `python scripts/buat_petak_labeling.py` untuk membuat grid 4 × 4 petak berukuran 500 × 500 piksel per tanggal di `results/labeling/<tanggal>/`. Setiap petak diberi sumbu koordinat piksel absolut dan stretch tetap −28 sampai −2 dB.
3. Alternatif lain: buka GeoTIFF mentah di QGIS dan atur stretch dB dengan rentang yang sama.
4. Pindai **seluruh petak**, bukan hanya kandidat detektor, agar recall tidak bias. Kandidat CFAR hanya boleh dipakai sebagai pembanding setelah pemindaian selesai.
5. Catat pusat objek pada koordinat `row` (baris) dan `col` (kolom) piksel. Satu objek dicatat satu baris.

### Aturan keputusan

- `kapal`: titik terang yang jelas, umumnya memanjang atau berbentuk badan kapal, dengan kontras tinggi terhadap laut sekitarnya. Jika tampak rangkaian terang dengan sidelobe, catat pusat badan kapal, bukan sidelobe.
- `bukan_kapal`: titik laut acak yang tidak menunjukkan ciri kapal. Ambil sekitar 50–100 titik tersebar pada petak yang berbeda, termasuk laut terbuka, dekat daratan, dan dekat objek terang, supaya false alarm dapat dihitung.
- `ragu`: dipakai jika objek terlalu kecil, terlalu dekat dengan objek lain, atau bentuknya tidak dapat dipastikan. Baris `ragu` diputuskan bersama setelah pemeriksaan silang; keputusan akhir ditulis pada kolom `label`.

### Pemeriksaan silang dan resolusi perbedaan

Pelabel kedua memeriksa setiap baris tanpa melihat label pertama, lalu mengisi `second_labeler`.
Dengan alat labeling, pemeriksaan buta dilakukan dengan menjalankan alat memakai berkas terpisah
(`--csv ground_truth/ground_truth_pelabel2.csv --progress ground_truth/labeling_progress_pelabel2.json`), lalu kedua
berkas dibandingkan. Mode `--review` (pemeriksa melihat dan mengubah label pertama; perubahan tercatat di `label_awal`)
lebih cepat tetapi **tidak buta**; bila mode ini dipakai, sebutkan sebagai keterbatasan. Perbedaan diselesaikan dengan diskusi dan, bila perlu, melihat ulang petak pada perbesaran berbeda serta membandingkan polarisasi VH. Jika tetap tidak sepakat, objek diberi label `ragu` dan dikeluarkan dari perhitungan metrik utama; keputusan dan alasannya dicatat di log tim.

### Format keluaran

`ground_truth/ground_truth.csv` diisi dengan header yang sudah tersedia. Contoh baris:

```csv
id,date,row,col,label,labeler,second_labeler,label_awal
1,2026-08-29,692,1199,kapal,A,B,
2,2026-08-29,300,450,bukan_kapal,A,B,
```

`id` unik dan berurutan. `date` memakai format `YYYY-MM-DD`. `labeler` dan `second_labeler` berisi nama pelabel. Baris `ragu` yang belum diputuskan tidak dihapus, tetapi tidak dipakai pada evaluasi utama.

## Keterbatasan

- Resolusi piksel 10 m membuat kapal kecil (di bawah sekitar 20–30 m) hanya tampak sebagai beberapa piksel atau bahkan satu piksel, sehingga mudah tertukar dengan noise laut.
- Sidelobe, bayangan, dan *ghost* dari target kuat dapat muncul sebagai titik terang terpisah; pusat objek harus ditentukan secara konsisten agar pencocokan tidak bias.
- Laut tenang menurunkan clutter sehingga ambang detektor menjadi lebih rendah; objek yang sama dapat terlihat berbeda antartanggal.
- Kapal yang bergerak meninggalkan wake dan dapat terpecah menjadi beberapa komponen; aturannya: setiap objek terpisah yang tampak sebagai kapal dicatat satu baris, termasuk objek kecil di dekat kapal besar (kemungkinan pasangan kapal tunda dan tongkang).
- Posisi pusat objek bergantung pada interpretasi visual, sehingga toleransi pencocokan (misalnya 3–5 piksel) harus ditetapkan sebelum evaluasi.
- Pelabelan manual tidak bebas dari kelelahan dan bias; karena itu dilakukan pemeriksaan silang buta oleh dua pelabel lain (kesepakatan positif 0,88 dan 0,85) dan objek yang meragukan diberi label `ragu`.
- Kondisi atmosfer, sudut datang, dan arah kapal memengaruhi tampilan target; label hanya berlaku untuk tanggal dan scene yang dilabeli.
