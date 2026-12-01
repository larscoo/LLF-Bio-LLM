# Human review template fidelity refinement — 2026-12-01

The revised disposable workbook is
`results/tests/human_native_v2/Human_Review_Synthetic.xlsm`.
Distribute its matching **Human_Review_Synthetic_References.html** alongside it.
All 57 responses, 21 tasks, three candidate identities and 378 criterion rows are
synthetic. All ratings in the delivered workbook remain blank. All seven task
categories and multiple responses per task are represented. No actual candidate
explanations, actual judge assessments, final human distribution or real private
mapping was generated.

The authoritative `docs/Review_Template_Rubric_v2_0_Macro.xlsm` and previous
`results/tests/human_native_v1/` package are preserved byte-for-byte. The new
package uses the existing generator's synthetic fixture seam, not the production
selection/final-generation gate. Test sample settings are not study decisions.

## Direct six-sheet comparison

The audit compares the actual template, previous synthetic workbook and revised
workbook. `fidelity_audit.json` contains all headers, dimensions, exact column
definitions, row-height groups, panes, formula texts/attributes, dropdown ranges,
conditional-format rules/priorities, links, sheet states/code names, layout
components and ZIP-part hashes. It also inspects extension-based CF rules: none
are present in any of these three workbooks. The table consolidates repeated
data rows; individual audit entries provide exact definitions.

| Worksheet | Authoritative template | Previous synthetic file | Revised synthetic file and justified differences |
|---|---|---|---|
| Übersicht | A:J, 12 rows, 25 formulas, original blue A:B summary plus two-reviewer comparison/kappa area | A:B, 4 rows, 3 progress formulas | A:B, original 12-row layout/styles/heights and column definitions retained; 11 live formulas. Original task/classification counts retained and redirected to the human aggregate. Answer-dependent metrics replaced by checked/open criteria and reviewed-response counts. B-comparison/kappa area omitted because B is empty and candidate answer correctness is unavailable while blinded. Original A2 pane retained. |
| Kriterienbewertung A | A:K, 46 example criterion rows; 3 validations, 89 CF groups; D2 pane | A:P, 378 rows; five added technical/assignment columns, 6 validations, C2 pane | A:K, 378 unscored rows. Exactly original headers/order except B Task-ID → Review-ID. Exact original column widths, styles and per-criterion row layouts retained. D2 pane restored; category filter covers A1:K379; B IDs link back to responses. Three original-purpose dropdown groups (RE, VC, checked); current status rules consolidated into 9 CF groups covering every populated criterion. |
| Kriterienbewertung B | A:K, 46 example criterion rows; original widths and D2 pane | A:P with header only | A:K with header only. Same original widths, header styles and D2 pane, B renamed Review-ID. No assignments/scores, dropdowns or CF on nonexistent assessment rows. Retained solely for existing VBA dependencies. Independent optional overlap remains a separate issued workbook, not this sheet. |
| Aufgaben & Antworten | A:O, 275 stored rows (including formatted blanks); A:E task fields, answer correctness F, A reviewer G:I, B J:L, agreement M, confirmed N, model O; 21 formulas; 5 validation groups; E4 pane | A:O, 57 responses; original task ID and raw input/reference/applicability/conventions/error JSON; added progress and criterion-link roles; 171 formulas; C2 pane | A:I, 57 responses; A:E original roles restored (B is opaque Review-ID; C difficulty blank when unavailable); F:I detailed below. Original widths/styles follow retained column roles. One unchanged template aggregation formula per response (57), moved G→F; workflow dropdown G; four exact aggregate-color rules extended to F2:F58. Filter A1:I58; B IDs link to criteria. E2 freezes the header/A:D without pinning two arbitrary responses as E4 would. Heights fit question/explanation text. Separate answers, correctness, identities, original task IDs, B fields, agreement and confirmed/adjudicated labels are absent. |
| Methodik | A:B, 29 rows, original widths, styles and A19 pane | A:B, 430 rows, including full machine-oriented prompt/instructions | A:B, 39 rows. Every original cell is preserved verbatim; original styles/widths/A19 pane retained. Ten concise human workflow notes appended. The source Scientific Evaluation Prompt remains unchanged and hash-bound externally; it is no longer appended as hundreds of worksheet rows. Scientific criteria and original methodology remain available; full scientific reference evidence is public in the blinded companion. |
| _Kriterien_Vorlage | A:K, 46 definitions; 3 validations, 14 CF groups; inherited default/narrow widths; no pane | A:K, 46 definitions but 6 validation groups, including technical L:N ranges | A:K, 46 definitions, original columns/widths/styles and no pane. Three appropriate dropdown groups, 9 current-status CF groups; technical out-of-sheet validations removed. No task/model/response assignments or scores. Original visibility retained. |

All six original sheet names, order, code names and visibility are unchanged.
The authoritative file currently marks **all six visible**, including
`_Kriterien_Vorlage`; no sheet was hidden by this refinement. Its narrow inherited
helper layout remains a template limitation, not the primary assessment view.

## Main columns and remaining additions

| Revised column | Header | Template origin / reason |
|---|---|---|
| A | Aufgabentyp | Original A, unchanged |
| B | Review-ID | Original B identifier replaced by unique response-level pseudonym |
| C | Schwierigkeit | Original C, unchanged role; no difficulty invented |
| D | Aufgabenstellung | Original D, verbatim question |
| E | Erklärung (Original) | Original E, verbatim public explanation |
| F | Bewertung Erklärung (A) | Original G classification formula and width/style |
| G | Review-Status (A) | Original H workflow dropdown, width/style |
| H | Human Reviewer | Original I responsible-reviewer role, width/style; fixed category assignment, not a new redundant column |
| I | Reviewer-Notiz | **Only added semantic field relative to the original main sheet**. Optional plain-text task-level notes/errors/checks; reuses original N position's style/width after removing unneeded fields. Needed to preserve additional errors and independent checks without JSON. |

There are **zero added criterion-sheet columns**. Criterion G:K remains the
original status, justification/check, exact quotation, checked indicator and note.
No technical columns have merely been hidden or moved to another workbook tab.

## Removed technical information and its replacement

| Former field | Current home / representation |
|---|---|
| Original task ID | Existing private response mapping and scientific snapshot only; public workbook/reference identifier is Review-ID |
| Input JSON, scientific reference JSON, conventions JSON | Public readable `Human_Review_Synthetic_References.html`, grouped by Review-ID; complete nested scientific content rendered as labels/lists, not JSON. Projected scientific fields exclude private solver/source provenance. |
| Task applicability JSON / criterion L | Frozen scientific snapshot used by trusted import; every Boolean shown in the public readable reference, so scientific access needs no private identity mapping |
| VC claim applicability / criterion M | Deterministic external representation of explicit criterion rating and frozen task applicability: resolved applicable VC → present; applicable Not applicable → absent; task-inapplicable → not_task_applicable; unresolved → unresolved. No prose/science classifier is used. |
| Criterion manual flag/reasons N:O | Existing criterion K note accepts readable labels such as `Manual review: rubric conflict; reference conflict`; `Applicability: unresolved` explicitly records applicability uncertainty. Existing status/checked fields encode unresolved assessments. Original notes are preserved verbatim. Unknown declared labels fail validation. |
| Additional errors/checks JSON | Main I plain-text notes with optional labelled Additional error/Evidence/Independent verification or Calculation/Tool/Input/Result blocks. External adapter supplies existing schema 2.1 arrays, preserving the complete task note. Malformed blocks are retained as invalid input, not discarded. Ordinary prose is never automatically called an error. |
| Redundant per-response progress and technical state | Original Geprüft? column J and main Review-Status, plus original overview count rows; no extra progress column |
| Duplicate criterion Human Reviewer column | Fixed reviewer only in main H; assignment and provenance remain in existing private mapping/manifest |
| Extra criterion-link column | Internal links on the existing Review-ID cells in both directions |

The public scientific reference is deliberately separate from identifying
metadata. Its hash, matching issued copy and coverage are recorded in the
private manifest. The private mapping still carries model/run/response identity,
sample/disagreement reasons, reviewer assignments and original master-row
associations. Structured scientific snapshots and judge records remain in the
existing external infrastructure. Reviewers receive only the workbook and
matching readable reference, never the containing directory/private files.

The adapter changes representation only: explicit null/unchecked unresolved
assessments stay incomplete; required RE-Incorrect flags are generated from the
explicit rating; additional errors remain manual-review flags and do not alter
the shared rubric aggregation. No status, rubric wording, reference, selection
policy, scientific prompt or aggregation rule was changed.

## Preserved native features and deliberate adaptations

- VBA, styles and theme are byte-identical to the authoritative template.
  Named ranges, worksheet dependencies, print settings, original layout
  components and drawing anchors are retained. The pre-existing safeguard keeps
  the criteria-sync button disarmed and relabelled; even with A:K restored,
  regeneration could reassign/reorder fixed responses or populate B. Do not run
  it manually. The original P1 drawing position is retained.
- Shared strings are converted to inline strings and the old pool cleared, so
  removed examples/identifying fields cannot remain as hidden ZIP text. Original
  questions/explanations, including Unicode, literal leading equals signs and
  CRLF, remain lossless text. No ratings are fabricated.
- Cached formula results and stale calcChain are removed. Automatic calculation
  is requested for the new copy. Removed calcChain relationships/content-type
  references are cleaned up. The source LET aggregation is copied exactly with
  row translations, including its existing blank-first precedence.
- Response-specific document metadata and stale revision/source-location data
  are removed from the new workbook. Static template-wide VBA metadata remains;
  no macro binary is rewritten. Workbook opens on the response sheet.
- Formula, input, assignment, ID/criterion and row-reassignment checks remain
  strict at import. Finalization and unblinding remain separate authorizations;
  duplicate-import protection, isolated overlap and analysis populations remain.

The private JSON schema stays 1.0 with an explicit **workbook_layout_version 2.0**.
Historical layout-1 artifacts are not relabelled or rewritten. Their original
pinned implementation is required for import; current code refuses silent layout
migration. New fixtures use fresh manifests/code hashes. No actual human
assessments have been migrated.

## Tests and native acceptance

- **35/35 human-review tests pass**: existing selection, pseudonyms, blinding,
  mapping integrity, trusted import, explicit unblinding, isolated overlap,
  population separation, aggregation, notes/errors, unresolved assessments and
  duplicates; plus exact template column/width/pane/formula checks and the public
  reference/notes adapter tests.
- The delivered package's separate temporary positive control imported **57/57
  complete synthetic responses**, zero invalid/missing/duplicate. The delivered
  workbook remains unscored and its import ledger unused.
- **Full regression: 321 tests, 318 pass, two failures and one error.** Two are
  the unchanged historical smoke evidence issues (raw batch/receipt mismatch;
  archived inventory/snapshot mismatch). The third is
  `test_preserved_sources_unchanged_and_no_reviews_generated`: it assumes issued
  output folders are empty, while Judge B candidate_03 outputs appeared during
  this task. No B outputs were generated, read as assessment inputs, modified or
  removed here; the failure is not a human-workbook validation failure. Full
  logs are `regression.txt`; human tests are `human_tests.txt`.
- OOXML worksheet-order/error-cache check passes on all six sheets. Source
  preservation and Windows-compatible new path checks are in `preservation.json`.
  `fidelity_audit.json` records the exact native-component comparison.
- All six rendered worksheet views were inspected. A separate Artifact Tool
  calculation check passed six aggregate cases (Correct, Mostly correct,
  Mostly incorrect, Missing, Incorrect, blank) and live progress changes;
  `formula_check.json` records expected/observed results. No render/export engine
  was used to round-trip the macro-enabled deliverable.

Native Microsoft Excel verification of **this revised file** remains required:
opening without repair; dropdown/color interaction; Review-ID links; filtering;
calculation/progress after edits; VBA retention and disabled regeneration;
shared editing in the intended environment; saving/closing/reopening; and trusted
import of the native-saved synthetic working copy. See `MANUAL_ACCEPTANCE.md` for
exact checks, plain-text examples and commands. No native compatibility or
coauthoring claim follows merely from successful XML checks/rendering.

## Implementation files

Modified: `llm_experiments/human_workbook.py`, `llm_experiments/human_review.py`,
`llm_experiments/schemas/human_review_manifest.v1.json`,
`tests/test_human_review.py`, `docs/human_review.md`, and the dated addendum in
`docs/human_review_implementation.md`.
Added: `llm_experiments/human_notes.py` and this disposable synthetic test package.
No authoritative templates, frozen judge packages/instructions, rubric catalogs,
scientific prompts, existing workbooks or experiment results were changed.

Reproduce the package with the existing synthetic fixture generator into a
fresh directory; exact command and native import instructions are in the manual
acceptance checklist. `audit_fidelity.py` is read-only and prints the detailed
comparison without changing either workbook.
