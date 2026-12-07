# Final native acceptance and experimental data freeze

Date: 2026-12-07.

**EXPERIMENTAL DATA FREEZE COMPLETE — READY FOR SCIENTIFIC ANALYSIS**

All three actual native-saved adjudicated masters passed programmatic revalidation
and were published at the authenticated model-specific paths. Scientific analysis
has **not** started; it remains gated on the researcher's approved statistical
analysis plan. No performance metrics or model comparisons were calculated.

## Native acceptance and final reconciliation

The researcher confirmed successful opening, inspection, recalculation, saving,
closing and reopening of all three final XLSM files without repair warnings, and
confirmed that no scientific assessment was edited. That native-session behavior
is researcher-confirmed evidence, not an independently observed Excel session.
The exact request is archived under `evidence/request.txt`.

Independent checks used the existing unchanged native verifier on each **actual**
`*_Native.xlsm`, not a regenerated workbook. Receipts: `native_01.json`,
`native_02.json`, `native_03.json`. They verify exact scientific inputs and
independent/final classification caches, expanded shared-formula equivalence,
all nine sheet identities/code names/visibility/targets, A–U, styles, controls,
XML/namespace integrity, unique ordered cells and strict VBA logical equivalence.
Native Excel's permissible relationship/style/CFB serialization is distinguished
from scientific or executable changes. VBA was neither edited nor executed here.

| Model | Native behavior (researcher) | Independent saved-copy checks | Publication |
|---|---|---|---|
| GPT-OSS-120B | Passed | Passed | Exact accepted bytes |
| Qwen3.5-122B | Passed | Passed | Exact accepted bytes |
| Qwen3.5-9B | Passed | Passed | Exact accepted bytes |

| Reconciliation | Verified count |
|---|---:|
| Original responses | 420 |
| Eligible / excluded | 352 / 68 |
| Independent judge reviews / criteria | 704 / 4,580 |
| Independent human reviews / criteria | 75 / 542 |
| Authorized human applicability corrections preserved | 9 |
| Final classifications | 352 |
| Human-derived / exact ordinal judge consensus | 75 / 277 |
| Unresolved / missing / invalid / duplicate records | 0 |
| Excluded responses receiving a final classification | 0 |

The final policy was recomputed from currently validated independent inputs.
Every native Excel final cache matches its deterministic result and the existing
adjudicated export. Independent criterion status, justification, quotation,
checked indicator, reviewer note/assignment, manual flag and additional-error
provenance remain preserved. The nine authorized corrections were checked against
accepted human records and the actual native criterion cells. No review import,
unblinding, scientific reassessment or synthetic consensus criteria were created.
See `reconciliation.json`.

## Authoritative masters and SHA-256

- **GPT-OSS-120B**
  - Path: `results/runs/gpt-oss-120b/full/prompt2/Review_gptoss-120_Rubric_v2.0.xlsm`
  - SHA-256: `8c7366c06b223e3d40a2346f4e2ff788dda92ed56a2e8a65bfb900c00c9c343b`
- **Qwen3.5-122B**
  - Path: `results/runs/qwen3.5-122b/full/Review_qwen35-122b_Rubric_v2.0.xlsm`
  - SHA-256: `36833e377a5e4071f3c26e7ee442eb08b1359f8c0cf5a7b629ddad6ec4640bf3`
- **Qwen3.5-9B**
  - Path: `results/runs/qwen3.5-9b/full/prompt2/Review_qwen35-9b_Rubric_v2.0.xlsm`
  - SHA-256: `ad03d8813962f5bf300b85fbddc3e4f682c9856080788fc2b13cf18052c07148`

Publication preserved the exact accepted file bytes, with no workbook regeneration.
Immediately preceding masters are archived byte-for-byte under
`results/reports/freeze_v1/previous/01.xlsm`, `02.xlsm`, `03.xlsm`. Earlier frozen
originals, pilots, staged versions and all old backups remain unchanged.
The received final native copies are archived under `evidence/candidate_01.xlsm`,
`candidate_02.xlsm`, `candidate_03.xlsm`; the submitted originals remain untouched.

The new publication registry is
`results/reviews/consolidated/freeze_v1/workbooks.v1.json`. It binds the predecessor
registry, prior/new bytes, actual native receipts and researcher authorization.
The previous `results/reviews/consolidated/v1/workbooks.v1.json` remains unchanged.
Read-only repeat publication was verified. Later file/evidence changes cause
refusal instead of overwriting researcher work.

Only the existing publication/source-resolution code was extended to recognize
this explicit successor and preserve access to the **exact original frozen**
master through its old backup. No additional pipeline component, worksheet,
column, dashboard or scientific rule was introduced. Five synthetic lineage
regressions cover exact-byte publication, original provenance, repeat refusal,
receipt/authority/predecessor tampering and changed frozen inputs.

## Frozen data authority

- Final baseline manifest:
  `results/reviews/consolidated/freeze_v1/dataset.v1.json`.
- Detached checksum:
  `results/reviews/consolidated/freeze_v1/dataset.v1.sha256`.
- Immutable independent pre-adjudication exports:
  `results/reviews/consolidated/v1/analysis/` (original manifests/JSONL/TSV).
- Authoritative adjudicated exports:
  `results/reviews/consolidated/adjudicated_v2/` (JSONL, TSV, manifest/provenance).

The baseline contains references and SHA-256 bindings, not duplicate scientific
datasets. It covers frozen Rubric v2.0/template/prompt/reference evidence; original
response/task records and eligibility; all six judge imports and receipts; the
accepted human import and reassociation; 10%/nested 15%/targeted selection and
private mappings; Human Assessment Contract v1.1; the nine authorized corrections;
independent/adjudicated exports; authorized policy and implementation; final
native masters and technical acceptance evidence. Private bindings are research
records, not reviewer-facing distribution files.

Original pre-adjudication and initial staged manifests keep their historical
code/path/status bindings. Explicit historical resolution entries identify their
preserved code/report/master bytes where authorized later publication or a
current-status documentation update changed an active path. No old manifest,
scientific export, assessment, ledger receipt or checksum was silently rewritten.
The earlier adjudicated-export creation-time pending-native status is historical;
this new final baseline supplies the accepted current status.

The manifest, detached checksum, publication registry, accepted-byte archives and
published masters are read-only where newly established here. Immutability means
versioned, hash-pinned and read-only baseline files with detectable changes; it is
not a claim of hardware WORM storage. Any later authorized change requires a new
baseline version, never alteration of this freeze.

## Tests and implementation freeze

- **37 targeted tests passed**, zero failures/errors.
- **409 full regression tests passed**, zero failures/errors, after publication.
- Existing actual native-save checks and canonical-source reconciliation passed
  for all three. All original aggregation/adjudication/eligibility rules remain.
- The earlier isolated spreadsheet check of all 420 final formulas and 86 policy
  cases remains preserved; actual final native caches are now additionally
  verified. Full OOXML XSD certification and independent observation of native
  Excel sessions are not claimed.
- Scientific implementation and relevant tests/configuration are hash-bound in
  the final baseline. Further implementation work must use a new version.

Read-only verification from the repository root:

```sh
python3 -m llm_experiments.review_consolidation verify
```

This verifies published bytes/backups/receipt ancestry and every final-baseline
binding. Detailed commands and logs are in `tests.json`, `targeted_tests.log` and
`full_tests.log`. Final source-preservation and path checks are in
`preservation.json` and `paths.json`.

## Remaining methodological limitations

The automated response-level policy was authorized **after independent judge and
human assessments and before scientific performance analysis**. Human precedence
and exact ordinal consensus are preserved; binary agreement is insufficient.
Consensus-derived final labels are not independently human-verified ground truth
and must not serve as an independent human reference for judge validity.
Judge–judge/judge–human analysis must use original independent assessments.

The 38-response representative validation population remains separate from targeted
human selection. The optional nested 15% extension remains inactive. Previously
documented LLM assistance during parts of human evaluation remains a limitation;
which individual ratings were influenced is unknown. Existing distinctions among
researcher-confirmed/screenshot/independently verified LLM execution evidence are
preserved; end-to-end session observation is not newly claimed.

No CAEER, Strict CAEER, agreement metric, classification-performance distribution,
model comparison or scientific conclusion was calculated. There is **no remaining
technical blocker**; scientific analysis waits for the approved statistical plan.
