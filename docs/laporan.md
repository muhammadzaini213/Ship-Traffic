<!-- Draft written report (brief: 4–6 page PDF, Nunito 11, single spacing; template to follow).
     Figures come from results/tables. The team must review the Results and Conclusions sections before submission. -->

# Ship Detection in Sentinel-1 Images of the Masalembo Corridor Using CA-CFAR and VH Polarisation Confirmation

**Group 9B:** Muhammad Athif Azzaky (11231052), Muhammad Zaini (11241064), Terrano Jazil Fadiatmoko (11241082)
Informatics Study Program, Institut Teknologi Kalimantan

## Abstract

The Masalembo corridor in the Java Sea is an accident-prone Java–Kalimantan–Sulawesi shipping route, most recently marked by the sinking of KMP Virgo Transport 8 on 13 September 2026. This project builds an image processing pipeline to detect ships in 12 Sentinel-1 radar images (VV and VH, July–December 2026) over a 20 × 20 km open-sea AOI. The pipeline consists of decibel conversion and edge masking, a speckle filter comparison, Gamma-distributed CA-CFAR segmentation compared with Otsu, morphological closing and connected component labelling, extraction of shape, intensity, and GLCM texture features, and confirmation in the VH channel. Evaluation against 295 manually labelled ground truth points gives a precision of 0.94, recall of 0.88, and F1 of 0.91; F1 on the six test dates labelled after the pipeline was frozen is 0.95. Otsu fails completely (F1 < 0.01), while VH confirmation reduces false alarms from 59 to 2. On average 2.7 ships are detected per acquisition (0.72 ships per 100 km²) with a median length of 121 m.

**Keywords:** Sentinel-1, SAR, ship detection, CFAR, Otsu, morphology, Masalembo

## 1. Introduction

### 1.1 Background

The waters around Masalembo connect Java, Kalimantan, and Sulawesi, and are known to be accident-prone because currents from several seas meet there. Recorded accidents include KMP Tampomas II (1981), KM Senopati Nusantara (2006), and the fire on KMP Mutiara Sentosa I (2017) (Marup, 2026). In the early hours of 13 September 2026, KMP Virgo Transport 8, sailing from Surabaya to Banjarmasin, sank in these waters with 243 people aboard (Fauzi, 2026); as of 15 September, 6 people had died and 129 were still missing (Fatir, 2026).

Ship traffic is usually monitored with AIS, but not every ship transmits it. Synthetic aperture radar (SAR) images record ships at night and in cloudy weather, so they can give a picture of traffic that does not depend on a transmitter aboard the ship.

### 1.2 Objectives

1. Build a ship detection pipeline for Sentinel-1 images with at least five image processing techniques, from preprocessing to feature extraction.
2. Compare techniques at each stage (speckle filters, Otsu vs CFAR, VH rule vs machine learning) and measure their effect with precision, recall, and F1.
3. Estimate the number, density, and size of ships in the AOI over 12 acquisitions.

### 1.3 Literature Review

Fitriani, Gaol and Kushardono (2019) detected fishing vessels in the Java Sea with CFAR on Sentinel-1 and matched them with VMS data; only 7.06% of detections matched VMS, which indicates that many ships are not covered by tracking systems. Pelich et al. (2019) used both Sentinel-1 polarisations for large-scale ship detection and validated it with AIS, with a detection rate above 80% for ships longer than 60 m. A CFAR detector sets an adaptive threshold from the background statistics around each pixel so that the false alarm rate stays constant (Gandhi and Kassam, 1988). Speckle in SAR can be suppressed with Lee's local statistics filter (Lee, 1980), while Otsu's method (Otsu, 1979) serves as the global threshold baseline.

## 2. Methodology

### 2.1 Data and AOI

The AOI is a 20 × 20 km square in the open sea of the Masalembo corridor, centred at 114.5576° E, 5.2161° S, chosen as the densest candidate that is entirely sea. The data consist of 12 Sentinel-1D IW GRDH acquisitions (VV and VH) from the same track with a 12-day repeat cycle, 12 July–3 December 2026, projected to UTM 50S with 10 m pixels (2,000 × 2,000 px).

The ground truth was made with a browser-based labelling tool that shows the image in 4 × 4 km tiles without detector results: 295 points (34 kapal/ship, 261 bukan_kapal/not a ship). The first six dates form the development set; the remaining six form the test set, labelled after the pipeline was frozen. Two members relabelled the images blind; positive agreement on the ship class with the main labels was 0.88 and 0.85.

### 2.2 Pipeline

| Stage | Technique | Parameters | Justification |
|---|---|---|---|
| Preprocessing | Intensity to dB conversion | 10·log₁₀ | The backscatter range is very wide; dB eases visualisation and statistics |
| Preprocessing | Edge mask and calm sea flag | 40 px edge; VV median < −20 dB | Removes crop boundary artefacts; calm sea dates are analysed separately |
| Enhancement | Lee vs median speckle filter | window 3, 5, 7 | Measures speckle suppression (ENL) and loss of ship contrast |
| Segmentation | Gamma CA-CFAR vs Otsu | Pfa 10⁻⁶, ENL 3.7, guard 21 px, training 85 px | CFAR adapts the threshold to the local sea background |
| Morphology | Closing disk(1) + component labelling | components ≥ 5 px | Joins ship fragments, drops speckle spots |
| Feature extraction | Shape, intensity, GLCM texture | 13 features; GLCM 32 levels, 21 × 21 px chip | Describes objects in physical units |
| Confirmation | VH peak passes the CFAR threshold | same Pfa and ENL | Metal ships stay bright in VH, sea ripples do not |

The 21 px guard was chosen to be larger than the 90th percentile ship diameter (≈ 10 px) so that ships do not raise the background estimate. CFAR runs on the original image rather than the filtered one, because filtering correlates the pixels and the Gamma distribution assumption no longer holds (Section 3.1).

### 2.3 Evaluation

Detection centroids are matched one-to-one with ground truth points on the same date within a tolerance of 10 px (100 m), outside the 40 px edge zone. The metrics are precision, recall, F1, and object IoU for each pipeline stage (A Otsu, B raw CFAR, C CFAR + morphology, D C + VH confirmation). As a bonus, logistic regression and random forest are compared with the VH rule using leave-one-date-out validation.

## 3. Results and Discussion

### 3.1 Preprocessing and Enhancement

The VV sea median ranges from −15.9 to −19.0 dB on the first nine dates, but falls to −21.1, −26.0, and −26.2 dB on 9 November, 21 November, and 3 December. These three dates are flagged as very calm sea; on 3 December 11.9% of VV pixels are zero (below the noise floor).

| Filter | Sea ENL | Change in ship contrast (dB) |
|---|---|---|
| Original | 3.7 | 0.0 |
| Lee 7 × 7 | 26.3 | −1.0 |
| Median 7 × 7 | 28.1 | −10.4 |

Lee 7 × 7 raises ENL from 3.7 to 26.3 while losing only 1.0 dB of ship contrast, whereas a 7 × 7 median erases small ships (the median object area drops to 0 px). Lee 7 × 7 was chosen for visualisation. However, when CFAR runs on the Lee image with its measured ENL (≈ 26), the object count rises from 30 to 1,044 because filtered pixels are correlated. With ENL 3.7, the Lee image and the original image give the same object count, so the filter adds nothing to detection and CFAR uses the original image.

### 3.2 Segmentation and Morphology

| Stage | Detections | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| A. Otsu | 105,275 | 9 | 105,266 | 24 | 0.00 | 0.27 | 0.00 |
| B. Raw CFAR | 1,592 | 33 | 1,558 | 0 | 0.02 | 1.00 | 0.04 |
| C. CFAR + morphology | 92 | 32 | 59 | 1 | 0.35 | 0.97 | 0.52 |
| D. C + VH confirmation | 32 | 29 | 2 | 4 | 0.94 | 0.88 | 0.91 |

![Otsu vs CFAR](../results/figures/03_otsu_vs_cfar.png)
*Figure 1. Otsu and CA-CFAR segmentation of the 20 × 20 km AOI.*

The Otsu threshold falls 0.5–2.9 dB below the sea median and passes 59–69% of pixels: because ships occupy only a tiny part of the image, Otsu splits the two sides of the sea distribution rather than ships from sea, producing more than 100 thousand objects. Even raising the Otsu threshold by +10 dB still gives 983 objects on 3 December. CFAR finds every ship (recall 1.00) but leaves many speckle spots. Morphological closing with disk(1) and a 5 px area limit removes 96% of false alarms at the cost of one ship.

The CFAR object count is stable with respect to window size: guards of 11–31 px and training windows of 61–121 px give 30–35 objects. On the nine normal-sea dates, Pfa from 10⁻⁵ to 10⁻⁸ gives almost the same object count. By contrast, on the calm sea of 3 December CFAR yields 53 objects, mostly spots on a background close to the noise floor.

### 3.3 Feature Extraction

Thirteen features are computed for each object: shape (area, major and minor axes, aspect ratio, compactness), intensity (VV and VH peaks, contrast against the background, VV−VH difference), and GLCM texture (contrast, homogeneity, energy, correlation). The features that best separate ships from non-ships are VV peak (AUC 0.998), mean intensity (0.997), VV contrast (0.983), and VH peak (0.976). The median VH contrast is 22.3 dB for ships and 0.8 dB for non-ships. This is the basis of the VH confirmation rule: ripples and speckle that are bright in VV are almost invisible in VH, while ships stay bright.

![VV and VH contrast distribution](../results/figures/04_scatter_kontras_vv_vh.png)
*Figure 2. VV contrast against VH; ships and non-ships separate along the VH axis.*

VH confirmation removes 57 of 59 false alarms, almost all of them on two calm sea dates (9 on 21 November and 48 on 3 December). The two remaining false alarms, on normal-sea dates, have VH contrasts of 15.5 and 22.7 dB, similar to ships. The price of this rule is that three ships with weak VH are also discarded, so recall drops from 0.97 to 0.88.

### 3.4 Comparative Analysis

The final pipeline reaches an F1 of 0.89 on the development set and 0.95 on the test set, so the rule designed on the first six dates does not overfit. The results are also insensitive to matching tolerances above 10 px: tolerances of 10, 20, and 40 px give the same F1 (0.91), while 5 px gives 0.84 because the centroids of long ships shift away from the label point.

| Model (leave-one-date-out) | Development F1 | Test F1 |
|---|---|---|
| VH rule (main pipeline) | 0.89 | 0.95 |
| Logistic regression, 2 features | 0.89 | 0.95 |
| Logistic regression, all features | 0.89 | 0.95 |
| Random forest, all features | 0.82 | 0.95 |

Logistic regression matches the VH rule, and random forest adds four false alarms on the development set. With only 33 ships, more complex models offer no advantage, so the simple and explainable VH rule is recommended.

The final pipeline detects 32 ships in 12 acquisitions (mean 2.7 per acquisition, 0.72 ships per 100 km² per acquisition), with a median length of 121 m (35–288 m). The count per date varies between 0 and 8 ships; ships often appear in pairs or groups.

![Final map](../results/figures/05_peta_akhir.png)
*Figure 3. Distribution of the 32 detected ships in the AOI over 12 acquisitions.*

Main limitations: (1) in very calm sea VV approaches the noise floor, so small ships with weak VH are missed; (2) objects smaller than 5 px (500 m²) are dropped by the morphology step, so small ships are hard to detect at 10 m resolution; the smallest detected ship is 35 m long; (3) the ground truth comes from visual interpretation without AIS, although two blind labellers checked it.

## 4. Conclusions and Recommendations

Gamma CA-CFAR on the original image, followed by morphological closing and VH confirmation, detects ships in the Masalembo corridor with an F1 of 0.91 (0.95 on the test set). Otsu is unsuitable for ship detection in open sea because ships are too small to form a histogram peak. The Lee 7 × 7 filter is best for visualisation but is not used for CFAR. Intensity features, especially VH contrast, best separate ships from non-ships, and the simple VH rule equals logistic regression and beats random forest.

Recommendations for further work: (1) validate detections with AIS data; (2) adjust the VH threshold specifically for calm sea dates so that ships with weak VH are not discarded; (3) extend the AOI and observation period, including counting traffic around the time of the accident; (4) try higher-resolution images for small ships.

## References

Fitriani, S.P., Gaol, J.L. and Kushardono, D. (2019) 'Fishing-vessel detection using synthetic aperture radar (SAR) Sentinel-1 (case study: Java Sea)', *International Journal of Remote Sensing and Earth Sciences*, 16(2), pp. 131–142. doi:10.30536/j.ijreses.2019.v16.a3235.

Gandhi, P.P. and Kassam, S.A. (1988) 'Analysis of CFAR processors in nonhomogeneous background', *IEEE Transactions on Aerospace and Electronic Systems*, 24(4), pp. 427–445.

Lee, J.S. (1980) 'Digital image enhancement and noise filtering by use of local statistics', *IEEE Transactions on Pattern Analysis and Machine Intelligence*, PAMI-2(2), pp. 165–168.

Otsu, N. (1979) 'A threshold selection method from gray-level histograms', *IEEE Transactions on Systems, Man, and Cybernetics*, 9(1), pp. 62–66.

Pelich, R., Chini, M., Hostache, R., Matgen, P., Lopez-Martinez, C., Nuevo, M., Ries, P. and Eiden, G. (2019) 'Large-scale automatic vessel monitoring based on dual-polarization Sentinel-1 and AIS data', *Remote Sensing*, 11(9), 1078. doi:10.3390/rs11091078.

**News sources (background of the accident)**

Fatir, M.D. (2026) 'Investigasi menyeluruh kecelakaan KMP Virgo', *ANTARA News Makassar*, 16 September. Available at: https://makassar.antaranews.com/berita/638221/investigasi-menyeluruh-kecelakaan-kmp-virgo (Accessed: 7 December 2026).

Fauzi, A. (2026) 'KMP Virgo Transport 8 tenggelam, 107 orang selamat dan 6 meninggal', *Suara.com*, 13 September. Available at: https://www.suara.com/bisnis/2026/09/13/173707/kmp-virgo-transport-8-tenggelam-107-orang-selamat-dan-6-meninggal (Accessed: 7 December 2026).

Marup, M. (2026) 'Riwayat panjang tragedi di Segitiga Bermuda Indonesia', *Metrotvnews.com*, 17 September. Available at: https://www.metrotvnews.com/read/bw6C2rXv-riwayat-panjang-tragedi-di-segitiga-bermuda-indonesia (Accessed: 7 December 2026).

Data: Contains modified Copernicus Sentinel data 2026.
