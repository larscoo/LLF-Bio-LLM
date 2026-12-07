# Final review consolidation report

2026-12-06. **REVIEW CONSOLIDATION COMPLETE — PROGRAMMATICALLY VALIDATED.**
Native Excel acceptance of the corrected human input is accepted on the basis of
the researcher's confirmation **and** successful independent programmatic
revalidation. Native acceptance of the three newly extended master workbooks is
still pending. No scientific adjudication or final performance analysis was
performed.

## Acceptance, import and controlled association

The actual submitted input was
`results/reports/review_consolidation_v1/amendment_v1/Human_Review_Corrected_Native.xlsm`.
It was archived byte-for-byte as `evidence/native_received.xlsm` before import.
`received.json` records both hashes and distinguishes the researcher's native
Excel observations from programmatic findings.

Under Human Assessment Contract v1.1:

- All **75 human responses and 542 criterion assessments** are complete and valid.
- All nine authorized Not applicable corrections match the corrected baseline.
  The remaining 533 ratings, all H/I/K text, J indicators, task notes, workflow
  states, assignments and immutable scientific inputs are unchanged.
- Original formulas, effective validations/conditional formatting, workbook
  structure and accepted native VBA serialization pass the existing strict guards.
- All **75 native Excel classification caches** agree with deterministic
  aggregation. No missing, invalid, duplicate or unresolved human record remains.
- Native acceptance was explicitly researcher-confirmed. The application opening,
  macro execution and save/reopen were not independently observed by the agent.

The finalized trusted import is `results/reviews/imports/human_01/`. Its exact
received XLSM, records, validation proof and new receipt pair are retained. A
semantic duplicate import was rejected without modifying receipts or creating a
second destination. Earlier judge imports were revalidated, never re-imported.

Controlled unblinding used the original private mapping, not task text, row
similarity or inferred model identity. The 75 unique associations match the
original response hashes and frozen candidate assignments. Unblinded artifacts
are under `results/reviews/consolidated/v1/human_unblinded/`.

## Reconciliation

Criterion counts below are scientific assessments actually present, not empty
placeholder rows. Both original A/B sheets retain all original task metadata;
excluded tasks have blank assessment fields. The human sheet contains selected
responses only.

| Candidate | Original | Eligible | Excluded | Judge A reviews / criteria | Judge B reviews / criteria | Human reviews / criteria |
|---|---:|---:|---:|---:|---:|---:|
| candidate_01 — GPT-OSS-120B | 140 | 140 | 0 | 140 / 920 | 140 / 920 | 39 / 298 |
| candidate_02 — Qwen3.5-122B | 140 | 133 | 7 | 133 / 870 | 133 / 870 | 24 / 169 |
| candidate_03 — Qwen3.5-9B | 140 | 79 | 61 | 79 / 500 | 79 / 500 | 12 / 75 |
| **Total** | **420** | **352** | **68** | **352 / 2,290** | **352 / 2,290** | **75 / 542** |

Total: **704 judge reviews / 4,580 judge criteria**, plus **75 human reviews /
542 human criteria**. All 779 independent reviews are complete. There are no
missing/invalid/duplicate review associations and no unresolved assessments.
Manual-review flags and additional scientific errors remain unchanged and await
the later adjudication process; completeness does not resolve those cases.

| Human reviewer | Responses | Criterion assessments |
|---|---:|---:|
| Luisa | 25 | 156 |
| Fabian | 23 | 143 |
| Lars | 27 | 243 |

The original **38-response representative 10% population** remains separately
identifiable. Targeted membership and overlaps are preserved. The optional 15%
extension is inactive. The 277 eligible responses not selected for human review
are explicitly unselected, while the 68 excluded responses remain excluded.
Neither population receives fabricated human ratings.

## Published master workbooks and immutable originals

All three were staged, validated and reconciled before replacing their original
paths. The published files are byte-identical to their retained publication
stages. `workbooks.v1.json`, `publication.json` and `sources.json` record original,
staged, published and backup SHA256 values. The backups are filesystem read-only.

| Candidate | Published master | Immutable original backup |
|---|---|---|
| candidate_01 | results/runs/gpt-oss-120b/full/prompt2/Review_gptoss-120_Rubric_v2.0.xlsm | results/reports/review_consolidation_v1/final_v1/backups/01.xlsm |
| candidate_02 | results/runs/qwen3.5-122b/full/Review_qwen35-122b_Rubric_v2.0.xlsm | results/reports/review_consolidation_v1/final_v1/backups/02.xlsm |
| candidate_03 | results/runs/qwen3.5-9b/full/prompt2/Review_qwen35-9b_Rubric_v2.0.xlsm | results/reports/review_consolidation_v1/final_v1/backups/03.xlsm |

Each workbook has nine sheets: the six original native sheets plus
`Kriterienbewertung Human`, `Prüfnotizen` and `Adjudikation`.

- A/B receive their canonical independent judge assessments. Human G:K retain
  exact human documentation and ratings. L:O retain flags, reasons, reviewer and
  source identity. Every rating/supporting field was compared to its canonical
  source, including empty optional human text.
- Original candidate data, task IDs, questions, explanations, stored final-answer
  correctness and model fields remain unchanged. P adds the original final answer
  using lossless JSON for structured answers. Added Q:AT expose human review,
  eligibility/exclusions, binary results, per-row disagreement flags, population
  membership, manual/error controls, source identity and pending adjudication.
- Existing G/J/M and overview formula definitions are preserved. Human and binary
  formulas follow the frozen aggregation. All programmatic result caches and
  per-row projections match the canonical records. These caches are not claimed
  as native calculation of the extended masters.
- Original outdated transcription criterion metadata is synchronized to the
  authoritative frozen wording/conditions. `workbook_01.json` through
  `workbook_03.json` enumerate the individual metadata changes. No criterion
  assessment, rubric rule or reference evidence was reinterpreted.
- RE/VC dropdowns and current-status conditional formatting cover all criterion
  rows. Full-range filters cover original A/B and human rows. Confirmed N now has
  all four frozen labels; the stray status dropdown on the model column is removed.
  Confirmed N and adjudication decisions remain entirely blank.
- `Prüfnotizen` preserves additional errors, literal evidence, independent checks,
  calculations and human task notes. `published_data_audit.json` independently
  compares all such rows and source/reviewer associations to canonical records.

All original sheet names, IDs/code names, visibility, defined names, methodology,
hidden criterion source, VBA bytes, style and theme bytes are retained. New sheet
declarations and content types are consistent, and stale calculation-chain
references are removed. Worksheet order/error-cache checks and read-only typed
workbook loading pass for all three. No full external OOXML XSD certification or
native-master Excel acceptance is claimed.

The original synchronization code snapshots only A/B G:K and can regenerate
assessment rows. Its drawing button is disarmed and moved away from added data
headers. Canonical A/B/Human criterion sheets are protected with locked styles.
Source inspection confirms no Unprotect/UI-only bypass or workbook-open event.
The macro's ClearContents operation therefore cannot overwrite protected imported
ratings. VBA itself remains unchanged. This is an accidental-edit guard, not
encryption; do not deliberately remove it or regenerate canonical sheets.

## Execution evidence and provenance

All six original imports, receipts, raw accepted reviews, frozen task populations,
scientific instructions, rubric and hash-bound execution supplements pass their
existing validators. Judge A is consistently recorded as **GPT-6.2 Sol High** in
the supplied execution records. Judge B is **GPT-6.2 Astra High**, supported by the
existing post-completion screenshots and explicit researcher confirmation that
settings remained unchanged throughout all three runs.

Judge A's records are provided execution evidence; missing full-run assertions,
build versions, timestamps or session identifiers are not invented. No session's
full execution configuration is claimed as independently observed.
`judge_verification.json` retains the exact resolved metadata and source hashes.
No execution supplement, original import or ledger receipt was rewritten.

The original `human_review_v2.py` is itself pinned by execution evidence and was
kept byte-identical. The additive `human_review_v3.py` retains its scientific,
receipt, sample, eligibility and execution checks, and resolves the exact original
master bytes through registered immutable backups after publication. It checks
both the published current hash and the original expected frozen hash. The
original experiment manifest and historical source baselines are unchanged.

## Analysis-ready exports

All paths below are under `results/reviews/consolidated/v1/analysis/`:

| File | Purpose / coverage |
|---|---|
| responses.jsonl | 420 original responses, source metadata, original question/answer/explanation, stored answer correctness, eligibility, explicit review states, independent results, selection populations and pending confirmation |
| reviews.jsonl | 779 unchanged source-qualified review records and deterministic aggregation |
| criteria.jsonl | 5,122 source-qualified criterion assessments, including all original scientific fields |
| validation_10.jsonl | The 38 representative human validation responses |
| targeted.jsonl | Targeted human cases, retaining overlap with the representative sample |
| responses.tsv | Flat Excel-ready convenience view; import text as TEXT |
| manifest.json | Exact counts, file hashes and interpretation |

JSONL preserves nested types and nulls and is the lossless primary representation.
Excluded, unselected, complete and unresolved states are explicit. Confirmed and
adjudicated fields remain null. Targeted reviews must not be pooled into the
representative validation population. No response-completion rate, accuracy rate,
classification distribution, kappa, confusion matrix, CAEER or other scientific
performance metric was calculated here.

`results/reviews/consolidated/v1/dataset.v1.json` binds the dataset, master
registry, import/unblinding records, original scientific freeze, execution evidence
and human correction/authorization evidence. `artifact_manifest.json` hashes the
final technical evidence and implementation. Previous reports remain historical.

## Tests, repeat execution and remaining gate

Targeted regression: **66 passed**. Consolidation component controls: **5 passed**.
Full final regression: **377 passed**, no failures or skipped acceptance gates.
The controls are synthetic; actual data were source-reconciled without adjudication.
`tests.json` and logs retain exact commands and results.

The first post-publication full run found one additional historical source-path
assertion expecting the old master bytes at the now-authorized replacement path.
It is retained in `full_tests_initial.log`. That assertion now uses the same
registered original-byte resolver as three other source-preservation tests.
Every original expected SHA256 remains enforced, and current publication/backup
tampering is separately rejected. No frozen baseline, source artifact or scientific
validator was changed to obtain passing tests. The final full run passed all 377.

Repeat publication verified existing output read-only, with no duplicated rows.
Synthetic tests confirm that subsequent researcher changes are refused and
preserved. The new downstream six-import loader check also passes after publication.

```sh
python3 -B -m llm_experiments.review_consolidation verify
```

Remaining manual acceptance is described in [NATIVE_MASTER_CHECK.md](NATIVE_MASTER_CHECK.md).
Use disposable copies of each extended master for warning-free opening,
recalculation, filtering, protection/dropdown/navigation checks and save/reopen.
The completed native human acceptance does not substitute for this check of the
newly extended masters. Do not overwrite the published baseline during testing.

After native-master acceptance, adjudication still requires an approved scientific
policy. Independent assessments must not be replaced by a majority vote or by
assuming human ground truth. The study-level limitation remains: LLM assistance
was used during parts of human evaluation, and affected individual assessments
are unknown. No attribution or scientific conclusion is inferred.
