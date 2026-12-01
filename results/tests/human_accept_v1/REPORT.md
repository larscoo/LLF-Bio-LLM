# Native Excel human import acceptance — 2026-12-01

**Result: NOT PASSED — native trusted-import acceptance is blocked.**
Researcher-reported native layout/functionality and save/close/reopen testing are
recorded as accepted by the researcher. Independent trusted-import verification
does not accept the submitted file. No scientific adjudication or study metrics
were performed.

## Manually edited workbook: preserved unchanged

Source:
`results/tests/human_native_v2/Human_Review_Synthetic_Completed.xlsm`

SHA256:
`a30bc61c9495febc4a574028301a45d0312b6625c5d65a3f1fac5bff9582841c`

The existing synthetic mapping, manifest, issued workbook, reference companion,
layout 2.0 and every pinned implementation file authenticate successfully. The
original source and private metadata were not modified. Trusted-import attempts
and controls use a separate copy at `checks/private/`. There is no real mapping,
actual candidate explanation, actual scientific judge input, final human workbook,
master modification or inferred manual assessment in this work.

## Native integrity findings

- Six worksheet names/order/states, all stored formulas, immutable questions,
  explanations, response/criterion IDs, descriptions, applicability and fixed
  reviewer assignments agree with issuance. All non-editable cell comparisons
  pass. OOXML worksheet-order/error-cache checks pass on six sheets.
- VBA is present and both binaries are 67,584 bytes, but the exact bytes differ:
  issued SHA256
  `da4d5771e4d329cc75023a115eefd90a43ed853d4d3777fb25ef350e5f5a6fe8`;
  submitted SHA256
  `4abf4a31ba26c9c4ae0691cf1c7e0b0cb6b7de1334541d0bc509d4a58c1ff79d`.
  The unchanged pinned importer rejects with **Human workbook VBA changed**.
  Binary inequality does not establish whether VBA source changed. The cause and
  source equivalence are not independently established; no semantic-equivalence
  exception, source-hash patch, VBA replacement or compatibility bypass was used.
- Dropdowns differ functionally on **Kriterienbewertung A!G5:G7** (VC-T1,
  VC-T2, VC-T3). Issuance allows `Correct,Incorrect,Not applicable`; the submitted
  file offers the RE list, additionally allowing Mostly correct, Mostly incorrect
  and Missing. These are invalid VC statuses. The cause is unverified; no claim
  is made about which user or Excel operation changed them.
- Those same three cells also carry the RE conditional-format rules. Existing
  shared Correct/Incorrect/Not applicable styles are preserved, while extra
  mostly/missing rules were added. Extra shared formatting alone is not called a
  scientific error; the expanded **VC dropdown** is the substantive difference.
  Effective conditional rules elsewhere agree with issuance.
- Other dropdowns agree after comparing actual per-cell conditions and ignoring
  only native revision UID metadata. Native merging/reordering of equivalent
  sqref groups and differential-style renumbering do not by themselves count as
  lost functionality. Exact raw definitions and functional differences remain
  distinguishable in the staging evidence. No extension-based CF rules occur.

No source workbook was repaired or normalized. Restoring the three dropdowns in
a new researcher-approved copy and resolving the VBA integrity policy remain
separate corrective steps; neither was performed on the manual file.

## Manual entry coverage and scientific validation

| Measure | Count | Interpretation |
|---|---:|---|
| Expected synthetic responses | 57 | Unique response IDs; zero duplicate IDs |
| Fully rated responses | 5 | Every criterion has a status; does not imply scientifically complete |
| Partly rated responses | 1 | Three entered statuses, remaining statuses blank |
| Unassessed responses | 51 | No criterion G:K data or task note entered |
| Scientifically complete / valid incomplete | 0 / 0 | Required supporting fields are missing |
| Scientifically invalid if the row contract is applied | 57 | Staging-only validation, including unassessed records; not imported reviews |
| Raw criterion rows preserved | 378 | All 57 response/criterion associations retained |
| Entered criterion ratings | 33 | 28 Correct, 2 Mostly correct, 1 Mostly incorrect, 1 Missing, 1 Incorrect |
| Justifications / quotations / checked indicators | 0 / 0 / 0 | No values supplied; none invented |
| Criterion reviewer notes | 1 | Preserved verbatim in the staging records |
| Native trusted-imported reviews / criterion rows | 0 / 0 | Integrity gate rejects before creating import output or a receipt |

The 57-invalid count overlaps the entry-state categories; it is not an additional
57 responses. No manual Not applicable ratings or explicitly documented valid
unresolved assessments occur. A blank field without the required justification
and checked/incomplete indicator is not silently converted into a valid
unresolved assessment. Proper Not applicable and unresolved handling is tested
separately below.

All 57 native cached F classifications agree with independent deterministic
Rubric v2.0 **rating-only** aggregation: the five fully rated responses display
correct, mostly correct, mostly incorrect, incorrect and incorrect; the partial
and unassessed responses display no status. This verifies calculation consistency,
not scientific validity, finalization or successful trusted import. Cached values
were read from the submitted file, not overwritten or recalculated in place.

`native_v2/staging_report.json` is the final read-only diagnostic report;
`native_v2/partial_records.jsonl` retains every raw criterion field and task note.
The earlier `native/` staging output is preserved as an initial conservative
comparison: it also counted native revision UIDs as differences. `native_v2`
distinguishes those metadata changes from the actual G5:G7 rule change. Neither
staging directory contains trusted reviews, import receipts or unblinded output.

## Trusted import and explicitly separate programmatic controls

Exact results: `checks/acceptance_results.json`.

| Check | Result |
|---|---|
| Manual file without explicit finalization | Rejected before import |
| Manual file with finalization assertion | Rejected by unchanged VBA integrity check; no output/ledger created |
| Unblinding without explicit authorization | Rejected |
| Programmatic complete synthetic control | 57 valid and complete, 378 criteria, zero invalid/missing/duplicate; includes 15 Not applicable ratings |
| Programmatic explicit unresolved control | 56 complete, 1 valid incomplete, zero invalid; no status and null binary label preserved |
| Programmatic incomplete/blank control | Validation archive retains 57 invalid records and zero valid records; authorized unblinding rejects technical validation errors |
| Repeat complete assessment snapshot | Duplicate-import protection rejects it, including a fresh output destination |
| Explicit authorized programmatic unblinding | 57 fake response identities restored through the original synthetic mapping; all criterion fields/notes preserved exactly |

The programmatic control source is the immutable **issued** workbook, never a
completed or repaired version of the manual file. Control ratings and notes are
explicitly marked programmatic, synthetic and independent of manual entries.
They do not prove successful native round-trip import. Their valid incomplete
review is a deliberate unresolved fixture, not completion of the manual blanks.

The existing importer's `finalization_confirmed` records an operator assertion.
For structurally sound files it can archive invalid/unassessed records with a
validation report rather than throw. That archive is not acceptance of missing
ratings: invalid records are excluded from valid reviews and block unblinding.
This behavior was preserved and documented instead of weakened or mislabeled.

## Incremental 10%-to-15% extension

Implemented additively in `llm_experiments/human_extension.py`. Existing pinned
importer, workbook generator, scientific validator, rubric, prompt and schemas
were **not changed in this acceptance task**, so the supplied layout-2 metadata
continues to authenticate. New extension provenance pins the separate utility.

The synthetic positive control creates an initial 38-response/251-criterion
package, completes/imports it programmatically, then issues **only 19 new
responses/127 criteria** in a neutral second batch. Existing workbooks, ratings,
notes, IDs and row assignments remain byte-identical. All previously issued
responses are excluded even if unfinished, so old work continues in its original
workbook rather than being requested again.

Other tests verify targeted-overlap deduplication (39 previous/18 new when one
later-sample response was already targeted), duplicate-issuance protection,
registered zero-new-response checks, unchanged sample/source/identity checks,
the six-import production gate and explicit authorization before combination.
No extra overlap reviewer is activated. The existing isolated overlap workflow
remains separate; the extension combiner requires primary imports.

Authorized synthetic combination keeps separate populations:

- `checks/combined/validation_10_percent.jsonl`: **38 initial responses**.
- `checks/combined/validation_15_percent.jsonl`: **57 nested responses**.
- `checks/combined/targeted_population.jsonl`: **0 in this sample-only control**.
- `checks/combined/matched_assessments.jsonl`: **57 unique assessments**, with
  explicit private analysis flags for both predefined sample memberships.

Public supplements/reference resources contain no candidate identities, sample
membership, selection reasons or judge scores. Private mappings and append-only
issuance receipts preserve the chain. No actual study extension was performed.

Researcher decisions are recorded in `docs/human_review.md`: initial predefined
10%/38, conditional nested 15%/57 depending on time and disagreement workload,
overlap disabled by default, disagreement selection policy pending. The workflow
records the conditional rationale and preserves the original 10% analysis
population. It documents that extension is not an independent replication and
that operational selection/completion effects and targeted populations must be
reported separately. No scientific metric was calculated.

## Automated checks and preservation

Run:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tests.test_human_review tests.test_human_extension -v
```

Result: **43 tests passed** (35 existing human-review tests and 8 new staging/
extension tests). The saved output is `human_tests.txt`. No real main judge
assessments were accessed or used as acceptance inputs. This scoped test run
does not claim a new full-repository regression result.

Preservation hashes for all supplied human test artifacts, pinned code, original
template/rubric/prompt and schemas are in `preservation.json`. No protected bytes
changed. The manual source's hash matches before/after. New names/paths are
Windows-compatible and below the 150-character repository-relative target;
keep checkout paths short on Windows. `git diff --check` passes.

Reproduce read-only staging with a fresh destination:

```sh
python3 -B -m llm_experiments.human_acceptance \
  --private results/tests/human_native_v2/synthetic_private \
  --workbook results/tests/human_native_v2/Human_Review_Synthetic_Completed.xlsm \
  --output /NEW/SYNTHETIC/STAGING
```

Reproduce the isolated synthetic import/extension controls with a fresh output:

```sh
python3 -B results/tests/human_accept_v1/run_acceptance.py \
  --output results/tests/human_accept_v2
```

Production extension/import/unblinding commands and the updated study decisions
are in `docs/human_review.md`. No production command was run here.

## Remaining blockers and conclusion

1. Resolve and independently verify the native VBA difference under an approved
   integrity/compatibility approach. The existing byte-exact gate cannot accept
   this workbook, and no equivalence exception has been authorized or applied.
2. Restore correct VC-only dropdowns in a new disposable researcher-reviewed copy
   and reverify them after the native save/reopen cycle. Extra shared CF coverage
   alone does not justify changing scientific scoring.
3. For a successful **manually entered** import, supply the required supporting
   fields for the intended manual test responses and document legitimate
   unresolved assessments. Leave unassessed responses unassessed; do not fabricate
   content to make the whole workbook complete.

Incremental extension and the synthetic trusted-import/unblinding positive
controls pass. **The infrastructure has not yet passed native Excel import
acceptance and is not ready for final generation solely upon completion of all
six judge imports.** Native integrity must first be resolved; the disagreement
policy and final reviewer assignments also remain required research decisions.
