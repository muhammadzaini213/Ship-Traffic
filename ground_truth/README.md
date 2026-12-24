# Ground Truth

Manually label about 100–200 ship objects in the selected images. Save the result as `ground_truth/ground_truth.csv` with the columns:

- `id`
- `date`
- `row`
- `col`
- `label`
- `labeler`
- `second_labeler`
- `label_awal` (original label; filled in automatically by the labelling tool when a reviewer changes the first labeller's label)

The `second_labeler` column exists for review mode (`--review`) and is empty in the final file, because the cross-check was done blind in separate files (`ground_truth_athif.csv`, see the review below). The `label_awal` column stores the label before re-review.

## Method

### Labelled images

First wave (**development set**, six dates): five normal-sea dates with ships (2026-07-12, 2026-07-24, 2026-08-29, 2026-09-10, 2026-10-04) and one calm sea date (2026-12-03) for comparison. Second wave (**test set**, the remaining six dates: 2026-08-05, 2026-08-17, 2026-09-22, 2026-10-16, 2026-11-09, 2026-11-21), labelled after the pipeline was frozen and used as a separate test set. The test set labeller had already seen the final map, so the labelling is not fully blind to the model. The images opened are `data/raw/S1_YYYYMMDD_VV.tif` (linear sigma0, EPSG:32750, 10 m pixels).

### Tool and scanning procedure

1. **Main tool:** run `python scripts/labeling_server.py --labeler "Name"`, then open `http://127.0.0.1:8765`.
   The tool shows the image in 400 × 400 px tiles (5 × 5 grid) with a 24 px context margin and a display range of
   median−6 to median+14 dB per date, and saves every click directly to `ground_truth/ground_truth.csv`.
   Scanned tiles are recorded in `ground_truth/labeling_progress.json`. Keys: `1` kapal (ship), `2` bukan_kapal (not a ship),
   `3` ragu (uncertain), `N`/`→` next tile (marks the tile as done), `Z` undo, `R` 10 random sea points, Shift+click delete.
   Ship/uncertain points snap to the brightest pixel within a 3 px radius so object centres are consistent.
   CFAR results are deliberately not shown.
   The **second reference panel** (the *Second panel* option, added after the test set was labelled) shows the same tile
   from the raw data in another way: coloured VV (magma), VH, or an R = VV, G = VH, B = VV − VH composite, with a range of
   median−2 to median+20 dB so the sea is darker. You can click in either panel, and the cursor position is marked in both.
   Points still snap to the bright VV pixel. Labels created or changed with the help of VH use information that
   the VH confirmation rule also uses, so the evaluation of that step may be slightly optimistic; this is noted in the report.
   **Re-review (after the first evaluation):** the labeller reviewed the points again with the second panel. Six points changed
   label (old labels are kept in `label_awal`), two small ships were added on 2026-10-16, and duplicate clicks were removed.
   The changes go both ways: some make the pipeline look better (small objects near large ships), some
   worse (three ships with weak VH rejected by VH confirmation). Because the labeller had already seen the evaluation results,
   this review is not blind and is stated as a limitation.
   **Cross-check by a second labeller (blind):** Athif labelled all 12 dates independently in a separate
   file (`ground_truth_athif.csv`, 272 points outside the edge zone), without seeing the main labels or the pipeline results.
   Comparison with `python scripts/kesepakatan_pelabel.py ground_truth/ground_truth_athif.csv`
   (`results/tables/03_kesepakatan_pelabel.csv`, `03_beda_pelabel.csv`): of the 33 main ships and Athif's 26 ships,
   26 are the same (positive agreement 0.88). No ship was labelled bukan_kapal by another labeller; the differences
   are only 5 ships that Athif marked `ragu` (#6, #19, #232, #295, #296) and 2 ships that Athif did not mark
   (#20, #25, calm sea on 2026-12-03). Almost all of them are objects that also changed in the re-review, i.e. small
   objects that really are ambiguous. Cohen's kappa is not computed because each labeller's bukan_kapal points are random sea
   samples that do not coincide. The main labels were not changed because of this comparison.
   **Second cross-checker (blind):** Terra relabelled all 12 dates (`ground_truth_terra.csv`, 145 points).
   Terra's first file was made on images of another AOI (the old default centre of `make_aoi.py`), failed the script's AOI check, and was replaced.
   In the new file, all 25 of Terra's ships match the main labels (positive agreement 0.85). Nine main ships
   were not marked: six are the second ship of a pair only 34–47 px apart (#9, #12, #17,
   #232, #295, #296; Terra marked only one ship per pair), two are in the calm sea of 2026-12-03 (#20, #25, also
   not marked by Athif), and #19 (marked `ragu` by Athif). The script matches points before dropping the edge zone,
   so ships on the boundary (#14 at column 39, Terra's click at column 40) stay paired.
2. Alternative without a server: run `python scripts/buat_petak_labeling.py` to create a 4 × 4 grid of 500 × 500 pixel tiles per date in `results/labeling/<date>/`. Each tile has absolute pixel coordinate axes and a fixed stretch of −28 to −2 dB.
3. Another alternative: open the raw GeoTIFF in QGIS and set the dB stretch to the same range.
4. Scan **every tile**, not only detector candidates, so recall is not biased. CFAR candidates may only be used for comparison after scanning is finished.
5. Record the object centre in `row` and `col` pixel coordinates. One object is one row.

### Decision rules

- `kapal` (ship): a clear bright spot, usually elongated or hull-shaped, with high contrast against the surrounding sea. If you see a bright chain with sidelobes, record the centre of the hull, not the sidelobe.
- `bukan_kapal` (not a ship): a random sea point with no sign of a ship. Take about 50–100 points spread over different tiles, including open sea, near land, and near bright objects, so that false alarms can be counted.
- `ragu` (uncertain): used when an object is too small, too close to another object, or its shape cannot be determined. `ragu` rows are decided together after the cross-check; the final decision is written in the `label` column.

### Cross-check and resolving differences

The second labeller checks every row without seeing the first label, then fills in `second_labeler`.
With the labelling tool, a blind check is done by running the tool with separate files
(`--csv ground_truth/ground_truth_pelabel2.csv --progress ground_truth/labeling_progress_pelabel2.json`), then comparing the two
files. `--review` mode (the reviewer sees and changes the first labels; changes are recorded in `label_awal`)
is faster but **not blind**; if this mode is used, state it as a limitation. Differences are resolved by discussion and, if needed, by looking at the tile again at a different zoom and comparing the VH polarisation. If there is still no agreement, the object is labelled `ragu` and excluded from the main metrics; the decision and its reason are recorded in the team log.

### Output format

`ground_truth/ground_truth.csv` is filled in using the existing header. Example rows:

```csv
id,date,row,col,label,labeler,second_labeler,label_awal
1,2026-08-29,692,1199,kapal,A,B,
2,2026-08-29,300,450,bukan_kapal,A,B,
```

`id` is unique and sequential. `date` uses the `YYYY-MM-DD` format. `labeler` and `second_labeler` contain labeller names. Undecided `ragu` rows are not deleted, but are not used in the main evaluation.

## Limitations

- At 10 m pixels, small ships (below about 20–30 m) appear as only a few pixels or even one, so they are easily confused with sea noise.
- Sidelobes, shadows, and *ghosts* of strong targets can appear as separate bright spots; object centres must be set consistently so that matching is not biased.
- Calm sea lowers the clutter and with it the detector threshold; the same object can look different between dates.
- Moving ships leave a wake and can break into several components; the rule: every separate object that looks like a ship gets one row, including small objects near large ships (possibly a tugboat and barge pair).
- Object centre positions depend on visual interpretation, so the matching tolerance (for example 3–5 pixels) must be set before evaluation.
- Manual labelling is subject to fatigue and bias; that is why two other labellers cross-checked it blind (positive agreement 0.88 and 0.85) and doubtful objects are labelled `ragu`.
- Atmospheric conditions, incidence angle, and ship heading affect how targets look; labels are only valid for the labelled dates and scenes.
