"""Build the Ship-Traffic presentation deck from the dark-gold-presentation template (lecture module style).

    python docs/presentasi/build_deck.py

Output: docs/presentasi/Ship-Traffic-Presentasi.html (images in docs/presentasi/img/).
Figures come from results/tables/ (as of 6 December 2026). PPTX version: build_pptx.js, same content.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
TEMPLATE = Path.home() / ".claude/skills/dark-gold-presentation/assets/deck-template.html"
OUT = HERE / "Ship-Traffic-Presentasi.html"
DATA_OUT = HERE / "deck_isi.json"   # structured slide content for build_pptx.js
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


# ---- deck content; build_pptx.js uses the same text through deck_isi.json ----
S = [
    cover("Masalembo Ship Traffic Detection",
          ["Data and AOI", "Detection method", "Results and conclusions"],
          "Group 9B · Digital Image Processing Final Project, ITK 2026",
          "Introduce the group: Muhammad Athif Azzaky, Muhammad Zaini, Terrano Jazil Fadiatmoko. "
          "These three topics are also the agenda."),

    content("Background", "Why Masalembo?",
            "An accident-prone Java–Kalimantan–Sulawesi corridor.",
            ["13 September 2026: KMP Virgo Transport 8 sank",
             "243 people aboard, Surabaya–Banjarmasin route",
             "Not every ship transmits AIS",
             "Radar records ships at night and through clouds"],
            "Sources: Fauzi (2026), Suara.com; Fatir (2026), ANTARA. The 10 and 22 September acquisitions bracket the "
            "accident date. Emphasise: the project measures traffic in this corridor, it does not reconstruct the accident."),

    cover("Data and AOI"),
    content("Data and AOI", "What data?",
            "Sentinel-1 IW GRDH radar images of the Masalembo shipping corridor.",
            ["12 VV and VH acquisitions, July to December 2026",
             "12-day repeat, same orbit",
             "AOI 20 × 20 km, 10 m pixels, UTM zone 50S",
             "AOI centre 114.5576 E, 5.2161 S"]),
    figure("The densest AOI without land", "aoi.jpg", "AOI candidate screening",
           "100 × 100 km overview (40 m pixels, 9 dates), each candidate box 20 × 20 km: proposal 2 has 34 ship "
           "candidates and 0% land; the initial AOI at Masalembo Island only 18.",
           "Proposal 1 is slightly denser (37) but has 5.8% land, so it would need a coastal mask. Proposal 2 was chosen because "
           "it is entirely sea."),
    figure("Sea background shifts by up to 10 dB", "quicklook.jpg", "Twelve VV dates",
           "Each panel is one 20 × 20 km AOI. VV sea median −15.9 to −26.3 dB; a fixed −10 dB threshold gives 0–196 "
           "candidates per date, so the threshold must adapt.",
           "This is why we use CFAR. Three November–December dates are very calm and reported separately."),
    content("Preprocessing", "What is prepared?", None,
            ["dB scale for display, CFAR stays on linear values",
             "40 px edge removed: background ring is incomplete there",
             "Three calm sea dates flagged (VV median &lt; −20 dB)",
             "Lee 7×7 is best for display, contrast drops only 1.0 dB",
             "CFAR stays on the original image to keep Gamma statistics"],
            "A 7×7 median cuts contrast by 10.4 dB and erases small ships. CFAR on the Lee image with its measured ENL gives 1,044 "
            "objects instead of 30, because filtered pixels no longer follow a Gamma distribution."),

    cover("Detection Method"),
    figure("Otsu passes 60% of pixels", "otsu_cfar.jpg", "Otsu and CFAR on 2026-08-29",
           "Each panel is the full 20 × 20 km AOI, 2026-08-29: Otsu splits the two sides of the sea distribution; CFAR flags only "
           "274 pixels, clustered on ships.",
           "Ships are only about 0.001% of pixels, so the sea dominates the histogram. The Otsu threshold falls 0.5–2.9 dB below "
           "the sea median."),
    table("CFAR parameters", ["Parameter", "Value", "Reason"], [
        ["Guard", "21 px", "Larger than the p90 ship diameter ≈ 10 px"],
        ["Training", "85 px", "About 6,800 background pixels, still local"],
        ["Pfa", "1e-6", "About 4 false alarm pixels per image"],
        ["ENL", "3.7", "Sea ENL measured on the original image"],
        ["0 pixels", "NaN", "Calm sea: false objects 372 → 55"],
        ["Morphology", "closing, ≥ 5 px", "Join fragments, drop speckle"]],
        "Threshold factor 5.59, or 7.5 dB above background. Object counts on normal dates are stable from Pfa 1e-8 to "
        "1e-5 (30–35 objects). Closing uses a disk of radius 1."),
    figure("Label points fall on CFAR objects", "labeling.jpg", "Labelling view and CFAR result on the same chips",
           "Each chip is 81 × 81 px (810 m), made after labelling as a check: label points (+) fall on "
           "CFAR objects and their length is readable.",
           "This figure is a check made after labelling. During labelling, every date was scanned in 4 × 4 km tiles "
           "(25 tiles) without seeing CFAR output, so the labels are not biased towards the detector."),
    content("Ground Truth", "Can we trust the labels?", None,
            ["Labelled in 4 × 4 km tiles without seeing the detector",
             "295 points: 34 ships and 261 non-ships",
             "Development set: the first 6 labelled dates",
             "Test set: 6 dates, labelled after the pipeline was frozen",
             "Agreement with two blind reviewers: 0.88 and 0.85"],
            "Athif marked 26 ships, all matching the main labels (0.88). Terra marked 25 ships, all matching "
            "(0.85); most of the ships Terra missed are the second ship of a close pair. No ship "
            "was labelled as a non-ship by another labeller."),
    statement("VH Confirmation", "CFAR + morphology still<br>leaves 59 false alarms",
              "After morphology, recall is 0.97 but precision only 0.35. Next slide: how to remove them."),
    figure("VH removes 57 of 59 false alarms", "vh.jpg", "VV contrast against VH",
           "VH contrast (AUC 0.975) separates ships from false alarms; the 7.48 dB threshold comes from CFAR theory, "
           "not from the labels.",
           "Physical basis: ship steel depolarises, the sea does not. The cost: 3 ships with weak VH are rejected too."),

    cover("Results"),
    table("F1 rises from 0.52 to 0.91", ["Stage", "Detections", "TP", "FP", "FN", "P", "R", "F1"], [
        ["Otsu", "105,275", "9", "105,266", "24", "0.00", "0.27", "0.00"],
        ["Raw CFAR", "1,592", "33", "1,558", "0", "0.02", "1.00", "0.04"],
        ["+ morphology", "92", "32", "59", "1", "0.35", "0.97", "0.52"],
        ["+ VH confirmation", "32", "29", "2", "4", "0.94", "0.88", "0.91"]],
        "Per-object evaluation on 12 dates: label points and centroids are paired one-to-one within 100 m. F1 is stable "
        "for tolerances of 100 m and above. P = precision, R = recall."),
    content("Test Set", "Does it only fit the development data?",
            "No: F1 0.89 on the development set, 0.95 on the test set.",
            ["Remaining errors: 2 false alarms, 4 missed ships",
             "3 ships with weak VH rejected by VH confirmation",
             "1 small ship masked by a bright ship nearby"],
            "The test set is small (9 ships), so uncertainty is large, but there is no sign that the pipeline only fits the "
            "development dates."),
    figure("Small ship masked by a bright ship", "failure.jpg", "Target masking diagnosis",
           "120 × 120 px chip (1.2 km), 2026-12-03: the CFAR ring background rises from −25.6 to −10.9 dB, only 3 pixels "
           "pass (limit 5 px); with the bright object censored, 32 pixels pass.",
           "Target masking. Censoring is noted as a proposed improvement and is not part of the final pipeline."),
    figure("ML does not beat a single VH threshold", "ml.jpg", "Comparison of the VH rule and ML models",
           "Leave-one-date-out on the development set and once on the test set. Logistic regression is identical to the VH rule; "
           "random forest F1 0.82. Accuracy 0.93 and 0.95; random forest 0.88 and 0.95.",
           "The VH rule stays: equally accurate, simpler, and physically explainable."),
    figure("32 ships in 12 acquisitions", "peta.jpg", "Final ship traffic map",
           "AOI 20 × 20 km, analysis area 19.2 × 19.2 km: mean 2.7 ships per acquisition (0–8), median return "
           "length 121 m, 0.72 detections per 100 km² per acquisition.",
           "Hot spots in the north-east and east of the AOI. There are too few ships to infer a fixed lane."),
    content("Conclusions", "So what did we find?", None,
            ["F1 0.91 on 12 dates, 0.95 on the test set",
             "VH confirmation is the most decisive step",
             "ML is no better than the physics-based rule",
             "Limitations: 33 labelled ships, no AIS data",
             "Improvement: censor bright objects in the background ring"]),
    end("Any questions?"),
    end("Thank you"),
]

t = TEMPLATE.read_text()
t = re.sub(r"<!-- Dark & Gold Presentation Template.*?-->\n", "", t)   # repo has no licence: header removed
t = t.replace("<title>Penanganan Kesalahan</title>", "<title>Masalembo Ship Traffic Detection · Group 9B</title>")
t = t.replace('<html lang="id">', '<html lang="en">')
t = t.replace("← → navigasi · F layar penuh · O ringkasan", "← → navigate · F full screen · O overview")
a = t.index('<main class="stage" id="stage">') + len('<main class="stage" id="stage">')
b = t.index("</main>")
t = t[:a] + "\n\n" + "".join(S) + t[b:]
# the white mat follows the image size (not the slide width), so tall images are not surrounded by white bands
t = t.replace(".figure.mat{background:#fafafa;padding:10px}",
              ".figure.mat{background:none;padding:0}\n.figure.mat img{background:#fafafa;padding:10px}")
# fonts ship with the repo (docs/presentasi/fonts, OFL-licensed .ttf): add them as a fallback after the .woff2
for f in ("BebasNeue-Regular", "Poppins-Regular", "Poppins-ExtraLightItalic"):
    t = t.replace(f'url("fonts/{f}.woff2") format("woff2")',
                  f'url("fonts/{f}.woff2") format("woff2"),url("fonts/{f}.ttf") format("truetype")')
OUT.write_text(t)
DATA_OUT.write_text(json.dumps(DATA, ensure_ascii=False, indent=1))
print("wrote", OUT, len(S), "slides")
