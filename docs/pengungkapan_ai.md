# Pengungkapan Penggunaan AI

| Alat | Penggunaan | Bagian yang dibantu | Pemeriksaan manusia |
|---|---|---|---|
| GitHub Copilot cloud agent | Digunakan untuk menghasilkan scaffold awal repository | Struktur folder, template dokumentasi, modul awal, dan notebook awal | Verified |
| Freebuff| Tidak berkaitan dengan tugas, hanya membuat github.io dan readme | Verified |
| Claude Code (Anthropic) | Asisten pemrograman dan penulisan di terminal | Antara lain notebook 04–06 dan fungsi fitur di `src/features.py`, panel referensi alat pelabelan, builder notebook lengkap, pemeriksaan konsistensi label, README, buku panduan PDF, buku proses dan alasan PDF (`docs/proses/`), deck presentasi (`docs/presentasi/`), skrip kesepakatan antar-pelabel (`scripts/kesepakatan_pelabel.py`), draf proposal bagian 1–2 beserta penelusuran sumber (`docs/proposal.md`), draf laporan tertulis (`docs/laporan.md`), sel tambahan notebook Colab (Pendahuluan, Analisis Komparatif, Kesimpulan, confusion matrix), serta draf kalimat **Temuan** dan **Hasil** di notebook 01–06 yang disusun dari angka keluaran notebook (TODO_LENGKAPI_DAFTAR_BAGIAN) | TODO_DITELAAH_DAN_DIVERIFIKASI_ANGGOTA |

Algoritma inti Otsu (`src/otsu.py`) dan CFAR (`src/cfar.py`) ditulis sendiri oleh mahasiswa. Pelabelan kebenaran dasar dilakukan manual oleh anggota kelompok; AI hanya membantu memeriksa konsistensi label (misalnya titik duplikat), dan setiap perubahan label diputuskan oleh pelabel. Draf kalimat Temuan dari AI wajib dibaca ulang, dicocokkan dengan figure/tabel, dan disunting oleh anggota sebelum dikumpulkan.
