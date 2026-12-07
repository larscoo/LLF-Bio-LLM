# Standalone Codex scientific review infrastructure

This is an offline infrastructure workflow for Rubric v2.0. It does not call an
LLM, choose judge models, produce scientific ratings, or change original runs,
datasets, the scientific prompt, or macro-enabled master workbooks.

The authoritative scientific contract is
`llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt`, copied
byte-for-byte to each package as `judge_prompt.txt`. The earlier
`rubric_v2_0_judge.txt` and `python -m llm_experiments.judge` preparation workflow
remain historical drafts; use the standalone workflow below for the final study.

Infrastructure v1.1 applies the finalized [response eligibility policy](response_eligibility.md).
The previous `results/reviews/rubric_v2_standalone` distribution remains immutable;
the active distribution is `results/reviews/rubric_v2_standalone_v1_1`.
There are 352 eligible responses and 68 exclusions among 420 attempted tasks,
giving 704 expected reviews across two judges. Eligibility is decided privately
from original availability/parsing/evaluation metadata, independent of scientific
explanation quality. Incorrect final answers remain eligible when complete.

The separate [technical smoke distribution](../results/reviews/rubric_v2_smoke_test_v1_0/README.md)
provides two seven-response packages from historical development Run 2, using the
same frozen scientific material/tools with batch size 3 (3, 3, 1). Its private
execution guide/checklist documents the intended Astra/Sol High configurations
and controlled batch stops. Actual model configuration and both real Codex
sessions remain to be verified by researchers. No smoke review contributes to
the main population or scientific metrics, and no scientific outcome is used for
calibration. The main batch size stays 10.

## Sources and versioning

`dataset_pipeline.rubric_v20.build_catalog()` extracts criterion descriptions,
conditions, dimension-specific status lists, scientific methodology and stored
aggregation formulas from `docs/Review_Template_Rubric_v2_0_Macro.xlsm`.
`load_catalog()` fails on any unsynchronized workbook drift. Rebuild the derived
catalog only after an authorized template revision:

```sh
python3 -m dataset_pipeline.rubric_v20
```

The owner's saved transcription revision is used verbatim: RE-T2/RE-T3 and
VC-T2 cover coding and template strands, both orientations, all with `always`
applicability. Existing solvers/features already supported these cases. This
does not change the original v1.x datasets or their historical rubric bindings.
Both v1 catalogs remain unchanged. The study freezes the exact source/catalog
hashes in addition to the rubric's version number, because the template retains
the label 2.0 after the explicitly authorized corrections.

The shared deterministic aggregation remains blank-first: any null assessment
gives `no status` before errors; Incorrect or RE Missing gives `incorrect`, then
RE Mostly incorrect, then RE Mostly correct, then Correct; all Not applicable
gives `no status`. Stored aggregate labels use the workbook's lowercase spelling.
The binary mapping groups correct/mostly correct and incorrect/mostly incorrect;
`no status` maps to null. Flags and out-of-rubric errors do not override this.

## Generate a fresh frozen distribution

From the repository root:

```sh
python3 -m llm_experiments.judge_standalone --output results/reviews/rubric_v2_standalone_v1_1
```

The delivered directory already exists; the command deliberately refuses to
overwrite it. For a reproduction, choose a new output path. The default
configuration is `llm_experiments/judge_standalone_config.v1.1.json`; a separately
reviewed configuration can be supplied with `--configuration FILE.json`.
It identifies the previous frozen distribution as the authoritative source of
unchanged human sample selections. Seed, selected IDs and nested subset definitions
are checked and copied, then response eligibility is applied without redrawing.
The two judge model identities and unknown version/reasoning/environment fields
are null, not guessed. Batch size defaults to 10; both judges receive the same
batch size and canonical task order. Changing frozen scientific material or batch
configuration requires a new distribution, not editing issued packages.

The authoring step uses the bundled Node/artifact runtime to create three clean
values-only `.xlsx` files, then copies each byte-identically to the second judge
slot. No `.xlsm` writer is used. Outside this desktop runtime, supply the bundled
executable and library location explicitly:

```sh
python3 -m llm_experiments.judge_standalone --output results/reviews/reproduction --node /PATH/TO/BUNDLED/bin/node --node-modules /PATH/TO/BUNDLED/node_modules
```

Python review tools require Python 3.10+ and standard library only. XLSX authoring
requires `@oai/artifact-tool`; reviewing, validating and scientific verification
do not. Original master input columns A:F/O are checked against stored task and
response records; full-run selection uses the existing campaign catalogue and
recorded model metadata. Multiple eligible runs fail explicitly.

```text
results/reviews/rubric_v2_standalone_v1_1/
  private/                          NEVER deliver to reviewers
    experiment_manifest.json
    freeze.json
    configuration.json
    response_eligibility.jsonl
    eligibility_summary.json
    completion_conditioned_metrics.json
    session_metadata.template.json
    human_validation_sampling.json
    human_validation_10_percent.jsonl
    human_validation_15_percent.jsonl
    previous_review_overlap.json
    reference_information.jsonl
    authoritative_rubric.v2.0.json
    source_preservation.json
    input_verification.json
    transcription_verification.json
    blinding_limitations.json
  judge_review_packages/
    judge_a/candidate_01/            one isolated chat/workspace
    judge_a/candidate_02/            one isolated chat/workspace
    judge_a/candidate_03/            one isolated chat/workspace
    judge_b/candidate_01/            one isolated chat/workspace
    judge_b/candidate_02/            one isolated chat/workspace
    judge_b/candidate_03/            one isolated chat/workspace
```

Each individual package includes README, unchanged scientific prompt, separate
operational instructions, frozen rubric/methodology/schema, the same 140 factual
references, one candidate input in JSONL and XLSX, portable validator/batch tools,
unchanged required solvers, deterministic verification utility and empty outputs.
No symlinks, main-repository imports, candidate final-answer fields, correctness,
ratings, private model mapping or human selection are included. Original full task
IDs and public explanation strings are preserved. The XLSX's complete input
column uses lossless JSON. Candidate inputs contain only eligible responses:
140, 133 and 79 per model, identically across judge slots for that model.
Excluded responses have no review records, statuses, classifications or pending
review slots. Shared references still cover all 140 original task IDs. All stored
workbook parts are inspected for unexpected sheets, values, formulas, comments,
macros, external relationships and candidate identity in properties. Explicit
identity-bearing original explanation text is never edited; possible disclosures
are reported privately. A neutral alias is not a model anonymization guarantee
if explanation text itself discloses identity.

Package hashes cover frozen content, including utilities. Keep the private
`freeze.json` and experiment manifest in a trusted researcher-controlled location.
These hashes detect drift and mix-ups; they are not digital signatures or proof
of a reviewer model's identity. The researcher controls the actual isolated chat
access and records the selected model and available execution metadata honestly.
Scientific JSONL content, task order and sampling reproduce deterministically.
The artifact runtime may serialize equivalent XLSX files with different archive
internals on a later build; each issued distribution records its actual hashes,
and both judge slots receive byte-identical copies within that distribution.

## Technical checks and isolated operation

Verify the generated distribution (new report path required):

```sh
python3 -m llm_experiments.judge_import verify --experiment results/reviews/rubric_v2_standalone_v1_1 --output results/reports/standalone_judge_implementation/distribution_check.json
```

Copy **one individual package directory**, not the parent distribution, into a
fresh isolated workspace/chat. Do not provide the main repository. Read its
`review_instructions.md`. From that package directory:

```sh
python3 tools/validate_reviews.py verify-package
python3 tools/validate_reviews.py next-batch
python3 tools/scientific_verification/verify.py ORIGINAL_FULL_TASK_ID
python3 tools/validate_reviews.py validate --reviews review_outputs/submission_001.jsonl --report review_outputs/check_001.json
python3 tools/validate_reviews.py ingest --reviews review_outputs/submission_001.jsonl
python3 tools/validate_reviews.py next-batch
python3 tools/validate_reviews.py completion --report review_outputs/completion.json
```

Do not execute the review commands with real scientific ratings until authorized
for the technical smoke test/main experiment. The implementation tests use only
synthetic assessment fixtures in temporary directories. They do not optimize
review behavior or use human ratings as calibration targets.

The reference lookup recalculates existing solver evidence and features and
checks them against the frozen record. For alignment it can additionally verify
an arbitrary candidate's two aligned strings and claimed score, accepting any
valid optimum. The capped optimal-path count means one or at least two, not an
exhaustive list. No solver tool assigns an RE or VC rating.

## Structured output v2.1 and incomplete assessments

Rubric version remains 2.0; the **review schema** is 2.1. Preserved criterion field
names include `criterion_id`, `status`, `justification`, `evidence_quote`,
`checked`, `reviewer_note`. Added fields preserve exact dimension/description/
condition, task applicability, explanation-dependent VC applicability, manual
flags/reasons, additional task-level errors and actual tool calculations.

RE statuses: Correct, Mostly correct, Mostly incorrect, Incorrect, Missing,
Not applicable. VC statuses: Correct, Incorrect, Not applicable. Null is a
technical unassigned value, never a new rubric status. Null requires a specific
justification, incomplete indicator and manual review reason. Resolved statuses
require `checked="ja"`. RE Incorrect requires an additional manual flag. VC claim
absence can be Not applicable even when task applicability is true; applicable
RE cannot become inapplicable merely because content is missing.

Verbatim quotes are checked against the exact original explanation. Incorrect
requires a nonempty literal quote; additional errors require literal evidence,
description, independent verification and a manual flag. Tool logs identify
tool/calculation/input/result and may be empty when no tool was executed. The
validator cannot establish scientific truth, adequacy of a justification, actual
unobserved tool execution, or English-language quality from structural checks.
These remain reviewer responsibilities/manual adjudication concerns.

Unresolved reviews are structurally valid but scientifically incomplete and are
retained. They never become completed classifications. Invalid records are also
retained, with explicit errors. An append-only raw archive and exclusive accepted
files support resumption. Existing records are not silently replaced; explicit
single-record revisions require the exact old file hash and are limited to
incomplete assessments, whose previous version is archived. Completed reviews
cannot be changed by this tool. A stale writer lock after interruption requires
inspection and explicit operator recovery. Shared-chat batching does not prove
statistical independence of individual judgments.

## Trusted import, aggregation and controlled Excel handoff

Keep returned packages separate from trusted originals. Create one private
execution metadata JSON for each of the six sessions using the private template;
fill known judge model/version, reasoning configuration, environment, permitted
tools, session ID and timestamps. Leave unavailable details null. Do not edit
the frozen scientific manifest to record session events.

```sh
python3 -m llm_experiments.judge_import import --experiment results/reviews/rubric_v2_standalone_v1_1 --package-id judge_a_candidate_01 --returned-package /PATH/TO/RETURNED/INDIVIDUAL_PACKAGE --execution-metadata /PRIVATE/PATH/SESSION.json --output results/reviews/imports/judge_a_candidate_01
python3 -m llm_experiments.judge_import aggregate --experiment results/reviews/rubric_v2_standalone_v1_1 --imported results/reviews/imports/judge_a_candidate_01 --output results/reviews/imports/judge_a_candidate_01/aggregations.jsonl
python3 -m llm_experiments.judge_import export-excel --experiment results/reviews/rubric_v2_standalone_v1_1 --imported results/reviews/imports/judge_a_candidate_01 --output results/reviews/imports/judge_a_candidate_01/excel_ready
```

Import authenticates the assigned package against the private manifest, rechecks
all frozen hashes using trusted repository code (never executing returned tools),
archives every original output file, revalidates accepted current records,
reports raw invalid/duplicate submissions, and writes validated scientific JSONL
separately. Model/run identity is restored only from private metadata. Missing,
invalid, duplicate, unresolved and completed counts remain distinct. A duplicate
assessment snapshot is rejected even under a fresh output directory; later
changed snapshots remain separate imports. An immutable receipt is kept in the
private distribution's `import_history/` directory. Use one current import per
assigned package in subsequent comparisons; no silent merging of revisions.

Aggregations are provisional deterministic results, not human-confirmed labels.
The trusted shared aggregator runs only after validation; null takes precedence
over negative ratings. Additional errors/manual flags remain separate. Historical
imports are not silently reinterpreted if the active rubric or implementation
changes; the tool fails until explicit version handling is provided.

Excel output is an **import-ready intermediate**, not a tested native `.xlsm`
writer: `worksheet_rows.json` (lossless), `worksheet_rows.tsv` (convenience),
manual/error/tool sidecars, and an export manifest. A:K rows follow existing
review worksheet conventions. Do not open TSV as executable formulas; import all
free text as text. Full task/criterion keys must be matched, never row position.
Unresolved statuses stay null/blank. No reviewer sheet is automatically selected:
LLM judge slots are not implicitly the human A/B reviewer slots. Transfer only
into an explicitly approved empty destination in a **disposable native Excel
copy** and verify metadata, VBA, formulas, formatting, dropdowns and save/reopen
before any production transfer. Researchers synchronize master rubric metadata
manually; generation reads and checks masters without modifying them.

## Human validation and later disagreements

Seed 42, algorithm `matched-stratified-nested-1.0`: for each of the seven fixed
task categories, sort the 20 full IDs and shuffle once with Python
`random.Random(42)`; take the first two/three. All candidate models and both
humans use the same IDs. Ten percent is 14 IDs / 42 nominal candidate records;
15 percent is 21 IDs / 63 nominal candidate records. The former is contained in
the latter. Neither set is selected as the final workload automatically.
Assignments remain identical across models; excluded responses are removed from
review inputs, without replacement. Eligible workload per human reviewer is
14 + 14 + 10 = 38 for the 10% assignment, and 21 + 21 + 15 = 57 for the 15%
assignment. Private manifests retain every selected ID, excluded membership and
eligible workload by model/task type; judges cannot access these selections.

Private sampling manifests include the full randomized ordering, seed, dataset
hash, selected IDs, run mapping, subset membership, descriptive **stored** answer
correctness and prior review/development overlap. No sample is redrawn based on
outcomes or previous exposure. Off-repository exposure cannot be ruled out.
Human selections and metadata never enter the judge packages.

After both independent reviews exist, targeted criterion disagreements and
unresolved pairs can be exported separately, without modifying random samples:

```sh
python3 -m llm_experiments.judge_import disagreements --experiment results/reviews/rubric_v2_standalone_v1_1 --imported /PATH/TO/IMPORT_A /PATH/TO/IMPORT_B --output /NEW/PRIVATE/PATH/disagreements.jsonl
```

No disagreement sample was generated during implementation. The utility never
automatically adjudicates a disagreement.

## Eligibility-conditioned scientific metrics

The trusted eligibility inventory covers all 420 original records, including
overlapping exclusion reasons and recorded failure metadata. Completion means
an evaluable answer, established Boolean correctness and a nonempty public
explanation. It is independent of whether that answer is correct. A conclusive
incorrect alignment remains eligible even when the evaluator supplies a diagnostic
explaining its rejection. No response is repaired, reparsed or newly inferred.

```sh
python3 -m llm_experiments.judge_import metrics --experiment results/reviews/rubric_v2_standalone_v1_1 --output /NEW/PRIVATE/PATH/scientific_metrics.json
```

Optional `--imported IMPORT_A IMPORT_B ...` uses one current validated import per
package to add judge-specific deterministic classifications. Eligibility filtering
precedes every calculation. RCR is eligible / attempted (140 attempted per model).
Scientific Answer Accuracy is stored correct / eligible. Historical benchmark
scores are unchanged and use their original denominators; do not substitute them.
CAEER and Strict CAEER reuse the existing workbook-compatible helper and its
answer-correct, completed four-way-classification denominator. Without reviews
both are null with denominator zero; no explanation classifications are invented.
Unresolved eligible criteria still yield `no status` and do not enter that
denominator. Excluded responses never become `no status` or any rubric rating.
All metric records state numerator, denominator, excluded-response count and
pending-classification counts where relevant. Scientific quality is conditional
on successful completion and can suffer selection bias, especially with different
completion rates and eligible task compositions across models.

## Readiness

Infrastructure checks pass only for preparation and synthetic processing. The
two different judge models/configurations remain to be selected, actual session
isolation must be set up by the researchers, and a technical Codex smoke test is
still required. The handling decision for 68 ineligible responses is finalized:
they are excluded from all scientific reviews and quality calculations, retained
only in the private inventory and the attempted-task RCR denominator. The
current template's inherited dropdown/formatting findings do not affect the
values-only judge inputs, but must be
considered before Excel transfer. No main evaluation has begun or been declared
ready. See the implementation report for exact delivered counts and test results.
