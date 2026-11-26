# Rubric v2.0: anonymous judge preparation

For the final study, use [standalone scientific review infrastructure](standalone_judge_review.md),
the unchanged authoritative Scientific Evaluation Prompt, and review schema 2.1.
The workflow below is preserved as historical draft infrastructure. Its earlier
prompt and completion-only contract are not the final study's review contract.
Historical preparation artifacts are not relabelled. Later native master workbook
recreation intentionally populated F/O; this older draft's blank-column policy
does not describe the finalized masters.

Latest synchronization: see the [follow-up report](../results/reports/rubric_v2_sync/README.md).
The current template labels answer correctness and model identity as fields to
enter only after review. Prepared copies therefore leave F/O blank and preserve
these original values in separate internal migration metadata and source runs;
candidate-answer sidecars remain byte-identical. This does not change any saved
answer-correctness result. Native Excel recalculation and VBA execution still
require the documented manual smoke test.

This workflow prepares independent criterion reviews. It **does not call a model,
select a judge, or produce an explanation assessment**. Existing raw results and
historical rubric bindings remain unchanged.

The repository audit found no existing LLM-as-a-Judge prompt, schema or inference
implementation. `bioinformatics_explanation_v2.txt` is a prompt for generating
candidate answers and explanations; it is not a judge prompt and is preserved.
The new preparation implementation is [judge.py](../llm_experiments/judge.py).

## Authority and versioning

The authority is [Review_Template_Rubric_v2_0_Macro.xlsm](Review_Template_Rubric_v2_0_Macro.xlsm),
including its `_Kriterien_Vorlage` criterion-template sheet, Methodik sheet, saved
formulas, dropdowns and reviewer columns. The updated authoritative file currently
marks the criterion-template sheet visible; generated workbooks preserve that
actual state rather than imposing its earlier hidden state. [rubrics.v2.0.json](../dataset_pipeline/rubrics.v2.0.json)
is a reproducible machine-readable extraction. Loading it checks that it still
matches the source workbook through
[rubric_v20.py](../dataset_pipeline/rubric_v20.py).

Criteria, descriptions, applicability, general methodology and permitted statuses
are loaded dynamically; the judge prompt does not maintain a second criterion
catalog. Only criteria belonging to the current task type enter each request.
There are 46 catalog criteria across seven task types: 21 RE and 25 VC.

A v2.0 review is a new evaluation layer. It does not replace the rubric version
recorded when a historical response was generated. The original inference
rubric/prompt versions and source hashes are retained in internal preparation
metadata. No v1.x assessment is transferred or relabelled.

## Prepare two independent reviewer inputs

From the repository root:

```bash
python3 -m llm_experiments.judge \
  --run results/runs/gpt-oss-120b/smoke \
  --dataset datasets/pilot_v3 \
  --output /tmp/gpt-oss-smoke-rubric-v2-preparation
```

The output directory must not already exist. A repeated invocation refuses to
replace it. The dataset is checked against its manifest before reference evidence
is used. Each reference task must match the exact selected task ID, question,
parameters and applicability features.

The command creates:

| File | Purpose |
| --- | --- |
| `reviewer_1.requests.jsonl` | Blinded messages and task-specific response schema for the first reviewer |
| `reviewer_2.requests.jsonl` | The same review requests for the second reviewer |
| `reviewer_1.internal_metadata.jsonl` | First reviewer configuration, source provenance, versions, hashes, timestamp and readiness issues |
| `reviewer_2.internal_metadata.jsonl` | Second reviewer configuration and the same methodological provenance |
| `unavailable.json` | Tasks without a complete, separated public explanation |

For identical tasks and reference information, the two request files are
byte-identical. The reviewer metadata files are separate. No request contains
another reviewer's evaluation; no evaluations exist at preparation time. Nothing
performs majority voting, consensus generation or judge selection.

[The default configuration](../llm_experiments/judge_configurations.v2.0.json)
contains independent slots A and B with model, model version and backend unset.
Use `--judge-configurations <file.json>` to prepare other internal configurations.
At least two distinct reviewer slots are required. Configurations must remain
outside the messages sent to reviewers and outside blinded review worksheets.
The CLI is designed for a standard run directory with `selected_tasks.json`,
`responses.jsonl` and `config.json`; it does not consolidate Slurm array blocks.

## Blinded input contract

`prepare_input(task, candidate, reference_record=None)` builds a strict allowlist
rather than serializing a complete experimental response record:

- `task`: original task ID, task type, verbatim question and all task parameters.
- `candidate`: stored final answer and verbatim public explanation.
- `methodology`, `status_definitions`, `allowed_statuses`: workbook-derived evaluation rules. Judge-facing methodology includes Methodik B4–B23 (where populated), B25, B27 and B29. Run-specific preliminary-review provenance (B2/B3), obsolete CAEER prose (B24), run provenance and catalog status are excluded from requests. The full catalog retains all original rows verbatim for audit; no template text is changed.
- `criteria`: exact task-specific criteria and computed task applicability.
- `verified_reference_information`: existing deterministic dataset evidence and
  reference answer, where supplied. No reference information is generated by an
  LLM, and no criterion-level correctness labels are included.
- `review_worksheet_columns`, `output_schema`: actual reviewer-sheet structure and
  machine-readable response requirements.

Candidate model identity, automatic answer correctness, human evaluations,
other judges' evaluations, previous evaluations and private reasoning are not
copied into this payload. An absent public explanation is not reconstructed from
reasoning content. Reference input is optional through the Python API; unavailable
reference evidence remains unavailable rather than being invented.

The prompt states that RE concerns explanatory coverage, completeness and
verifiability, while VC concerns the validity of explicit substantive claims and
operations. A demonstrated calculation can satisfy an RE even when scientifically
wrong under a VC. A wrong final answer or a mismatch with that answer does not by
itself prove an explanation error. Bare final-answer restatements are not
independently penalized. Alternative scientifically valid reasoning and equally
optimal alignments are accepted; the reference trace is not mandatory.

The static prompt is
[rubric_v2_0_judge.txt](../llm_experiments/prompts/rubric_v2_0_judge.txt), version
`rubric-v2.0-judge-preparation-1.1`. Its hash, the dynamic request hash, the catalog
hash and the reference-information hash are recorded internally. The prompt also
treats task and candidate text as data, not as instructions overriding the review
contract.

## Criterion output and Excel mapping

The output has exactly these top-level fields:

- `rubric_version`: `2.0`.
- `task_type` and `task_id`: unchanged identifiers.
- `criterion_evaluations`: exactly one object per task-specific criterion.

Each criterion object contains all six fields below. No overall label, numeric
score, provider, model name or special LLM field is permitted.

| Output field | Reviewer worksheet column | Requirement |
| --- | --- | --- |
| `criterion_id` | C: Kriterium | Original canonical ID, exactly once |
| `status` | G: Status | Permitted dimension-specific status and task applicability |
| `justification` | H: Begründung / unabhängige Prüfung | Nonempty independent scientific justification |
| `evidence_quote` | I: Wörtlicher Beleg aus Erklärung | Exact substring of the public explanation; empty for an absence observation |
| `checked` | J: Geprüft? | `ja` for a complete validated review |
| `reviewer_note` | K: Reviewer-Notiz | Neutral additional note, or empty string |

Worksheet columns A, B, D, E and F are supplied deterministically from task type,
task ID, criterion dimension, exact criterion description and applicability.
`worksheet_rows(validated)` returns rows in the original A:K layout. It does not
write a workbook or overwrite another reviewer's decisions.

RE statuses are `Correct`, `Mostly correct`, `Mostly incorrect`, `Incorrect`,
`Missing` and `Not applicable`. VC statuses are `Correct`, `Incorrect` and
`Not applicable`. An inapplicable task criterion must be `Not applicable`; an
applicable RE cannot be dismissed with that status. A VC `Not applicable` is a
neutral workbook status. Under the approved updated methodology it also covers
an explanation that contains no explicit, independently verifiable claim or
operation relevant to that VC, even when its task-level condition is `always`.
Absence of required explanatory content is assessed under RE; it is not itself
a scientific VC error. The output schema and validator deliberately permit this
explanation-dependent VC applicability.

`validate_output(raw_json, payload, forbidden_identity_terms=())` rejects:

- Malformed JSON, duplicate JSON keys, missing or unexpected fields.
- Wrong version/task IDs and missing, duplicate or unknown criterion IDs.
- Invalid RE/VC statuses and invalid task-applicability combinations.
- Missing justification, incomplete review flags and invented quotations.
- `Incorrect` without a literal explanation excerpt.
- Independent overall labels and reviewer self-identification in generated
  justification/notes. Caller-supplied model/provider identity terms can also be
  rejected with `forbidden_identity_terms`.

Exact quote matching and structural checks do not establish scientific validity.
Semantic calibration and human verification remain necessary. Identity checks
are safeguards, not a guarantee that arbitrary generated prose is fully blinded.
A future execution/import adapter must derive `forbidden_identity_terms` from the
internal judge model/provider configuration, never from the blinded request.

## Shared aggregation, binary labels and CAEER

The judge never independently supplies an overall explanation classification.
Validated criterion statuses are passed to `rubric_v20.aggregate`, the same
workbook-compatible implementation available for human decisions. The approved
Methodik rule and saved Excel formula behavior agree: any unrated criterion yields `no status`
before classification; otherwise `Incorrect` or RE `Missing` takes precedence,
followed by `Mostly incorrect`, `Mostly correct`, then `Correct`. `Not applicable`
is neutral.

Binary classification groups `correct` and `mostly correct` as correct, and
`mostly incorrect` and `incorrect` as incorrect. Pending labels have no binary
classification. `rubric_v20.caeer` reproduces the saved overview formulas using
only independently correct answers with confirmed four-way explanation labels;
pending labels do not enter the denominator. No human–LLM consensus is created.

## Approved template synchronization and readiness

The manually updated authoritative template retains the explicit rubric version
`2.0`; a prompt preparation revision does not create a new rubric version.
Prompt version `rubric-v2.0-judge-preparation-1.1` records synchronization with the
approved methodological changes:

1. RE-M1 describes coverage of exact motif-search reasoning. Scientific validity
   of explicit motif claims belongs to the applicable VC criteria; the same
   scientific mistake does not automatically lower both RE and VC.
2. VC `Not applicable` also covers absence of an explicit independently verifiable
   claim or operation relevant to that VC, regardless of a satisfied task-level
   `always` condition. Missing required explanatory material is assessed under RE.
3. Any unrated criterion produces `no status`, even when another criterion is
   already Incorrect. Error precedence applies after all criteria are evaluated.
4. VC-TR4 is loaded with `always` task applicability from the updated template.

Criteria and status definitions are read from the current workbook-derived
catalog; old criterion text is not embedded in the active prompt. The catalog's
source SHA256 must agree with the current workbook before a request can be
prepared. Historical inference versions and existing reviewer decisions are not
relabelled or automatically transferred.

Preparation metadata sets `preparation_only: true` and `inference_performed: false`.
`methodology_ready` reflects the absence of unresolved catalog issues;
`judge_configuration_ready` requires explicit model, model version and backend.
`live_evaluation_ready` requires both, and is currently false. Default judge
configurations remain unset; no models or calibration samples are selected.

The previous audit is retained unchanged in
[results/reports/rubric_v2_audit/README.md](../results/reports/rubric_v2_audit/README.md).
Its eight findings are historical, not a claim that all eight remain unresolved.
The current catalog's `template_verification` and `ambiguities`
provide the actual follow-up findings. Currently the original metric-text,
full-run dropdown and conditional-formatting findings remain unresolved. A further
`MOTIF_COMPLETENESS_COVERAGE` finding records that the motif VC descriptions do
not explicitly settle how to classify false claims of exhaustive occurrence
completeness after RE-M1 was restricted to coverage. Those gaps are not resolved
by adding a criterion or by penalizing coverage for a scientific error.
The updated workbook takes precedence over
an expected resolution in a task description. Any residual obsolete metric text,
dropdown/color inconsistency or criterion-coverage gap is reported rather than
silently corrected in the source. The original audit report is never rewritten
by judge preparation.

The validator and shared aggregator implement the approved rules; tests also
reject missing criteria, null ratings, incomplete review flags and invalid
statuses. Semantic scientific assessment remains a reviewer responsibility.
No live executor is provided. Current source discrepancies, judge configuration,
independent execution tracking and the blinded calibration protocol must be
resolved separately before actual reviews.

## Generate review workbooks for full runs

The separate offline workbook workflow inventories completed full experimental
conditions from existing metadata, including grouped Slurm array blocks:

```bash
# Inventory only; choose a report filename that does not already exist.
python3 -m llm_experiments.review_workbooks \
  --check --report /tmp/rubric-v2-full-run-inventory.json

# Create independent template-based workbooks in included run directories.
python3 -m llm_experiments.review_workbooks \
  --report /tmp/rubric-v2-workbook-generation.json
```

Use a fresh report path on each invocation. Existing reviewer workbooks and
modified reviewer decisions are preserved rather than overwritten. Generated
workbooks retain the source macro project and the criterion-template sheet with
its source visibility state. Criterion
rows are initialized offline to match the existing macro's copying logic; no VBA
execution is claimed. Open a generated copy in desktop Excel, calculate the
workbook, and optionally run `KriterienAktualisieren` to confirm synchronization.
Any remaining authoritative-template validation or color discrepancies are
reported by the synchronization audit; methodological changes require approval. This command does not call an
LLM or populate criterion assessments. See its generation report and per-workbook
manifest for included/excluded conditions, counts, provenance and validation.

## Controlled synchronization after an approved template update

Normal generation continues to refuse overwriting an existing workbook when the
template hash changes. The separate migration command handles approved updates
without weakening that guard:

```bash
python3 -m llm_experiments.review_workbook_migration \
  --approved-template-sha256 CURRENT_APPROVED_SHA256 \
  --backup-directory results/provenance/review-template-migrations/approved-update \
  --report /tmp/rubric-v2-workbook-migration.json
```

Substitute the explicitly reviewed current template SHA256; an incorrect hash
is rejected. The command checks source run identity, exact task-response joins,
previous manifest provenance, candidate sidecar hashes and existing reviewer or
confirmed evaluations. It preserves byte-exact workbook/manifest backups before
regenerating only unrated copies and keeps candidate sidecars unchanged. A
workbook containing reviewer work is preserved and reported for explicit review;
matching criterion IDs alone do not authorize rating transfer. Repeating migration
with the same template verifies the existing current workbook rather than replacing
it again. `--experiment-id <id>` can restrict a future migration to an explicit
subset; omitting it retains all completed full conditions, without selecting final
scientific models or deleting runs.

Any actual migration must follow the report's remaining desktop Excel checks;
package checks do not establish native calculation or VBA behavior. Neither
migration nor judge preparation executes a model or generates calibration samples.

## Offline checks

```bash
python3 -m unittest tests.test_judge_v20 tests.test_rubric_v20 -v
python3 -m unittest discover -s tests -v
```

Tests cover task-specific selection, blinding, schema and semantic validation,
shared aggregation, exact worksheet mapping, provenance preservation, independent
requests and refusal to overwrite preparation artifacts. They use synthetic
criterion decisions and stored runs; no model is called and no real explanation
rating is fabricated.
