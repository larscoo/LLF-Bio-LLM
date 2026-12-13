# Additional publication figures v1

**ADDITIONAL PUBLICATION FIGURES COMPLETE — VERIFIED AND READY FOR REPORT INTEGRATION**

These figures visualize existing verified point estimates only. No scientific evaluation, statistical estimation, bootstrap or model inference was run. The frozen data, SAP, original analysis manifest/results/figures and report source package remain unchanged. The Word report was not modified.

## Sources

- `results/analysis/v1/descriptive/descriptive.json`: authoritative model and model–category metrics with full-precision values and counts.
- `results/analysis/v1/scientific_evaluation/error_rates.json`: existing Explanation Accuracy and category CAEER cross-check.
- `results/analysis/v1/figures/01_accuracy_coverage_data.json` and `05_category_caeer_data.json`: unchanged prior figure projections for numerical reconciliation.
- `results/analysis/v1/manifest.json` and `results/reviews/consolidated/freeze_v1/dataset.v1.json`: checksum authorities, not modified.

Source hashes and artifact hashes are in [manifest.json](manifest.json). [verification.json](verification.json) records source preservation, all 30 plotted points, all 21 CAEER numerator/denominator pairs, export checks, ordering and layout diagnostics. Plot data is retained as unrounded JSON and CSV; displayed percentages are derived from those values, never entered as rounded constants. All percentage values reconcile to the preserved numerator/denominator.

## Figures and captions

### 07 — Accuracy, explanation accuracy and review coverage

[PDF](07_accuracy_explanation_coverage.pdf) · [300-dpi PNG](07_accuracy_explanation_coverage.png) · [JSON](07_accuracy_explanation_coverage_data.json) · [CSV](07_accuracy_explanation_coverage_data.csv)

Comparison of answer accuracy, explanation accuracy and review coverage across candidate models. Answer accuracy and review coverage are calculated across all attempted responses, whereas explanation accuracy is conditional on response eligibility. Bar labels show point estimates to two decimal places; no new estimates or uncertainty intervals were calculated.

Nine horizontal bars use a shared fixed 0–100% axis, requested model order, compact top legend and two-decimal endpoint labels. The colors reuse original palette entries: Answer Accuracy #0072B2, Explanation Accuracy #56B4E9 and Review Coverage #E69F00. Numerators/denominators and the existing interval fields remain available in the plotting data; intervals are not drawn in this requested point-estimate chart.

### 08 — Annotated category CAEER

[PDF](08_category_caeer_annotated.pdf) · [300-dpi PNG](08_category_caeer_annotated.png) · [JSON](08_category_caeer_annotated_data.json) · [CSV](08_category_caeer_annotated_data.csv)

Correct-answer explanation error rate (CAEER) by candidate model and bioinformatics task category. Each cell reports the percentage and the corresponding numerator and denominator. The numerator counts eligible, correctly answered responses with Incorrect or Mostly incorrect explanations; the denominator counts eligible, correctly answered responses with any valid final explanation classification. Grey NA cells denote undefined estimates, distinct from observed 0.0%; none of the 21 current estimates is undefined. A dagger marks denominators below 10. These are frozen adjudicated classifications, not an independent human gold standard.

The seven categories are rows and the three models are columns in the requested orders. Every cell shows a one-decimal percentage above its exact numerator/denominator. The original cividis palette is reversed (`cividis_r`) to satisfy the requested light-low/dark-high sequential direction; the scale stays fixed at 0–100%. NA uses grey, with null retained in JSON and NA in CSV. There are no undefined estimates in the current 21 cells; synthetic regression controls exercise NA versus observed zero. Cell text selects black or white from the actual background contrast; the minimum ratio in this figure is **6.62:1**. A dagger flags denominators below 10, consistent with the existing figures.

## Style and report use

DejaVu Sans, base/axis 10 pt and title 11 pt; embedded TrueType PDF fonts (fonttype 42); explicit white figure, axes and export backgrounds. Figure A is 8.8 × 4.8 inches and Figure B 8.8 × 6.6 inches before tight export, adapted to horizontal grouping and seven category rows while retaining the original 8.8-inch figure convention. Legends are frameless; numbers use the original two-decimal bar/one-decimal heatmap conventions. PDF is vector; PNG is **300 dpi**, using the unchanged original metadata/export conventions and tight bounding boxes. Both formats suit a white document page; use the high-resolution PNGs in Word and preserve aspect ratio. Native Word insertion/layout has not been separately tested.

## Reproduce

From the repository root in Python 3.12.16 with NumPy 2.5.5 and Matplotlib 3.10.8 available:

```sh
python3 -m llm_experiments.report_figures --output results/analysis/report_figures_v1_reproduction
```

Choose a fresh directory: the command refuses to overwrite any existing artifacts. It reads the original analysis, verifies the sealed source hashes and frozen bindings before/after, and renders the same scientific files. [reproducibility.json](reproducibility.json) records a separate fresh-process run with **all 10 figure/data/caption files byte-identical**. Only local output paths and preservation-inventory scope differ in per-run audit metadata. No random numbers or new statistical calculations are used.

## Verification and regressions

- All **30** plotted estimates reconcile; all **21** CAEER numerators and denominators match two existing views.
- All **1,530 frozen bindings** and **112 previously existing analysis/support files** remain unchanged.
- Both figures visually inspected for clipping, overlap, contrast and readability; automated annotation-overlap counts are zero.
- PDF signatures, PNG readability/white backgrounds/300-dpi metadata, exact JSON and CSV numeric/NA round-trips pass.
- **29 targeted visualization/scientific-analysis tests passed**; **438 full repository regression tests passed**. See [targeted log](targeted_tests.log) and [full log](full_tests.log). Synthetic tests cover orientation/order, invalid count/value pairs, unrounded values, NA/zero distinction, contrast, overwrite refusal, export tampering and byte reproducibility.

```sh
python3 -m unittest tests.test_report_figures tests.test_scientific_analysis -v
python3 -m unittest discover -s tests -v
```

All new paths are Windows-compatible and within the repository-relative 150-character target and the current checkout's 260-character limit. A longer Windows checkout root still requires a local full-path check.
