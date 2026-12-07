# Blinded independent human review

Private schema version 1.0 and workbook layout version 2.0 extend the eligible Rubric v2.0 standalone judge
workflow. It does not run models, generate ratings, redraw samples, adjudicate,
write master workbooks, or calculate study metrics automatically.

## Human documentation amendment 1.1 — 2026-12-06

The researcher explicitly authorizes criterion H (justification / independent
check) and I (literal quotation) to remain empty for **every human status,
including Incorrect**. Empty documentation does not make a human review
incomplete. Preserve supplied text verbatim. Never fill blanks with invented
support. A quotation, when supplied, must still be a literal substring of the
candidate explanation. Checked indicators, statuses, frozen task applicability,
manual flags and additional-error declarations retain their requirements.
This amendment concerns criterion H/I only. It does not waive required fields
inside an explicitly declared additional-scientific-error or calculation block.

The current human staging and finalized import entry point is
`python3 -B -m llm_experiments.human_amendment`. The human-only validator/schema
are `human_contract.py` and `schemas/human_review_documentation.v1_1.json`.
The judge validator, judge schema and pinned legacy human adapters are unchanged.
The assessment record shape stays compatible with existing unblinding/Excel-ready
exports, including empty H/I. A new import manifest binds documentation version
1.1 and its authorization sidecar. Existing receipts are never rewritten.

Append the authorization once per private package, preserving its original
manifest and native contract:

```sh
python3 -B -m llm_experiments.human_amendment register \
  --private results/reviews/private/human \
  --authority /path/to/researcher_authorization.txt --authorized
```

The additive `human_contract.v1_1.json` binds the original manifest, native
contract, preserved authority text, amended validator/importer and schema hashes.
Changing code requires a separately reviewed, versioned successor, not a hash
overwrite. Historical v1.0 results remain governed by their original contract.
The original issued guide and workbook methodology are retained as historical
issuance evidence. This explicit human documentation amendment supersedes any
H/I requirement in those resources without changing the scientific rubric.

For an authorized structural recovery only, `human_normalize` builds a fresh
workbook from the authenticated issuance and overlays G:K criterion inputs and
task G/I inputs by verified Review-ID/criterion associations. It preserves fixed
reviewer assignments, questions, explanations and all formulas, proves original
VBA equivalence, rejects unknown macro/named-range/immutable changes, restores
issued validation/formatting/visibility/metadata, and reruns original native
integrity checks. It never rewrites the received workbook or imports it implicitly.
Native Excel open/save/reopen of the new copy remains a separate acceptance step.

```sh
python3 -B -m llm_experiments.human_amendment stage \
  --private results/reviews/private/human \
  --workbook /path/to/normalized_or_native_saved_copy.xlsm \
  --output /fresh/blinded_staging_directory
```

Staging creates no ledger receipt or unblinding. Invalid reviews are present
records, reported separately from missing reviews. Finalized amended import
requires all records to be complete and valid **before** reserving a receipt.
Once every blocker is resolved and finalization is authorized, replace `stage`
with `import` and add `--finalized`, using another fresh output directory.
Semantic duplicate protection shares the existing ledger with legacy imports.
Use the existing explicit authorized `human_review unblind` step only after a
successful finalized import. Scientific applicability conflicts are never
reinterpreted, resolved automatically or waived by structural normalization.

## Current production issuance — 2026-12-02

**Immediate release for human evaluation is authorized.** The researcher has
explicitly waived the separate synthetic OneDrive collaboration acceptance test
as an optional operational safeguard. OneDrive collaboration has not been
independently tested; the researcher accepts that operational risk. Luisa, Fabian
and Lars will verify synchronization during their initial production editing
session. Current readiness and authorization are recorded in
`results/reports/human_release_v1/` and the additive private
`results/reviews/private/human/release_status.v2.json`.

The researcher authorized production generation and delegated the whole-category
allocation to Luisa, Fabian and Lars. The active production specification is
`llm_experiments/human_study.v1_1.json`; v1 remains an immutable historical record.
All 1,806 feasible assignments were evaluated using authenticated counts only.
Luisa has transcription/translation/phylogenetic relatedness (25 responses, 156
criteria); Fabian has Hamming/motif/phylogenetic distance (23/143); Lars has global
alignment (27/243). These assignments remain fixed for any later approved extension.

The single production issuance is `results/reviews/Human_Review.xlsm`, with
`Human_Review_References.html` and `Human_Review_Guide.html` beside it. Private
mapping/key, manifests, source snapshots, private references and the authoritative
issued workbook copy are under `results/reviews/private/human/`; never upload that
folder or judge outputs. The initial package contains 75 unique responses and
542 entirely blank criterion assessment rows, with 38 predefined validation
responses. The optional 15% extension is **not activated**.

The separate three-person fixture at `results/tests/human_collab_v1/` remains
available as an optional operational safeguard, not a release requirement.
Native v6 infrastructure is accepted; this does not independently certify
OneDrive collaboration. The researcher's explicit waiver supersedes the original
collaboration-test hold. The issued workbook, reference companion and reviewer
guide are unchanged, including their original checksums. In particular, the
guide's earlier hold/test prerequisite is superseded by the new authorization;
its scientific assessment and editing instructions remain applicable.
Full allocation, integrity, release status and preservation reports are under
`results/reports/human_final_v1/`. No production human import or unblinding occurred.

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

Researcher-approved study decisions (2026-12-01, reaffirmed 2026-12-02) are
recorded in `llm_experiments/human_study.v1_1.json` (with immutable v1 history):

- Initial validation: predefined stratified **10% sample, 38 eligible responses**.
- Targeted selection: **ordinal disagreements**, including binary disagreements,
  plus **all mandatory manual cases**. Deduplicate by eligible response.
- Initial total: **75 responses / 542 criterion rows**.
- Optional predefined nested 15% extension: **57 validation responses**, **91
  unique responses / 645 rows overall**; issue only **16 new responses / 103 rows**.
- Extension depends on available time and manual-review workload, **not observed
  agreement, CAEER, accuracy or other scientific results**. Keep the original 10%
  population separately identifiable and preserve validation, disagreement and
  mandatory populations privately, including their overlaps.
- Secondary overlapping human assessments remain **disabled**. Primary assignment
  is by whole task category. The three named reviewer assignments were authorized
  through explicitly delegated allocation and are fixed in the v1.1 specification.
- Maintain blinding until explicit finalization and separately authorized
  unblinding. No sample redraw, eligibility change or excluded-response replacement.

The final allocation and deterministic optimization are documented in
`results/reports/human_final_v1/WORKLOAD.md`. Earlier two-reviewer comparisons remain
historical only. The production wrapper calls
`human_study.require_final_assignments(config=human_study.v1_1.json)` explicitly;
the old default v1 configuration still correctly represents its unapproved state.

All six trusted imports are technically valid. Execution configuration recognition
has already passed using `results/reports/main_exec_v2/execution.v2.json` and the
explicitly versioned `human_review_v2` loader. Judge A settings are provided run
records; Judge B model/High and unchanged settings are explicitly researcher-
confirmed. Independent full-run proof is not claimed. Preserve original pending
metadata and receipts; see `docs/execution_confirmations.md`.

**Native Excel v6 acceptance passed on 2026-12-02.** The researcher confirms the
native open/edit/save/close/reopen procedure; the received native-saved workbook
independently passes the pinned integrity checks and finalized trusted import:
14 valid complete responses, 92 criterion assessments, seven exact manual targets
and 85 unchanged programmatic assessments. All 14 cached Excel classifications
match deterministic aggregation. Semantic duplicate rejection preserves existing
receipts, and separately authorized synthetic-only unblinding passed. The current
hash-bound acceptance record and report are in `results/reports/human_accept_v6/`.
Native UI behavior is researcher-attested, not independently observed by the
agent. No Excel build or two-client coauthoring result was supplied.

Named reviewer approval has now been delegated and satisfied; production generation
and its private mapping are complete. Scientific metrics and actual-study
unblinding remain unperformed. Retain all historical acceptance records and
issuance flags unchanged; separate current production and release records bind
the original issuance. The later release supplement authorizes immediate human
evaluation without changing the scientific study configuration or acceptance
evidence.

The v5 recovery warning
exposed a synthetic prefill helper that serialized whole sheets and lost namespace
declarations used by `mc:Ignorable` in sheets 2 and 4. ZIP integrity, ordinary XML
parsing and semantic cell equality did not detect it. See the read-only package
audit and preservation report in `results/reports/human_recovery_v6/REPORT.md`.

The corrected synthetic cell writer preserves all surrounding XML bytes. A new
ZIP/XML/compatibility-prefix gate rejects unresolved MC prefixes before import;
it does not repair submissions, waive VBA checks or claim full Office-extension
schema validation. The
`human_native` adapter implements narrowly bounded VBA equivalence and strict
per-cell dropdown/format/input checks for fresh hash-bound issuances. The revised
synthetic package and exact seven-entry checklist are under
`results/tests/human_native_v6/`. Previous workbooks and manual ratings remain
unchanged. The new authorized production mapping remains in the protected local
private folder, outside the reviewer-facing distribution.
Old v3–v5 workbooks and pinned compatibility contracts remain historical evidence;
do not patch their hashes or import them through the updated code. The v6 fixture
retains all 14 fictional responses, 92 criterion rows and seven manual targets.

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
assessments use `in progress` or `nein`; human H/I remain optional. The adapter preserves
the null status and adds the required unresolved flag. In criterion K, an optional
line `Applicability: unresolved` records null applicability and a manual flag;
Boolean overrides of frozen applicability are refused. Additional manual flags
use a readable line, for example `Manual review: rubric conflict; reference conflict`.
Other labels are inappropriate RE reasoning, unresolved assessment, unresolved
applicability, and additional scientific error. Unknown declared labels fail;
ordinary notes remain verbatim and are not classified automatically.
Applicable RE cannot be dismissed as Not applicable. RE Incorrect automatically
receives the mandatory `re_incorrect` manual flag; the human validator enforces
verbatim evidence when supplied and the other scientific contract fields.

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

## Current commands and final-generation boundary

The approved policy is 10% + ordinal + mandatory, with optional nested 15% under
the same policy. The six-import/configuration gate can be checked read-only:

```sh
python3 -B -m llm_experiments.human_review_v2 \
  --experiment results/reviews/rubric_v2_standalone_v1_1 \
  --imported results/reviews/imports/ja_01 results/reviews/imports/ja_02 \
    results/reviews/imports/ja_03 results/reviews/imports/jb_01 \
    results/reviews/imports/jb_02 results/reviews/imports/jb_03 \
  --execution-index results/reports/main_exec_v2/execution.v2.json
```

Production generation has been executed once through `llm_experiments.human_issue`,
using the versioned six-import loader, native acceptance gate, v1.1 authorization,
approved assignment optimizer and unchanged scientific generator. The wrapper
finalizes a private temporary draft, removes only obsolete pilot provenance and
outcome-metric context from its public Methodik sheet, checks blinding, then
publishes exclusively. It never edits the authoritative template or old issuances.
Do not rerun over the issued destinations. The scientific adapter, validation,
native policy and authoritative criterion wording remain unchanged and pinned.
The private `native_contract.v1.json` and `production_issuance.v1.json` bind the
current issuance. Its historical release hold is superseded by the separately
authorized operational waiver in `results/reports/human_release_v1/readiness.json`.
Do not regenerate the package or modify the approved study configuration to
implement this waiver. Production human import and study unblinding still require
their separate later authorizations.

For the historical disposable synthetic native test, follow
`results/tests/human_native_v6/MANUAL_ACCEPTANCE.md`. Its stage/import commands use
`python3 -B -m llm_experiments.human_native`; imports retain exact submission bytes,
validate all scientific fields with the unchanged validator, and use the same
semantic duplicate snapshot and append-only ledger as the original importer.
Explicit `--finalized` is required before a trusted import. Staging creates no
receipt and does not assert independent finalization. Blank/unassessed fields are
not converted into valid unresolved assessments. Supported unresolved assessments
remain valid incomplete records with no status; invalid records block unblinding.

Unblinding remains a separate, explicit `--authorized` step through the original
trusted workflow. Original response associations and human/targeted populations
are restored only after validation and authorization. Do not run it for actual
study responses during acceptance. Masters and confirmed/adjudicated labels are
never populated automatically.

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

Historical sample-only synthetic controls had 19 new responses (127 criterion
rows) after 38 synthetic responses (251 rows). Those are fixture counts, not the
approved production scenario. The approved ordinal/mandatory production extension
is 16 new responses and 103 rows, for 91 unique responses and 645 rows overall. The actual supplement can be
smaller if targeted review already included some nested-sample responses. It can
be empty. Never resend an already assigned response merely to label it a 15%
sample member; membership is private analysis metadata.

The following legacy command documents the pinned workflow. Current supplement-
aware extension must first obtain the versioned context and use existing
`extend_context`; do not assume this legacy CLI consumes revision-2 confirmations.
A separate extension decision/rationale and final reviewer approval remain required:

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

The historical 2026-12-01 submitted synthetic native file is **not accepted for trusted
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


## Current native serialization policy (2026-12-02)

The source and compiled streams in the old native save are byte-identical. The
18 logical VBA streams differ only in PROJECT GUID and encoded CMG/DPB/GC values;
these decode to the same protection/password/visibility state. CFB allocation and
storage timestamps also changed. The versioned adapter compares all non-PROJECT
streams exactly, including compiled/performance caches and module-directory bytes,
and compares narrowly normalized PROJECT semantics with validated decoding.
It rejects changed source, compiled cache, module inventory, protection state,
macro assignments, executable named ranges, dependencies or content types. It
never accepts arbitrary VBA changes or relies on source-only comparison.
The Microsoft specification references and full audit are in
`results/reports/human_ready_v1/REPORT.md`.

The original pinned byte-exact importer is unchanged. Fresh native-contract
issuances use `human_native`; a temporary verification-only view substitutes the
already-proven-equivalent VBA binary so the original immutable-cell/formula guard
can be reused. No submitted sheet is repaired or normalized, and the exact
original submission is archived. Code/policy changes require a fresh versioned
issuance, never patches to old private hashes.

All populated RE/VC rows are checked for exactly one correct literal status list.
Effective per-cell dropdowns and conditional formatting must match issuance,
allowing only equivalent native grouping/revision UIDs/style renumbering. The
old native G5:G7 rules still fail; they were not silently repaired. The template
and original generator were already correct. The operation that overwrote those
three definitions is unrecorded; there is no basis to blame native serialization
or assert a specific user action. Use dropdowns or Paste Special Values only.
The scientific validator independently rejects RE-only statuses on VC rows even
when a pasted value bypasses Excel validation. Available cached classifications
are checked against deterministic aggregation; no cache is treated as a native
calculation proof when unavailable.

The new test has 14 synthetic responses, 92 criterion rows, two fictional
responses per original task, seven manual-entry targets and explicitly labelled
programmatic controls. The exact checklist separates partial/unresolved staging
from successful complete finalization. A rendered or programmatic positive
control is not native Excel acceptance. Shared/coauthoring behavior also remains
subject to an actual native shared-copy test.

The v6 native submission has now passed these checks and its finalized import,
as recorded in `results/reports/human_accept_v6/acceptance.v1.json`. Seven entries
were manually entered according to the fixed synthetic checklist, not independently
invented scientific judgments. All other 85 programmatic criterion records stayed
unchanged. The received native workbook and original issuance are preserved.
The lower-level parser's `native_excel_compatibility_verified: false` and issuance
contract's original false acceptance flag are not global study status; they are
retained verbatim. The separate acceptance record combines the researcher's native
UI attestation with independently verified artifact/import evidence. The versioned
six-import loader checks import/execution gates only; its historical pending-native
flag is likewise not overwritten by this acceptance. Consult the current acceptance
record and researcher-assignment approval before final generation. Changes to the
template, pinned implementation or layout require renewed compatibility review.
