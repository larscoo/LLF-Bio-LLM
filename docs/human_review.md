# Blinded independent human review

Infrastructure version 1.0 extends the eligible Rubric v2.0 standalone judge
workflow. It does not run models, generate ratings, redraw samples, adjudicate,
write master workbooks, or calculate study metrics automatically.

## Stages and researcher decisions

1. Preparation and tests use synthetic observations and temporary directories.
2. Final generation requires exactly six trusted main imports, one for each
   judge/candidate assignment, covering all 352 eligible responses for each
   judge. Missing, invalid, duplicate or mismatched records stop generation.
   Scientifically unresolved but structurally valid reviews are allowed: complete
   *task coverage* is distinct from complete scientific ratings. Such responses
   are included in the manual-review group.
3. Humans complete their independent assignments while blinded.
4. Finalization authorizes a blinded trusted import. Unblinding requires a
   separate explicit authorization. It never implies scientific adjudication.

Before final generation researchers must explicitly choose 10% or 15%, approve
the disagreement scope, and name the primary reviewer for every selected task
category. No defaults choose these methodological decisions. The existing
approved judge assignments are Sol/High and Astra/High; generation requires the
corresponding per-session metadata in the trusted imports. Researcher-reported
configuration remains distinct from independently observed execution evidence.

Current operational blockers, separate from this implementation: the main Judge
A issued packages were removed from their manifest paths, and the last audit
found no main imports. Repairing original packaging and importing all six runs
is a separately authorized prerequisite. This implementation does not repair
those paths or change any judge output.

## Selection and analysis populations

Read the existing `private/human_validation_sampling.json` and eligibility
inventory. The nested subsets retain 14/21 original IDs (2/3 per category), with
38/57 eligible candidate responses. Check both counts and existing per-candidate
workload membership. Never replace excluded responses.

Disagreement definitions use the existing rubric aggregator and criterion status
comparison, as in the judge disagreement utility:

| Scope | Comparison |
|---|---|
| binary | Different completed binary classifications |
| ordinal | Different completed four-way classifications |
| criterion | At least one different criterion status, including null vs assigned |
| none | Explicitly omit disagreement-based selection |

Null/no-status classifications are not completed ordinal/binary disagreements.
Unresolved criteria, incomplete scientific reviews, criterion manual flags and
additional scientific errors are included independently, with existing validator
reason codes preserved privately. Multiple selected scopes mean their union.
The reporting command compares all individual definitions and their overlaps;
it does not approve a selection policy.

Deduplicate by candidate response, not original task ID. Multiple candidate
responses to one task stay distinct. Store every selection reason and validation
sample membership privately. `validation_population.jsonl` and
`targeted_population.jsonl` are separate datasets. A response can belong to both
without duplicate counting within either. Do not interpret the targeted union as
a representative random validation sample.

## Organizational self-blinding

Private HMAC-SHA256 IDs use a 256-bit random key, independent of response order.
No persistent public candidate aliases are created. Per-category shuffling is
reproducible from that private key and fixed scientific inputs. IDs do not encode
the model, source run, order or selection reasons. Console summaries contain only
aggregate counts; they never print the individual response mapping or key.

Share **only** `Human_Review.xlsm`, never its parent repository/review directory.
Keep `results/reviews/private/human/` with an independent custodian or access
controls. Its contents include:

- `human_review_mapping.json`: candidate/run/response provenance, original master
  criterion-row locations, reviewer and selection reasons for every opaque ID.
- `human_review_manifest.json`: decisions, private randomization key, sample and
  dataset versions/hashes, judge import provenance, source code hashes, workbook
  hashes and assignments.
- `scientific_inputs.json`, `judge_assessments.json`, immutable issued workbook
  copies, and an append-only human import ledger.

The implementation provides organizational self-blinding. It cannot prevent a
preparer with access to these private files, repository sources or judge outputs
from recovering identity. Use a separate custodian/account/workspace if needed.
Original public explanations and questions remain verbatim, including naturally
occurring final answers, self-identification, and other possible recognition
cues. Reference evidence can also make task recognition possible. These limits
do not justify editing scientific material.

The retained template VBA may contain static author/environment metadata. It is
template-wide rather than response-specific and is not scrubbed from the macro
binary. Candidate/run-specific document metadata is excluded from the new copy.

Private artifact schemas are in `llm_experiments/schemas/human_review_*.v1.json`.

## Template and workbook behavior

Generation reuses `review_workbooks.py`'s surgical OOXML approach rather than a
lossy macro-enabled workbook reconstruction. Source template and all masters
remain unchanged. VBA, code names, styles and theme are preserved byte-for-byte.
Old shared strings, document authors/paths, formula result caches and stale
calculation-chain entries are removed from the new copy. No private mapping,
separate candidate model/run metadata, candidate final-answer field, final-answer correctness,
judge rating, selection reason or sample membership is written to any workbook
part. Explicit public-field projection also excludes reference source paths.

The VBA source was extracted and inspected during implementation. In
`KriterienSync`, `KriterienAktualisieren` addresses `Aufgaben & Antworten`,
`Kriterienbewertung A`, `Kriterienbewertung B`, and `_Kriterien_Vorlage` by name.
It uses category/A and ID/B as keys and snapshots only G:K. There is no workbook
open event. Consequently **retain the original six sheet names/code names**;
the proposed five-sheet rename is not safe without changing VBA. A is the sole
primary human assessment sheet. B is an empty compatibility sheet, not a second
human/judge assignment.

The old criteria-sync drawing button is disarmed in the generated copy, while
VBA bytes stay intact. Its macro cannot preserve the new L:P fields after row
reordering. Do not invoke it manually. Criteria are prepared and validated by the
generator. Navigation uses filters, frozen ID/header rows and criterion links.
Filter instead of sorting or moving rows: immutable row structure and scientific
inputs are checked on import. This preserves the frozen randomized order.

### Main sheet columns

| Columns | Content |
|---|---|
| A:B | Task category and opaque review ID |
| C:E | Original task ID, original question and original public explanation |
| F | Full task input as lossless JSON |
| G | Human explanation aggregation using the existing template formula |
| H:I | Review workflow status and configured responsible reviewer |
| J:L | Scientific reference evidence, task applicability and conventions |
| M | Checked-criterion progress |
| N | Optional task-level additional errors/calculations as JSON |
| O | Navigation to this response's criteria |

Neither F nor J represents a separate candidate final-answer field. J contains
deterministic scientific reference evidence, explicitly allowed for verification.
Overview shows assignment/progress counts, not metrics needing answer correctness
or a second reviewer. Confirmed/adjudicated labels are not created.

### Criterion assessment columns

A:F retain category, review ID and authoritative criterion metadata. G:K retain
status, justification, literal evidence, checked indicator and reviewer note.
L starts with deterministic task applicability and permits an explicit `unresolved`
human assessment with the existing required null/flag/reason semantics. Assigned
Boolean applicability must agree with the unchanged reference evidence. M records VC claim applicability (`present`,
`absent`, `not_task_applicable`, `unresolved`; blank for RE). N is manual review
`ja`/`nein`; O is comma-separated existing reason codes; P is the assigned human.

RE dropdowns: Correct, Mostly correct, Mostly incorrect, Incorrect, Missing,
Not applicable. VC dropdowns: Correct, Incorrect, Not applicable. Blank is an
unassigned value, never an invented scientific status. For explicit unresolved
assessments supply justification, `in progress` or `nein`, manual `ja`, and
`unresolved_assessment`. Applicable RE cannot be dismissed as Not applicable.
RE Incorrect additionally requires `re_incorrect`; the shared validator enforces
verbatim evidence and the other scientific contract fields.

The authoritative Methodik text and Scientific Evaluation Prompt are copied
verbatim. Operational human instructions are appended separately. Formatting
uses current exact status equality, with no obsolete statuses or conflicting
priorities, and extends to every populated row. Not applicable reuses the
template's neutral unresolved color style. Template scientific criteria and
aggregation semantics are not changed.

For task-level checks, N accepts an object with `additional_scientific_errors`
and `verification_calculations` arrays using the existing review schema 2.1.
This is optional; an empty cell means no additional recorded check/error. Enter
ordinary reviewer notes in criterion column K.

## Commands after approval and six trusted imports

Run from the repository root. Set the six paths to the *trusted import
directories*, not raw return/package folders. This block does not select a policy:

```bash
human_exp=results/reviews/rubric_v2_standalone_v1_1
human_imports=(
  /PRIVATE/IMPORTS/judge_a_candidate_01
  /PRIVATE/IMPORTS/judge_a_candidate_02
  /PRIVATE/IMPORTS/judge_a_candidate_03
  /PRIVATE/IMPORTS/judge_b_candidate_01
  /PRIVATE/IMPORTS/judge_b_candidate_02
  /PRIVATE/IMPORTS/judge_b_candidate_03
)

python3 -B -m llm_experiments.human_review selection-report \
  --experiment "$human_exp" --imported "${human_imports[@]}" \
  --output /NEW/PRIVATE/PATH/human_selection_counts.json
```

Fill a private category-to-reviewer JSON object with the seven keys
`transkription`, `hamming`, `translation`, `motivsuche`, `alignment`,
`phylo_distanz`, `phylo_verwandtschaft` and nonempty reviewer names. Explicitly
set `human_sample` to the approved 10 or 15, and `human_scopes` to a nonempty shell
array containing the approved scopes (or `none` alone). Neither is defaulted:

```bash
python3 -B -m llm_experiments.human_review generate \
  --experiment "$human_exp" --imported "${human_imports[@]}" \
  --sample-percent "${human_sample:?Set approved 10 or 15}" \
  --disagreement-scope "${human_scopes[@]}" \
  --assignments /PRIVATE/PATH/human_assignments.json \
  --decisions-approved \
  --workbook results/reviews/Human_Review.xlsm \
  --private results/reviews/private/human
```

Optional `--key-file` reads a private hex-encoded key of at least 32 bytes for
reproducibility; otherwise generate securely and preserve it only in the private
manifest. Existing destinations are refused. Do not publish the key.

After independent assessments have been finalized:

```bash
python3 -B -m llm_experiments.human_review import \
  --private results/reviews/private/human \
  --workbook /SUBMITTED/Human_Review.xlsm \
  --finalized --output /NEW/PRIVATE/PATH/human_import_01

python3 -B -m llm_experiments.human_review unblind \
  --private results/reviews/private/human \
  --imported /PRIVATE/PATH/human_import_01 \
  --authorized --output /NEW/PRIVATE/PATH/human_unblinded_01
```

Import archives the exact submission, validates immutable inputs/formulas/VBA and
all shared scientific review fields, writes valid and invalid records separately,
and preserves valid scientifically incomplete records with `no status`. A blank
unreviewed record is reported as a technical missing/invalid assessment, never
filled with invented justifications. Duplicate protection fingerprints semantic
assessments, not just ZIP bytes. Exclusive immutable receipts prevent repeated or
concurrent same-snapshot imports. A reserved receipt without a completion receipt
after interruption requires explicit operator investigation; never delete it to
force a retry without preserving the interrupted import.

Unblinding refuses technical errors, verifies completed import provenance and
restores original associations only with explicit authorization. Outputs include
independent human records, matched judge/human records, separate analysis
populations, A:K `worksheet_rows.json` and a provenance receipt. Unresolved human
ratings remain unresolved. Masters are never automatically written: select an
approved empty reviewer destination in a disposable native Excel copy, reconcile
criterion metadata, join by original task and criterion ID plus candidate/model
association, import free text as text, and verify VBA/formulas/formatting after
save/reopen. Preserve manual/error sidecars and human versus adjudicated results.

## Optional overlapping human assessments

Disabled unless `--overlap /PRIVATE/PATH/overlap.json` is explicitly supplied.
The private configuration must contain `enabled: true`, `approved: true`,
`independent_distribution_confirmed: true`, and an explicit `responses` list of
`candidate_alias`, `task_id`, `secondary_reviewer`. It cannot draw a sample.
All entries must already be selected, without duplicates. Secondary reviewers
cannot have a primary-workbook reviewer role. Generate a separate blank
`Human_Review_Overlap.xlsm`, with different opaque IDs and no primary assessments.
Keep this file and the shared primary file in separate reviewer workspaces until
finalization. Import separately with `--assignment overlap`.

The configuration assertion is an organizational distribution requirement, not an
OS access-control mechanism. Do not activate overlap if researchers cannot keep
the files isolated. The default non-overlapping category assignment does **not**
support human-human inter-rater reliability estimates.

## Analysis preparation and technical acceptance

`human_metrics.py` supplies paired confusion matrices, precision/recall/F1,
unweighted Cohen kappa and explicit linear/quadratic weighted kappa, with null
undefined denominators and unresolved-pair counts. Population filtering is
explicit and deduplicated; matched CAEER/Strict CAEER call the existing rubric
helper on stored answer correctness and completed matched classifications.
These functions operate on supplied paired data only; no study metric is run by
preparation, generation, import or unblinding. Matched records retain candidate,
task, reviewer, primary/overlap role and both original judge assessments for later
judge-judge, judge-human, optional human-human and adjudication analyses. A single
human assessment is never labeled adjudicated ground truth.

Programmatic checks cover XML parseability, unchanged VBA/style/theme bytes,
source/mapping hashes, input text, criterion sets, formulas, dropdowns, conditional
format coverage and private-data absence. Render synthetic workbooks for visual
inspection. Native Excel calculation, dropdown interaction, macro behavior,
filtering, hyperlinks, shared editing, save/reopen without recovery and progress
recalculation require manual verification in Excel. Generation success or a
rendered preview is not native Excel compatibility proof.

```bash
python3 -B -m llm_experiments.human_review template-audit
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_human_review -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```
