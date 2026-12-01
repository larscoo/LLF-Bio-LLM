# Human review infrastructure implementation report

## 2026-12-01 template fidelity refinement

The initial implementation report below is retained as historical context.
Current workbook layout 2.0 restores criterion A:K and the original role-based
main layout, removes technical JSON/flag columns, publishes a readable blinded
scientific reference companion, and adapts trusted import through explicit
plain-text notes. The revised disposable test is
`results/tests/human_native_v2/Human_Review_Synthetic.xlsm` (57 synthetic responses,
378 unscored criteria). Its `REFINEMENT_REPORT.md` contains the six-sheet audit,
field migration, native acceptance requirements and current test results.
The original template, previous synthetic package and actual scientific artifacts
remain unchanged. Existing pinned layout-1 assessments are not silently migrated.
No final human distribution or actual mapping was generated.

## Original implementation record

Stage 1 is implemented. No final human workbook, actual response mapping,
overlapping sample, scientific adjudication or final study metric was generated.
All generated human workbooks/mappings used wholly synthetic candidate responses
in isolated temporary directories. Existing eligibility/sample manifests and
input lengths were inspected read-only.

## Files

| File | Purpose |
|---|---|
| `llm_experiments/human_review.py` | Six-import gate, frozen sample verification, selection report, deduplicated selection, opaque response IDs, private provenance, finalized human import, explicitly authorized unblinding and keyed Excel handoff |
| `llm_experiments/human_workbook.py` | Native template inspection and surgical macro-preserving blinded XLSM generation; input integrity validation |
| `llm_experiments/human_metrics.py` | Explicit population filtering, matched judge/human and human/human pairs, kappa/confusion/F1 primitives, existing CAEER helper reuse |
| `llm_experiments/schemas/human_review_mapping.v1.json` | Private association contract, including both frozen sample memberships and assessment locations |
| `llm_experiments/schemas/human_review_manifest.v1.json` | Private decisions, randomization, source/code integrity and assignment contract |
| `tests/test_human_review.py` | Synthetic fixtures and 29 automated tests |
| `docs/human_review.md` | Workflow, field contract, exact commands, limitations and native acceptance requirements |
| `.gitignore` | Exclude default generated human identity/key directory and human workbooks from accidental commits |
| `docs/human_review_implementation.md` | This report |

The existing scientific rubric, prompt, solvers, datasets, master workbooks,
issued judge packages and returned assessments were not modified. Byte checks
against the pre-implementation inventory found only the intentional `.gitignore`
edit among existing files. New paths use Windows-compatible short names.

## Tests and verification

Executed:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Result: **307 tests executed; 297 passed, 2 failures and 8 errors; no skips. All
29 new human-review tests passed.** The ten unsuccessful tests are existing
artifact-integrity tests; their underlying original files were unchanged during
implementation:

- Seven errors depend on missing issued Judge A package files/tools at the frozen
  manifest paths. They affect the existing eligibility, standalone and smoke
  distribution tests.
- One existing final smoke audit reports a missing/inconsistent raw batch/receipt.
- Two existing final smoke audits fail archived inventory/protected-source checks.

These are not silently repaired or bypassed. All six main trusted imports remain
a strict final-generation prerequisite. The new gate also has a positive
704-record synthetic test, with negative receipt, duplicate-package and
configuration checks. Sample tests independently verify the real immutable
10%/15% eligible workloads of **38 and 57** without generating actual mappings.

Synthetic workbook checks cover:

- Source question/explanation preservation, including Unicode, CRLF and literal
  leading `=` text; no inferred assessments.
- Unique mixed-model response IDs, multiple responses per original task and
  private source/model/reason exclusion from every stored workbook part.
- Untouched VBA/style/theme bytes, all six native sheet/code names, current
  dimension-specific dropdowns, expanded formatting, formulas and navigation.
- Both private schemas, mapping reassignment and per-criterion master row binding.
- Exact submitted workbook archival, semantic duplicate-import protection even
  after ZIP repacking, provenance tampering rejection, missing/invalid assessments,
  explicit unresolved applicability/ratings, manual notes/errors/calculations.
- Separately authorized unblinding, preserved independent assessments, distinct
  validation/targeted populations and isolated optional overlap imports.
- Synthetic binary/ordinal paired analysis, undefined denominators, weighted kappa
  and matched CAEER behavior; no study outcome optimization.

The latest synthetic workbook contains 38 synthetic responses and 251 criterion
rows. Artifact Tool previews were used for layout inspection; the six worksheet
parts passed the worksheet-order and formula-error-cache checker. The maximum
UTF-16 cell lengths across all 352 existing eligible inputs were inspected
read-only: question 763, explanation 1,113, input JSON 120 and projected reference
JSON 3,793, all below Excel's 32,767 limit. Generation refuses lossy cell text.

## Workbook decisions and limitations

VBA source inspection established named dependencies on both original reviewer
sheets and the A/B task keys. Retain the original six-sheet structure instead of
renaming/removing sheets. Only A receives primary human assessments; B is empty.
The criteria-sync button is disarmed in generated copies because its A:K-only
snapshot cannot safely preserve the added human fields after reordering. VBA
bytes are retained. Filters, frozen IDs, criterion links and progress formulas
provide the human workflow. Do not sort/move immutable rows or invoke the old
regeneration macro manually.

Candidate-identifying metadata, source run/path metadata, separate candidate answer/correctness,
judge assessments, sample memberships and selection reasons are absent from the
reviewer artifact. Original self-identification and recognition cues in the
scientific text remain verbatim. Static template-wide VBA environment metadata
is retained with the macro binary. Self-blinding is organizational, not an access
control boundary; keep private files and source runs with a separate custodian
where stronger isolation is required.

Optional overlap is disabled. Its explicit configuration requires predefined
responses, an isolated secondary workbook and secondary reviewers without a
shared-primary-workbook role. Reusing primary reviewers for overlap would need a
separately designed staged/access-restricted distribution; this implementation
refuses that potentially unblinded configuration. Default non-overlapping reviews
cannot estimate human-human inter-rater reliability.

Native Microsoft Excel verification was **not performed**. Before researcher
distribution, use a disposable synthetic copy to verify opening without recovery,
calculation updates, filtering, links, dropdowns, visual statuses, macro retention,
shared editing, and save/reopen. Programmatic XML checks or rendering alone do not
establish native compatibility.

## Remaining decisions and readiness

Researchers must complete/authenticate all six main judge imports, explicitly
choose 10% or 15%, approve the disagreement scope, confirm category-to-human
assignments, and decide whether to activate the constrained overlap extension.
Repair of the previously identified main/smoke artifact issues remains separate
from this task. Finalization and unblinding are distinct explicit authorizations.

Exact selection-report, final-generation, import and unblinding commands are in
`docs/human_review.md`. There is no automatic master writer. Unblinded exports
preserve candidate-aware row bindings and require an approved empty destination
in a disposable native Excel copy, followed by integrity/save/reopen checks.

**The infrastructure is implemented and synthetic-test ready for final human
workbook generation once the six trusted main imports and required researcher
decisions are complete. It is not authorization to generate now, and native Excel
acceptance remains required before distribution.**
