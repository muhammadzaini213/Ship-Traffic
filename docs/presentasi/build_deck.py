"""Bangun deck presentasi Ship-Traffic dari template dark-gold-presentation (gaya modul kuliah).

    python docs/presentasi/build_deck.py

Keluaran: docs/presentasi/Ship-Traffic-Presentasi.html (gambar di docs/presentasi/img/).
Angka diambil dari results/tables/ (keadaan 6 Desember 2026). Versi PPTX: build_pptx.js, isi sama.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
TEMPLATE = Path.home() / ".claude/skills/dark-gold-presentation/assets/deck-template.html"
OUT = HERE / "Ship-Traffic-Presentasi.html"
DATA_OUT = HERE / "deck_isi.json"   # isi slide terstruktur untuk build_pptx.js
DATA = []
DIAG = ('    <svg class="diag" viewBox="0 0 1280 720" aria-hidden="true"><line x1="0" y1="154" x2="1280" y2="10"/>'
        '<line x1="0" y1="714" x2="1280" y2="572"/></svg>\n')


def esc_attr(t):
    return re.sub(r"<[^>]+>", " ", t).replace('"', "&quot;").replace("  ", " ")


def section(cls, title, inner, notes=""):
    n = f'    <aside class="notes">{notes}</aside>\n' if notes else ""
    return f'  <section class="slide {cls}" data-title="{esc_attr(title)}">\n{inner}{n}  </section>\n\n'


def cover(title, topics=None, by=None, notes=""):
    DATA.append(dict(kind="cover", title=title, topics=topics or [], by=by, notes=notes))
    t = "".join(f"<li>{x}</li>" for x in topics or [])
    inner = f"<h1>{title}</h1>" + (f'<ul class="topics">{t}</ul>' if topics else "") + (f'<p class="by">{by}</p>' if by else "")
    return section("cover", title, DIAG + f'    <div class="cover-in">{inner}</div>\n', notes)


def frame(head, body, title=None, notes=""):
    return section("frame", title or head, f'    <div class="head">{head}</div>\n    <div class="body">\n{body}    </div>\n', notes)


def content(head, sub, lead, items, notes=""):
    DATA.append(dict(kind="content", head=head, sub=sub, lead=lead, items=items, notes=notes))
    b = f'      <div class="sub">{sub}</div>\n' if sub else ""
    b += f'      <p class="lead">{lead}</p>\n' if lead else ""
    b += '      <ul class="bullets">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>\n"
    return frame(head, b, sub or head, notes)


def figure(head, img, alt, cap, notes=""):
    DATA.append(dict(kind="figure", head=head, img=img, alt=alt, cap=cap, notes=notes))
    b = f'      <div class="figure mat"><img src="img/{img}" alt="{alt}"></div>\n      <p class="figcap">{cap}</p>\n'
    return frame(head, b, head, notes)


def table(head, header, rows, notes=""):
    DATA.append(dict(kind="table", head=head, header=header, rows=rows, notes=notes))
    th = "".join(f"<th>{h}</th>" for h in header)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return frame(head, f"      <table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>\n", head, notes)


def statement(head, line, notes=""):
    DATA.append(dict(kind="statement", head=head, line=line, notes=notes))
    return frame(head, f'      <div class="statement">{line}</div>\n', line, notes)


def end(text):
    DATA.append(dict(kind="end", text=text))
    return section("frame", text, f'    <div class="end">{text}</div>\n')


# ---- isi deck; build_pptx.js memakai teks yang sama, ubah keduanya bila isi berubah ----
S = [
    cover("Deteksi Trafik Kapal Masalembo",
          ["Data dan AOI", "Metode deteksi", "Hasil dan kesimpulan"],
          "Kelompok 9B · Tugas Besar Pengolahan Citra Digital ITK 2026",
          "Perkenalkan kelompok: Muhammad Athif Azzaky, Muhammad Zaini, Terrano Jazil Fadiatmoko. "
          "Tiga topik ini sekaligus agenda."),

    content("Latar Belakang", "Kenapa Masalembo?",
            "Koridor Jawa–Kalimantan–Sulawesi yang rawan kecelakaan kapal.",
            ["13 September 2026: KMP Virgo Transport 8 tenggelam",
             "243 orang di kapal, rute Surabaya–Banjarmasin",
             "Tidak semua kapal memancarkan AIS",
             "Radar merekam kapal malam hari dan menembus awan"],
            "Sumber: Fauzi (2026), Suara.com; Fatir (2026), ANTARA. Akuisisi 10 dan 22 September mengapit tanggal "
            "kejadian. Tekankan: proyek mengukur trafik di koridor ini, bukan merekonstruksi kecelakaannya."),

    cover("Data dan AOI"),
    content("Data dan AOI", "Datanya apa?",
            "Citra radar Sentinel-1 IW GRDH di koridor pelayaran Masalembo.",
            ["12 akuisisi VV dan VH, Juli sampai Desember 2026",
             "Satu citra tiap 12 hari, orbit yang sama",
             "AOI 20 × 20 km, piksel 10 m, UTM zona 50S",
             "Pusat AOI 114,5576 BT, 5,2161 LS"]),
    figure("AOI terpadat tanpa daratan", "aoi.jpg", "Penyaringan kandidat AOI",
           "Overview 100 × 100 km (piksel 40 m, 9 tanggal), tiap kotak kandidat 20 × 20 km: usulan 2 punya 34 kandidat "
           "kapal dan 0% daratan; AOI awal di Pulau Masalembo hanya 18.",
           "Usulan 1 sedikit lebih padat (37) tetapi 5,8% daratan, jadi perlu masker pantai. Usulan 2 dipilih karena "
           "seluruhnya laut."),
    figure("Latar laut berubah hingga 10 dB", "quicklook.jpg", "Dua belas tanggal VV",
           "Tiap panel satu AOI 20 × 20 km. Median laut VV −15,9 sampai −26,3 dB; ambang tetap −10 dB memberi 0–196 "
           "kandidat per tanggal, jadi ambang harus adaptif.",
           "Ini alasan memakai CFAR. Tiga tanggal November–Desember sangat tenang dan dilaporkan terpisah."),
    content("Prapemrosesan", "Apa yang disiapkan?", None,
            ["Skala dB untuk tampilan, CFAR tetap pada nilai linear",
             "Tepi 40 px dibuang karena cincin latar tidak lengkap",
             "Tiga tanggal laut tenang ditandai (median VV &lt; −20 dB)",
             "Lee 7×7 terbaik untuk tampilan, kontras hanya turun 1,0 dB",
             "CFAR tetap pada citra asli agar statistik Gamma utuh"],
            "Median 7×7 memangkas kontras 10,4 dB dan menghapus kapal kecil. CFAR pada citra Lee menghasilkan 1.044 "
            "objek, bukan 30, karena piksel hasil filter tidak lagi mengikuti Gamma."),

    cover("Metode Deteksi"),
    figure("Otsu meloloskan 60% piksel", "otsu_cfar.jpg", "Otsu dan CFAR pada 2026-08-29",
           "Tiap panel AOI penuh 20 × 20 km, 2026-08-29: Otsu memisahkan dua sisi distribusi laut; CFAR hanya menandai "
           "274 piksel yang mengumpul pada kapal.",
           "Kapal hanya sekitar 0,001% piksel, jadi histogram didominasi laut. Ambang Otsu jatuh 0,5–2,9 dB di bawah "
           "median laut."),
    table("Parameter CFAR", ["Parameter", "Nilai", "Alasan"], [
        ["Guard", "21 px", "Lebih besar dari diameter kapal p90 ≈ 10 px"],
        ["Training", "85 px", "Sekitar 6.800 piksel latar, tetap lokal"],
        ["Pfa", "1e-6", "Sekitar 4 alarm palsu per citra"],
        ["ENL", "3,7", "ENL laut terukur pada citra asli"],
        ["Piksel 0", "NaN", "Laut tenang: objek palsu 372 → 55"],
        ["Morfologi", "closing, ≥ 5 px", "Satukan fragmen, buang speckle"]],
        "Faktor ambang 5,59 atau 7,5 dB di atas latar. Jumlah objek di tanggal normal stabil dari Pfa 1e-8 sampai "
        "1e-5 (30–35 objek). Closing memakai disk radius 1."),
    figure("Titik label jatuh pada objek CFAR", "labeling.jpg", "Tampilan pelabelan dan hasil CFAR pada potongan yang sama",
           "Tiap potongan 81 × 81 px (810 m), dibuat setelah pelabelan untuk pengecekan: titik label (+) jatuh pada "
           "objek CFAR dan panjangnya terbaca.",
           "Gambar ini pengecekan setelah pelabelan selesai. Saat melabel, tiap tanggal dipindai per petak 4 × 4 km "
           "(25 petak) tanpa melihat keluaran CFAR, jadi label tidak bias ke detektor."),
    content("Kebenaran Dasar", "Labelnya bisa dipercaya?", None,
            ["Dilabel per petak 4 × 4 km tanpa melihat detektor",
             "295 titik: 34 kapal dan 261 bukan kapal",
             "Set pengembangan: 6 tanggal pertama",
             "Set uji: 6 tanggal, dilabel setelah pipeline dibekukan",
             "Kesepakatan dengan dua pemeriksa buta 0,88 dan 0,85"],
            "Athif menandai 26 kapal, semuanya sama dengan label utama (0,88). Terra menandai 25 kapal, semuanya cocok "
            "(0,85); kapal yang dilewatkannya sebagian besar kapal kedua dari pasangan berdekatan. Tidak ada kapal "
            "yang dilabel bukan kapal oleh pelabel lain."),
    statement("Konfirmasi VH", "CFAR + morfologi masih<br>menyisakan 59 alarm palsu",
              "Setelah morfologi, recall 0,97 tetapi precision hanya 0,35. Slide berikut: cara membuangnya."),
    figure("VH membuang 57 dari 59 alarm palsu", "vh.jpg", "Kontras VV terhadap VH",
           "Kontras VH (AUC 0,975) memisahkan kapal dari alarm palsu; ambang 7,48 dB diambil dari teori CFAR, "
           "bukan dari label.",
           "Dasar fisis: baja kapal mendepolarisasi, laut tidak. Biayanya 3 kapal ber-VH lemah ikut tertolak."),

    cover("Hasil"),
    table("F1 naik dari 0,52 ke 0,91", ["Tahap", "Deteksi", "TP", "FP", "FN", "P", "R", "F1"], [
        ["Otsu", "105.275", "9", "105.266", "24", "0,00", "0,27", "0,00"],
        ["CFAR mentah", "1.592", "33", "1.558", "0", "0,02", "1,00", "0,04"],
        ["+ morfologi", "92", "32", "59", "1", "0,35", "0,97", "0,52"],
        ["+ konfirmasi VH", "32", "29", "2", "4", "0,94", "0,88", "0,91"]],
        "Evaluasi per objek pada 12 tanggal: titik label dan centroid dipasangkan satu-satu dalam 100 m. F1 stabil "
        "untuk toleransi 100 m ke atas. P = precision, R = recall."),
    content("Set Uji", "Hanya cocok di data pengembangan?",
            "Tidak: F1 0,89 di set pengembangan, 0,95 di set uji.",
            ["Sisa kesalahan: 2 alarm palsu, 4 kapal terlewat",
             "3 kapal terlewat ber-VH lemah di laut tenang",
             "1 kapal kecil tertutup kapal terang di dekatnya"],
            "Set uji kecil (9 kapal), jadi ketidakpastiannya besar, tetapi tidak ada tanda pipeline hanya cocok untuk "
            "tanggal pengembangan."),
    figure("Kapal kecil tertutup kapal terang", "failure.jpg", "Diagnosis target masking",
           "Potongan 120 × 120 px (1,2 km), 2026-12-03: latar cincin CFAR naik dari −25,6 ke −10,9 dB, hanya 3 piksel "
           "lolos (batas 5 px); dengan censoring objek terang 32 piksel lolos.",
           "Target masking. Censoring dicatat sebagai usulan perbaikan, tidak dimasukkan ke pipeline final."),
    figure("ML tidak mengalahkan satu ambang VH", "ml.jpg", "Perbandingan aturan VH dan model ML",
           "Leave-one-date-out di set pengembangan dan sekali di set uji. Regresi logistik identik dengan aturan VH; "
           "random forest F1 0,82. Accuracy 0,93 dan 0,95; random forest 0,88 dan 0,95.",
           "Aturan VH dipertahankan: sama akurat, lebih sederhana, dan bisa dijelaskan secara fisis."),
    figure("32 kapal dalam 12 akuisisi", "peta.jpg", "Peta akhir trafik kapal",
           "AOI 20 × 20 km, area analisis 19,2 × 19,2 km: rata-rata 2,7 kapal per akuisisi (0–8), median panjang "
           "pantulan 121 m, 0,72 deteksi per 100 km² per akuisisi.",
           "Titik panas di timur laut dan timur AOI. Jumlah kapal terlalu kecil untuk menyimpulkan jalur tetap."),
    content("Kesimpulan", "Jadi apa hasilnya?", None,
            ["F1 0,91 pada 12 tanggal, 0,95 pada set uji",
             "Konfirmasi VH langkah paling menentukan",
             "ML tidak lebih baik dari aturan berbasis fisika",
             "Keterbatasan: 33 kapal berlabel, tanpa data AIS",
             "Perbaikan: censoring objek terang di cincin latar"]),
    end("Ada pertanyaan?"),
    end("Terima kasih"),
]

t = TEMPLATE.read_text()
t = re.sub(r"<!-- Dark & Gold Presentation Template.*?-->\n", "", t)   # repo tanpa lisensi: header dihapus
t = t.replace("<title>Penanganan Kesalahan</title>", "<title>Deteksi Trafik Kapal Masalembo · Kelompok 9B</title>")
a = t.index('<main class="stage" id="stage">') + len('<main class="stage" id="stage">')
b = t.index("</main>")
t = t[:a] + "\n\n" + "".join(S) + t[b:]
# alas putih mengikuti ukuran gambar (bukan selebar slide), supaya gambar tinggi tidak dikelilingi pita putih
t = t.replace(".figure.mat{background:#fafafa;padding:10px}",
              ".figure.mat{background:none;padding:0}\n.figure.mat img{background:#fafafa;padding:10px}")
# font ikut repo (docs/presentasi/fonts, .ttf berlisensi OFL): tambahkan sebagai cadangan setelah .woff2
for f in ("BebasNeue-Regular", "Poppins-Regular", "Poppins-ExtraLightItalic"):
    t = t.replace(f'url("fonts/{f}.woff2") format("woff2")',
                  f'url("fonts/{f}.woff2") format("woff2"),url("fonts/{f}.ttf") format("truetype")')
OUT.write_text(t)
DATA_OUT.write_text(json.dumps(DATA, ensure_ascii=False, indent=1))
print("wrote", OUT, len(S), "slides")
