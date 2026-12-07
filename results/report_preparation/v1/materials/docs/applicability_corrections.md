# Authorized applicability corrections — native acceptance pending

2026-12-06. The nine researcher-authorized corrections have been applied to a
**separate corrected workbook**. Human Assessment Contract v1.1 staging now
accepts **75 complete valid responses and 542 criterion assessments**. There
are no remaining applicability conflicts or other programmatic validation
blockers. Native Excel acceptance of the corrected copy remains pending.

No actual finalized human import, controlled unblinding, master modification,
adjudication or scientific performance analysis has been performed. Previously
issued reports and their manifests remain unchanged historical evidence.

## Authorization and exact corrections

`authorization.txt` preserves the researcher's complete authorization verbatim.
`corrections.v1.json` binds its SHA256, the authenticated blinded action list,
source/corrected workbook hashes, exact before/after values, scientific rationale,
frozen evidence hashes and preparation implementation. The preserved `prepare.py`
records the one-time operation. It creates fresh destinations and must not be
rerun over existing outputs.

Each Review-ID, criterion ID, address and original value was checked against
`amendment_v1/applicability_actions.json`, the normalized workbook and the pinned
task evidence **before** modification.

All changes are on **Kriterienbewertung A**, from `Correct` to `Not applicable`:

| Blinded Review-ID | Criterion | Cell | Frozen condition and rationale |
|---|---|---|---|
| HR-22a591e6d8dbbcda580eb6b9aa5d62e8 | RE-M3 | G126 | overlap=false; no overlapping motif occurrences |
| HR-22a591e6d8dbbcda580eb6b9aa5d62e8 | VC-M3 | G129 | overlap=false; no overlapping motif occurrences |
| HR-4cd1087fef5bd42e918f61ee0d7b1a07 | RE-M3 | G175 | overlap=false; no overlapping motif occurrences |
| HR-4cd1087fef5bd42e918f61ee0d7b1a07 | VC-M3 | G178 | overlap=false; no overlapping motif occurrences |
| HR-6193ceb7babc145ae2739ddc3b894312 | RE-M3 | G133 | overlap=false; no overlapping motif occurrences |
| HR-6193ceb7babc145ae2739ddc3b894312 | VC-M3 | G136 | overlap=false; no overlapping motif occurrences |
| HR-a8a9ff1f835d4802ec9a040b50601254 | RE-TR3 | G91 | stop_or_incomplete=false; neither in-frame stop nor incomplete terminal codon |
| HR-c2068912c6c60687366241d2e9fd5028 | RE-TR3 | G98 | stop_or_incomplete=false; neither in-frame stop nor incomplete terminal codon |
| HR-c6656331af396aa6f92c3755e8b303bf | RE-TR3 | G112 | stop_or_incomplete=false; neither in-frame stop nor incomplete terminal codon |

These are explicit applicability corrections under the existing rubric, not an
automatic reassessment of explanation quality. No condition, criterion wording,
aggregation rule or LLM judge documentation requirement was changed.

## Files and checksums

| Artifact | Repository-relative path | SHA256 |
|---|---|---|
| Original completed evidence, unchanged | results/reviews/Human_Review.xlsm | 3435d8c17d3216da5287e348d2760c456fc8123102eb91bc11ac4ff886b8115f |
| Normalized baseline, unchanged | results/reports/review_consolidation_v1/amendment_v1/Human_Review_Normalized.xlsm | ff13fba1498b48be801812f521df5fdad1c4d52ccf5c684f5fe938157d516501 |
| Corrected copy for native testing | results/reports/review_consolidation_v1/amendment_v1/Human_Review_Corrected.xlsm | 80a831a4e79024a5216d8605a861fdc50a7e16b4a7d77ca813258caa52571621 |

The original completed and normalized workbooks are preserved. Stable
Review-ID/criterion-ID comparison proves **exactly nine changed ratings and all
other 533 ratings unchanged**. All justifications, quotations, notes, checked
indicators, workflow states and fixed reviewer assignments are identical.
Questions, explanations, criterion descriptions and applicability metadata are
unchanged.

Only `xl/worksheets/sheet2.xml` differs between the normalized and corrected
packages. Within that part, all surrounding XML bytes remain exact after masking
the nine authorized cells. Every other OOXML part, including VBA, formulas,
workbook metadata, restored validations and conditional formatting, is
byte-identical. The accepted namespace-preserving writer was used without an
Excel-library round trip. All original native integrity guards pass.

## Validation and aggregation

| Check | Result |
|---|---:|
| Present, complete and valid human responses | 75 |
| Valid criterion assessments | 542 |
| Applicability conflicts | 0 |
| Missing required ratings | 0 |
| Invalid status values | 0 |
| Duplicate response/criterion associations | 0 |
| Incomplete or invalid responses | 0 |
| Authorized rating changes | 9 |
| Other ratings unchanged | 533 |
| Explanation-level ordinal classification changes | 0/75 |
| Explanation-level binary classification changes | 0/75 |

`staging/staging_report.json` and `staging/staged_reviews.jsonl` contain the
complete blinded, **unfinalized** staging results. `invalid_records.jsonl` is
empty. Staging creates no import receipt and does not assert finalization.
Optional H/I remain optional and empty values remain empty.

All 75 before/after explanation classifications were recomputed using the frozen
aggregator and checked independently against its documented precedence. Corrected
vectors also pass the frozen applicability map. Original vectors are used only
for the authorized rating-only comparison; their former applicability errors
are not waived. **No ordinal or binary classification changes.**
`aggregation.json` records comparisons and classification hashes without exposing
individual classifications, distributions or judge assessments.

ZIP CRC, XML well-formedness, OOXML namespace/compatibility resolution, immutable
inputs, formulas, VBA integrity, effective RE/VC validation and conditional
formatting pass. These are not full external OOXML XSD validation or proof of
native Excel behavior. Formula definitions are preserved; native recalculation
and displayed cached values must be checked after the researcher's save/reopen.

The targeted suite passed **60 tests**. The full regression suite passed
**372 tests** with no failures. Automated commands and final results are in
`tests.json`, `targeted_tests.log` and `full_tests.log`. The controls remain synthetic. The
actual corrected production workbook was staged and compared without import or
unblinding. No scientific performance metric was calculated.

## Required native acceptance and subsequent consolidation

Follow [NATIVE_ACCEPTANCE.md](NATIVE_ACCEPTANCE.md). Test the final corrected
workbook, not the earlier normalized baseline. Save the native copy as:

`results/reports/review_consolidation_v1/amendment_v1/Human_Review_Corrected_Native.xlsm`

Native acceptance remains **pending** until the researcher confirms warning-free
open/save/close/reopen and the saved file passes programmatic revalidation.
`readiness.v3.json` records this gate. Do not infer acceptance from automated
tests or read-only previews.

Once that gate passes, the researcher has already authorized the remaining
finalized import, controlled unblinding, original-response association, staged
integration of Judge A/B and human assessments into the three masters,
deterministic aggregation, analysis-ready exports and reconciliation. No further
scientific approval is required for those authorized steps. Preserve all
independent assessments. No majority vote, automatic adjudication, unapproved
confirmed classification or final scientific analysis is authorized.

The study-level limitation of LLM assistance during parts of human evaluation
remains documented; affected individual records are unknown and not inferred.
