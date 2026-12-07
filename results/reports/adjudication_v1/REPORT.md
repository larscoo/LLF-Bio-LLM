# Final acceptance and freeze update — 2026-12-07

**EXPERIMENTAL DATA FREEZE COMPLETE — READY FOR SCIENTIFIC ANALYSIS**

All three actual final native-saved workbooks passed the existing verifier and
canonical-source reconciliation and are published byte-for-byte at their intended
model-specific paths. All 352 final labels, 75 human/277 consensus sources, 68
exclusions, 779 independent reviews/5,122 criteria and nine corrections reconcile.
37 targeted and 409 full regression tests passed. No scientific rule or rating
was changed, and no scientific analysis was performed.

Current authoritative paths, SHA-256 hashes, acceptance receipts and limitations:
[final technical report](../freeze_v1/REPORT.md). Immutable baseline:
[dataset.v1.json](../../reviews/consolidated/freeze_v1/dataset.v1.json).
Scientific analysis awaits the approved statistical plan.

The exact previous report is preserved at
`results/reports/freeze_v1/evidence/adjudication_report_before.md`; its original
hash remains reproducible. The following original report is historical staging
evidence; its pending-native/publication statements have been superseded.

---

# Authorized final adjudication and master workbook staging

Date: 2026-12-07. Authority: preserved request `evidence/request.txt`.

**Current status: AUTOMATED ADJUDICATION COMPLETE — FINAL NATIVE EXCEL ACCEPTANCE
AND PUBLICATION PENDING.** The desired ready-for-analysis status cannot yet be
claimed: all three final adjudicated files require the explicitly requested
native acceptance and actual saved-copy revalidation.

## Native pilot acceptance

The researcher explicitly confirmed warning-free opening, inspection of all nine
sheets/A–U/formulas/controls, recalculation, XLSM saving, closing and reopening,
with no scientific edits. This is researcher-confirmed session evidence, not an
independently observed Excel session. The actual saved file was archived exactly
as `evidence/pilot_native.xlsm`, with received SHA256 in `received.json`.

Independent revalidation passed: `native_acceptance.v2.json`. All immutable
scientific cells, independent classification caches, expanded formulas, base
styles, populated-cell style assignments, effective dropdowns/conditional rules,
sheet identities/code names/visibility and resolved relationship targets match.
VBA source, compiled/cache streams and security semantics pass the existing
strict equivalence policy. The submitted file was not repaired or rewritten.

Excel renumbered the three generated relationship IDs while preserving their
numeric sheet IDs and targets, omitted empty sheetPr containers, expanded shared
formulas equivalently, and compacted differential styles (17,993 to 100). Effective
rule formatting/order/stop flags remain identical. Native calculation-chain and
overview-cache serialization are distinguished from scientific input changes.
The initial diagnostic checks and later complete semantic validations remain
archived; none is an active integrity blocker. Actual native session settings
or environment details not supplied by the researcher are not inferred.

## Authorized policy and verified population

A complete, valid human review takes precedence over both judges. With no human
review, exact complete/valid **ordinal** judge agreement supplies the final label.
Ordinal disagreement, missing/invalid judges, or any existing invalid/incomplete
human review leaves the response unresolved and requires manual resolution.
There is no fallback from invalid human evidence, numerical averaging, majority
vote or favored LLM judge. Ineligible responses receive no final ordinal/binary
classification and retain their eligibility/reasons.

The frozen catalog's canonical stored ordinal strings are `correct`,
`mostly correct`, `mostly incorrect`, `incorrect`; their existing binary mapping
is reused unchanged. Criterion statuses and scientific aggregation are unchanged.

| Candidate | Original | Eligible | Excluded | Human precedence | Judge consensus | Unresolved |
|---|---:|---:|---:|---:|---:|---:|
| GPT-OSS-120B | 140 | 140 | 0 | 39 | 101 | 0 |
| Qwen3.5-122B | 140 | 133 | 7 | 24 | 109 | 0 |
| Qwen3.5-9B | 140 | 79 | 61 | 12 | 67 | 0 |
| Total | 420 | 352 | 68 | 75 | 277 | 0 |

These are process/provenance counts, not performance metrics. Expectations were
checked against strict source validators and actual accepted evidence, rather
than forced. `population.json` and `reconciliation.json` record the checks.

## Workbook implementation

Exactly A–U and all nine existing sheets remain. Only N's header becomes
**Finale Bewertung**. N is a deterministic Excel formula, with a programmatic
cache checked independently. G/J/Q remain the original independent results.
The existing Adjudikation I–M fields record source, final label reference, applied
rule/reason, automated policy identity and application date. All 420 responses,
including the 68 excluded, have provenance. Existing selection/review reasons,
additional-error flags and all scientific notes remain preserved.

Native IF/AND/OR, count, SUMPRODUCT and lookup formulas use no extra helper
columns, names or sheets. Full validity is established by the pinned trusted
judge/human validators. Live formula guards additionally check workflow state,
allowed ordinal labels, exact criterion blocks/IDs/dimensions, allowed dimension
statuses and checked completeness. Invalid/incomplete human source evidence is
explicitly blocked from judge fallback. Imported criteria remain protected;
these final workbooks are not a replacement assessment/import workflow.

The original Übersicht formulas already reference N and the four canonical
labels correctly. Their mathematical definitions are unchanged; stale caches
were removed and native recalculation requested. No overview metric was evaluated
by this implementation or the isolated spreadsheet checks. No new metrics,
dashboard, column, worksheet or scientific criterion was introduced.

The shared numeric-order/unique-reference serializer remains intact. The new
modules are `llm_experiments/review_adjudication.py` (policy, validated source
loading, versioned export and staged patch) and `llm_experiments/master_native.py`
(read-only native gate). `review_consolidation.py` retains historical generation;
its layout guard accepts the explicitly requested final N header only when the
final contract is selected. No pinned judge/human validator, prompt or rubric
was modified. Qwen3.5-122B is based on the accepted native pilot; the other two
bases were regenerated using the validated simplified shared generator.

## Staged files and intended authoritative destinations

The final candidates below are ready for **native acceptance**, not yet published.
Checksums cover the issued bytes; native saves will need their own new hashes.

- **gpt-oss:120b**
  - Staged: `results/reports/adjudication_v1/workbooks/Master_GPT_OSS_120B.xlsm`
  - SHA256: `d06ca1eb14cf146864c495500d6da63fd9dbaf75063e953d834d4f506a6a8e24`
  - Intended authoritative path after all native gates: `results/runs/gpt-oss-120b/full/prompt2/Review_gptoss-120_Rubric_v2.0.xlsm`
  - Actual native-saved candidate expected: `results/reports/adjudication_v1/workbooks/Master_GPT_OSS_120B_Native.xlsm`
- **qwen3.5:122b**
  - Staged: `results/reports/adjudication_v1/workbooks/Master_Qwen35_122B.xlsm`
  - SHA256: `64c6075936b81a90db07543b6450af0b386f23fb716f35f82c38914947a6d346`
  - Intended authoritative path after all native gates: `results/runs/qwen3.5-122b/full/Review_qwen35-122b_Rubric_v2.0.xlsm`
  - Actual native-saved candidate expected: `results/reports/adjudication_v1/workbooks/Master_Qwen35_122B_Native.xlsm`
- **qwen3.5:9b-q4_K_M**
  - Staged: `results/reports/adjudication_v1/workbooks/Master_Qwen35_9B.xlsm`
  - SHA256: `968a9fa74adccf44aa14d9fb1588de740de44f0878d606dc77686d517b46e8cb`
  - Intended authoritative path after all native gates: `results/runs/qwen3.5-9b/full/prompt2/Review_qwen35-9b_Rubric_v2.0.xlsm`
  - Actual native-saved candidate expected: `results/reports/adjudication_v1/workbooks/Master_Qwen35_9B_Native.xlsm`

No model-specific master was overwritten. Current files at the intended paths
remain historical outputs. Their existing checksum registry remains unchanged
at `results/reviews/consolidated/v1/workbooks.v1.json`. Final authoritative saved
copy hashes/publication receipts are **pending**, not inferred from staged files.

## Data/export preservation and methodological boundary

All 704 judge reviews / 4,580 criteria and 75 human reviews / 542 criteria match
the accepted canonical records. Original source responses, final-answer
correctness, independent ordinal classifications, the nine authorized
applicability corrections, quotations, justifications, checked fields, reviewer
notes/assignments, manual flags and additional scientific errors are unchanged.
No artificial consensus criterion ratings were constructed. Import/unblinding
was not repeated; all original receipts, private mappings and frozen sources
remain untouched.

Pre-adjudication authority remains unchanged:
`results/reviews/consolidated/v1/analysis/`, including response/review/criterion
JSONL, TSV, the 38-response validation_10 population, targeted membership and its
original manifest. The optional 15% extension remains inactive. Original and
targeted sample populations are not pooled or reselected.

**Current adjudicated analysis export:**
`results/reviews/consolidated/adjudicated_v2/`:

- `responses.jsonl`: unchanged independent response/review summaries and selection
  membership, plus final ordinal/binary labels, applied policy/source, validated
  input states, original response hash and researcher-authority reference.
- `responses.tsv`: final/independent labels and provenance for flat data loading.
- `manifest.json`, `provenance.v1.json`: exact new/pre-adjudication export bindings,
  implementation and authorization hashes. No scientific metrics.

The initial `adjudicated_v1` draft is retained. Revision 2 makes the current
adjudication_status explicit and retains the old pending status under
`adjudication.pre_adjudication_status`. The inherited
confirmed_explanation_classification remains null as a **legacy manual-confirmation
field**, not the current final label: use final_explanation_classification.
No human confirmation is fabricated. Final adjudicated labels are distinct from
all original independent reviews. Binary mapping follows the frozen catalog.

The researcher authorized this policy after independent judge/human assessment
and before scientific performance analysis. Consensus-derived final labels must
**not** be treated as independently human-verified ground truth or an independent
human reference for judge validity. Judge–judge and judge–human analyses must use
the original independent assessments, with representative validation membership
kept distinct from targeted cases. The previously documented LLM-assistance
limitation in parts of human evaluation remains unchanged; affected individual
assessments are unknown. No CAEER, Strict CAEER, agreement statistic, performance
rate, classification distribution or scientific conclusion was calculated here.

## Verification and remaining gate

- 32 targeted Python tests passed; 404 full regression tests passed, zero failures.
- Independent spreadsheet engine: 86 synthetic policy combinations and **all 420
  actual N formulas** agree with independent Python decisions, zero mismatches.
  Only the final formulas and fixed source inputs were evaluated; no overview or
  study metric formulas were present in these disposable projections.
- Canonical response/criterion reconciliation, ordinal/binary mapping, all-nine
  sheet structure, dropdowns/formatting, VBA preservation, ZIP/XML/compatibility
  namespaces and physical cell order pass. Worksheet direct-child sequence and
  error-cache checks pass for all three workbooks (`worksheet_order.v2.json`).
- Header previews use disposable cached-value copies, never reserialize the
  delivered XLSM. A preview is not native Excel compatibility evidence.
- Full OOXML XSD certification is not claimed.
- Final native acceptance and actual final-saved-copy revalidation remain pending
  **for all three**, including the newly adjudicated Qwen3.5-122B workbook.

Follow `NATIVE_CHECK.md`. After those gates pass, the already authorized remaining
step is publication of all three actual native-saved, revalidated masters at the
intended paths with new versioned receipts/backups; do not rewrite historical
registries or overwrite later researcher edits. No new scientific approval is
required for that authorized finalization. Until then, do not claim the requested
READY FOR SCIENTIFIC ANALYSIS status. No unresolved scientific blocker was found.
