# Project Proposal — Ship Traffic Detection

## 1. Theme and Source Event

This project monitors ship traffic in the Masalembo corridor, Java Sea, with Sentinel-1 radar images. The corridor connects Java, Kalimantan, and Sulawesi and is known to be accident-prone because currents from several seas meet there. Major recorded accidents include KMP Tampomas II (1981), KM Senopati Nusantara (2006), and the fire on KMP Mutiara Sentosa I (2017) (Marup, 2026).

The event that prompted the project is the sinking of KMP Virgo Transport 8 in Masalembo waters in the early hours of 13 September 2026. The ship left Surabaya for Banjarmasin on 12 September with 243 people and 89 vehicles according to the manifest (Fauzi, 2026). As of 15 September, 108 people had survived, 6 had died, and 129 were still missing, while Basarnas widened the search area from about 2,600 to 4,600 nautical miles (Fatir, 2026). Amnesty International Indonesia noted a gap of about three hours between the bad weather experienced by the ship (±01:00 WIB) and the call for help to the Banjarmasin SAR Office (±04:10 WIB), and called for an independent investigation (Antara, 2026).

The event shows the need for an independent picture of how many ships cross the corridor and how dense the traffic is. Synthetic aperture radar can record ships at night and in cloudy weather, and Sentinel-1 ship detection with CFAR has already been tested in the Java Sea (Fitriani, Gaol and Kushardono, 2019). This project applies a similar approach to one AOI in the Masalembo corridor over 12 acquisitions from July to December 2026, including the 10 and 22 September acquisitions that bracket the date of the accident. The project does not reconstruct the accident; its goal is to measure ship traffic in the corridor where it happened.

## 2. Measurable Questions

All questions are answered on the same AOI for 12 image dates, matching detections to the ground truth within a tolerance of 10 px (100 m) and ignoring the 40 px edge zone.

1. What are the precision, recall, F1, and object IoU of the final pipeline (CFAR + morphology + VH confirmation) on the development set (6 dates) and the test set (6 dates, labelled after the pipeline was frozen)?
2. How large is the F1 difference between Otsu and Gamma CA-CFAR segmentation on the same images, and how many false alarms are removed by morphology and by VH confirmation?
3. How stable is F1 when the CFAR Pfa, guard/training window sizes, and matching tolerance change?
4. Does object classification with logistic regression or random forest (leave-one-date-out validation) give a higher F1 than the VH confirmation rule?
5. How many ships are there per acquisition, what is the ship density per 100 km² per acquisition, and how are ship lengths (m) distributed in the AOI?
6. How consistent is the ground truth, measured by positive agreement on the ship class between the main labeller and two blind reviewers?

## 3. AOI

The AOI is a 20 × 20 km square in the open sea of the Masalembo corridor, Java Sea, centred at 114.5576° E, 5.2161° S. The location was chosen with `scripts/cari_aoi_ramai.py` as the densest candidate that is entirely sea. The AOI is stored as `aoi/aoi.geojson` (EPSG:4326); images are processed in UTM 50S (EPSG:32750).

## 4. Planned Image Dates

Twelve Sentinel-1D IW GRDH acquisitions (VV + VH), same track with a 12-day repeat cycle, at ±22:00 UTC: 2026-07-12, 2026-07-24, 2026-08-05, 2026-08-17, 2026-08-29, 2026-09-10, 2026-09-22, 2026-10-04, 2026-10-16, 2026-11-09, 2026-11-21, and 2026-12-03. Product details are in `data/scene_table.csv`.

## 5. Seven-Stage Design

1. Exploration: check the statistics, histograms, and consistency of each band and between dates.
2. Preprocessing: convert intensity to dB, remove the 40 px edge (the AOI has no land), flag very calm sea dates, and compare speckle filters (Lee 7×7 is best, but CFAR uses the original image so the Gamma assumption holds).
3. Segmentation: compare the students' own Otsu and CFAR methods on the same AOI.
4. Morphology: clean up binary components and perform connected component labelling.
5. Feature extraction: compute the shape, intensity, and texture of each object in physical units.
6. Evaluation: match detections with the ground truth and compute detection metrics. The ground truth is labelled manually with a browser-based tool without seeing detector results, split into 6 development dates and 6 test dates labelled after the pipeline was frozen, and cross-checked blind by two other members (guidelines: `ground_truth/README.md`).
7. Visualisation: produce maps, size distribution plots, and failure analysis.

Optional extra: an object classification experiment with machine learning (logistic regression and random forest) as a comparison for the VH confirmation rule (`notebooks/06_ml_eksperimen.ipynb`).

## 6. Division of Roles (Group 9B)

- Muhammad Athif Azzaky (11231052): TODO_PERAN_1
- Muhammad Zaini (11241064): TODO_PERAN_2
- Terrano Jazil Fadiatmoko (11241082): TODO_PERAN_3

## References

Antara (2026) 'Amnesty desak investigasi independen kecelakaan KMP Virgo di Masalembo', *Republika Online*, 16 September. Available at: https://news.republika.co.id/berita/tlf0kl1130000/amnesty-desak-investigasi-independen-kecelakaan-kmp-virgo-di-masalembo (Accessed: 7 December 2026).

Fatir, M.D. (2026) 'Investigasi menyeluruh kecelakaan KMP Virgo', *ANTARA News Makassar*, 16 September. Available at: https://makassar.antaranews.com/berita/638221/investigasi-menyeluruh-kecelakaan-kmp-virgo (Accessed: 7 December 2026).

Fauzi, A. (2026) 'KMP Virgo Transport 8 tenggelam, 107 orang selamat dan 6 meninggal', *Suara.com*, 13 September. Available at: https://www.suara.com/bisnis/2026/09/13/173707/kmp-virgo-transport-8-tenggelam-107-orang-selamat-dan-6-meninggal (Accessed: 7 December 2026).

Fitriani, S.P., Gaol, J.L. and Kushardono, D. (2019) 'Fishing-vessel detection using synthetic aperture radar (SAR) Sentinel-1 (case study: Java Sea)', *International Journal of Remote Sensing and Earth Sciences*, 16(2), pp. 131–142. doi:10.30536/j.ijreses.2019.v16.a3235.

Marup, M. (2026) 'Riwayat panjang tragedi di Segitiga Bermuda Indonesia', *Metrotvnews.com*, 17 September. Available at: https://www.metrotvnews.com/read/bw6C2rXv-riwayat-panjang-tragedi-di-segitiga-bermuda-indonesia (Accessed: 7 December 2026).
