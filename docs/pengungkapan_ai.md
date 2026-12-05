# Pengungkapan Penggunaan AI

| Alat | Penggunaan | Bagian yang dibantu | Pemeriksaan manusia |
|---|---|---|---|
| GitHub Copilot cloud agent | Digunakan untuk menghasilkan scaffold awal repository | Struktur folder, template dokumentasi, modul awal, dan notebook awal | TODO_DITELAAH_DAN_DIVERIFIKASI_ANGGOTA |
| Claude Code (Anthropic) | Asisten pemrograman dan penulisan di terminal | Antara lain notebook 04–06 dan fungsi fitur di `src/features.py`, panel referensi alat pelabelan, builder notebook lengkap, pemeriksaan konsistensi label, README, dan buku panduan PDF (TODO_LENGKAPI_DAFTAR_BAGIAN) | TODO_DITELAAH_DAN_DIVERIFIKASI_ANGGOTA |

Algoritma inti Otsu (`src/otsu.py`) dan CFAR (`src/cfar.py`) ditulis sendiri oleh mahasiswa. Pelabelan kebenaran dasar dilakukan manual oleh anggota kelompok; AI hanya membantu memeriksa konsistensi label (misalnya titik duplikat), dan setiap perubahan label diputuskan oleh pelabel.
