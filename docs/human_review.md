# Blinded independent human review

Private schema version 1.0 and workbook layout version 2.0 extend the eligible Rubric v2.0 standalone judge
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

Researcher decisions recorded on 2026-12-01:

- Initial validation uses the **predefined 10% stratified sample: 38 eligible
  responses across 14 original tasks**.
- A conditional extension to the **predefined nested 15% sample: 57 responses
  across 21 tasks** may be approved depending on available time and the workload
  from judge disagreements. This is permission to consider extension, not an
  instruction to generate it now.
- Optional overlapping human evaluation remains **disabled by default**.
- The final disagreement selection policy remains **pending**. Do not replace
  that missing decision with `none` or select a scope automatically.

Before final generation researchers must approve the disagreement scope and
name the primary reviewer for every selected task category. The existing
approved judge assignments are Sol/High and Astra/High; generation requires the
corresponding per-session metadata in the trusted imports. Researcher-reported
configuration remains distinct from independently observed execution evidence.

Judge A technical recovery/import is documented separately in
`results/reviews/recovery/ja_v1/README.md`; its actual execution confirmation is
pending. The six-import and approved-configuration gates still apply. This
usability refinement does not create real review mappings or alter judge results.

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

Share **only** `Human_Review.xlsm` and its matching `Human_Review_References.html`,
never their parent repository/review directory. Check the reference file hash
against the issued manifest before distribution. It contains non-identifying
scientific evidence keyed by Review-ID, not the private association mapping.
Keep `results/reviews/private/human/` with an independent custodian or access
controls. Its contents include:

- `human_review_mapping.json`: candidate/run/response provenance, original master
  criterion-row locations, reviewer and selection reasons for every opaque ID.
- `human_review_manifest.json`: decisions, private randomization key, sample and
  dataset versions/hashes, judge import provenance, source code hashes, workbook
  hashes and assignments.
- `scientific_inputs.json`, `judge_assessments.json`, immutable issued workbook/reference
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

The old criteria-sync drawing button remains disarmed in the generated copy,
while VBA bytes stay intact. Even with A:K restored, regeneration can reorder
the fixed response assignments or populate B. Do not invoke it manually.
Criteria are prepared and validated by the generator. Navigation uses filters,
frozen ID/header rows and bidirectional Review-ID links without extra columns.
Filter instead of sorting or moving rows: immutable row structure and scientific
inputs are checked on import. This preserves the frozen randomized order.

### Main sheet columns

| Columns | Content |
|---|---|
| A:B | Task category and opaque review ID |
| C | Original difficulty when supplied; otherwise blank |
| D:E | Original question and public explanation, verbatim |
| F | Existing template explanation aggregation formula (moved from G) |
| G:H | Existing review workflow status and fixed responsible Human Reviewer |
| I | Optional plain-text task-level Reviewer-Notiz |

No candidate answer, answer correctness, model, original task ID, second-reviewer
fields or confirmed/adjudicated labels are written to the main sheet. Original
A:E roles remain; forbidden and unused fields are removed, not hidden. Source
widths and styles follow their original column roles. I is the only new semantic
field relative to the template, justified for task-level error/check notes.
Human Reviewer reuses the original Reviewer (A) role. The A:B overview retains
the original classification counts and row styles, replacing unavailable answer
metrics with checked/open criteria and reviewed-response counts. The B-reviewer
comparison/kappa area is omitted because B is intentionally empty.

The readable HTML reference preserves the complete projected scientific input,
conventions, reference answer/evidence, verification details and task applicability
without JSON syntax. Search the full Review-ID. Its task identifier is the opaque
Review-ID; candidate identities, source paths, selection reasons and judge scores
are absent. The private manifest hashes the issued resource and a private copy.
The source scientific snapshot remains separate from the private identity mapping;
scientific access does not require unblinding. Share overlap references only with
their isolated secondary workbook.

### Criterion assessment columns

A:F retain category, review ID and authoritative criterion metadata. G:K retain
status, justification, literal evidence, checked indicator and reviewer note.
There are **no additional criterion columns**. Deterministic task applicability
comes from the hash-bound reference snapshot and is shown in the blinded reference
resource. The external import adapter supplies the unchanged validator fields.
For a task-applicable VC, explicit Correct/Incorrect represents `present`, while
Not applicable represents `absent`. A task-inapplicable VC represents
`not_task_applicable`; an unresolved VC represents `unresolved`. These are logical
representations of explicit ratings, not inferred scientific judgments.

RE dropdowns: Correct, Mostly correct, Mostly incorrect, Incorrect, Missing,
Not applicable. VC dropdowns: Correct, Incorrect, Not applicable. Blank is an
unassigned value, never an invented scientific status. For explicit unresolved
assessments supply justification and `in progress` or `nein`; the adapter preserves
the null status and adds the required unresolved flag. In criterion K, an optional
line `Applicability: unresolved` records null applicability and a manual flag;
Boolean overrides of frozen applicability are refused. Additional manual flags
use a readable line, for example `Manual review: rubric conflict; reference conflict`.
Other labels are inappropriate RE reasoning, unresolved assessment, unresolved
applicability, and additional scientific error. Unknown declared labels fail;
ordinary notes remain verbatim and are not classified automatically.
Applicable RE cannot be dismissed as Not applicable. RE Incorrect automatically
receives the mandatory `re_incorrect` manual flag; the shared validator enforces
verbatim evidence and the other scientific contract fields.

The authoritative Methodik rows are copied verbatim and concise human instructions
are appended. The unchanged Scientific Evaluation Prompt remains a hash-bound
external source; machine-oriented instructions are no longer appended as hundreds
of worksheet rows. Formatting
uses current exact status equality, with no obsolete statuses or conflicting
priorities, and extends to every populated row. Not applicable reuses the
template's neutral unresolved color style. Template scientific criteria and
aggregation semantics are not changed.

For task-level checks, I accepts ordinary notes and optional labelled plain-text
blocks. Use line breaks, with a blank line between blocks:

```text
Additional error: description of an explicit error
Evidence: exact quotation from the explanation
Independent verification: your independent check

Calculation: description of the check
Tool: manual method or tool
Input: exact input
Result: result
```

Indent continuation lines. Multiple blocks are allowed. Incomplete or unknown
fields inside a declared block are rejected, not silently discarded. The adapter
creates the existing review schema 2.1 arrays and preserves the entire original
task note. Non-block prose stays a note and never becomes a scientific error
automatically. Criterion notes stay in K. No reviewer enters JSON.

The manifest records workbook layout 2.0. Existing layout-1 artifacts remain
untouched and require their pinned original implementation for import. Never
reinterpret or automatically migrate old assessments after changing layout/code
hashes. Only fresh, independently completed layout-2 workbooks use this adapter.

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
set `human_sample=10` for the approved initial sample, and `human_scopes` to a
nonempty shell array containing the subsequently approved scopes (or `none`
alone only if explicitly approved). The disagreement scope is not defaulted:

```bash
python3 -B -m llm_experiments.human_review generate \
  --experiment "$human_exp" --imported "${human_imports[@]}" \
  --sample-percent "${human_sample:?Set 10 for initial generation}" \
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

The current researcher decision keeps this disabled. A sample extension does
not activate overlapping reviewers.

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

## Incremental extension without reassessment

`llm_experiments.human_extension` adds separate blinded supplements while
preserving the existing layout-2 manifests, importer and code pins. It never
rewrites an issued or completed workbook. It excludes **every previously issued
primary response**, whether complete, partial or not yet started; unfinished
initial work continues in its original workbook. Deduplication uses the private
candidate-response association, not original task ID alone. Different candidate
responses to the same task remain separate reviews.

The extension reuses the initial private randomization key, so Review-IDs remain
stable; it never moves old rows or resets ratings/notes. Category reviewer
assignments, predefined nested sample, source provenance, scientific inputs and
selection policy must agree with the initial frozen package. The supplement
contains only new response IDs, mixed within categories, and the same readable
reference resource. No public fields expose candidate identity, 10%/15%
membership, disagreement reasons or judge scores. Use neutral batch filenames
and share only each workbook/reference pair, never the private directory.
Timing and receipt of another batch can reveal that work was extended; this
organizational recognition limit is not eliminated by pseudonyms.

With sample-only synthetic controls there are 19 new responses (127 criterion
rows) after the initial 38 (251 criterion rows). The actual supplement can be
smaller if targeted review already included some nested-sample responses. It can
be empty. Never resend an already assigned response merely to label it a 15%
sample member; membership is private analysis metadata.

Future commands, **after** the six-import gate, the pending disagreement decision
and a separate extension decision/rationale are satisfied:

```sh
python3 -B -m llm_experiments.human_extension extend \
  --experiment results/reviews/rubric_v2_standalone_v1_1 \
  --imported /PRIVATE/SIX/TRUSTED/IMPORT/DIRECTORIES \
  --root-private /PRIVATE/INITIAL/HUMAN \
  --workbook /NEW/BLINDED/Review_Batch_02.xlsm \
  --private /NEW/PRIVATE/EXTENSION \
  --extension-approved \
  --extension-reason 'Record the actual time/workload decision and rationale'
```

The imported argument must enumerate all six actual trusted directories; the
placeholder above is not executable study configuration. Add
`--previous-private /PRIVATE/PRIOR/EXTENSION` to include already issued registered
supplements in a subsequent check. An append-only root `incremental_history/`
receipt prevents duplicate issuance. A request including all prior packages
returns zero new responses rather than issuing a redundant workbook. An
interrupted reserved receipt requires investigation, not deletion or bypass.
No extension enables new overlap or changes disagreement policy implicitly.

Complete and import each workbook separately using the existing importer and
its own private directory. Only after independent finalization and explicit
unblinding authorization combine the primary imports:

```sh
python3 -B -m llm_experiments.human_extension unblind-chain \
  --root-private /PRIVATE/INITIAL/HUMAN \
  --root-import /PRIVATE/INITIAL/TRUSTED_IMPORT \
  --supplement /PRIVATE/EXTENSION /PRIVATE/EXTENSION/TRUSTED_IMPORT \
  --output /NEW/PRIVATE/COMBINED --authorized
```

The existing trusted import/unblinding checks authenticate every package before
combination. Duplicate human associations stop the merge. Output keeps
`validation_10_percent.jsonl`, `validation_15_percent.jsonl` and
`targeted_population.jsonl` separate, with both predefined membership flags on
matched records. Original 10% observations retain their exact criterion
assessments and notes. The initial 38-response validation population remains
identifiable regardless of extension or targeted overlap. Isolated overlapping
reviewer imports remain in their existing separate workflow; they are not
silently folded into primary extension populations. No metrics are calculated.

The conditional extension should record the decision, timing, available time,
disagreement workload and rationale **before examining extension human outcomes**.
The nested 15% population is not an independent replication. Workload/time-based
extension may create operational selection/completion effects; report the
conditional decision, incomplete coverage and population-specific denominators.
Do not pool disagreement-targeted cases into representative validation estimates,
replace the initial 10% analysis silently, or imply that extension removes
uncertainty. This implementation records rationale but does not verify when a
researcher made the decision or enforce outcome blindness outside the files.

## Read-only staging and native import acceptance

The trusted importer remains pinned and unchanged. A request without
`--finalized` is rejected. With that flag, the importer still verifies the issued
workbook and scientific fields. It can archive invalid/unassessed records in a
validation artifact; `finalization_confirmed` records the researcher's assertion,
not proof that every assignment is scientifically complete. Invalid records
block authorized unblinding. Valid scientifically unresolved assessments remain
incomplete, with `no status`; no ratings are invented to complete coverage.

When native integrity or incomplete fields prevent trusted processing, inspect
without weakening the importer:

```sh
python3 -B -m llm_experiments.human_acceptance \
  --private results/tests/human_native_v2/synthetic_private \
  --workbook results/tests/human_native_v2/Human_Review_Synthetic_Completed.xlsm \
  --output /NEW/SYNTHETIC/STAGING
```

This utility authenticates the original private metadata, retains raw G:K and
task notes, reports scientific validation errors, and compares cached Excel
labels with **provisional rating-only** aggregation. It never produces trusted
reviews, a finalization receipt, an import ledger or unblinded records. Native
OOXML rule grouping/revision identifiers are inspected separately from effective
conditions; those diagnostic comparisons do not relax the pinned VBA/hash check.

The 2026-12-01 submitted synthetic native file is **not accepted for trusted
import**: its VBA hash differs and VC dropdowns G5:G7 differ from issuance.
It has 33 ratings but no justifications or checked indicators. See
`results/tests/human_accept_v1/REPORT.md` for exact counts, preserved evidence and
separately labelled programmatic controls. The researcher-reported native visual
and functional acceptance is retained, while trusted-import acceptance remains
blocked. Do not patch source hashes, replace the submitted VBA, fill missing
manual fields or relabel that file as successfully imported.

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
