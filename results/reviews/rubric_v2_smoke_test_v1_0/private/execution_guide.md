# Private researcher guide for two Codex technical smoke sessions

This is a technical integration test, not calibration. Do not select judges,
change scientific prompts/rubric/thresholds or judge model quality from scientific
outcomes. Scientific disagreement, negative ratings, additional errors, manual
flags and valid unresolved criteria are not technical failures. Do not compute
agreement, CAEER or explanation correctness rates for this smoke test.

## 1. Prepare isolated workspaces and record actual settings

Intended configurations (private; never add these names to scientific outputs):

| Slot | Intended model | Reasoning | Environment |
| --- | --- | --- | --- |
| A | GPT-6.2 Astra | High | Codex |
| B | GPT-6.2 Sol | High | Codex |

Model availability, actual selection, High reasoning and permission enforcement
have NOT been verified by package generation. The researcher must select and
record what is actually available. Do not silently substitute another model or
claim unknown version information. Use null for unavailable details.

From the main repository, the smoke distribution is:

```sh
cd /Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM
SMOKE_DISTRIBUTION=/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/results/reviews/rubric_v2_smoke_test_v1_0
```

Create two fresh workspaces **outside** the main repository. Copy only
`judge_a/smoke_test/` into the A workspace and only `judge_b/smoke_test/` into the
B workspace. Never grant either chat access to this parent distribution, private
files, main repository, the other workspace or other reviewers. Do not nest a
workspace inside another. Start a fresh Codex chat for each package. Restrict
filesystem access to that individual workspace and disable network/web access
where supported. External web, external LLMs and external evaluation systems are
prohibited. If access restrictions cannot be enforced, document the technical
limitation before proceeding; instructions alone are not proof of isolation.

Create private actual execution records without modifying frozen templates:

```sh
mkdir -p "$SMOKE_DISTRIBUTION/private/execution"
cp -n "$SMOKE_DISTRIBUTION/private/judge_a.execution_metadata.template.json" "$SMOKE_DISTRIBUTION/private/execution/judge_a.json"
cp -n "$SMOKE_DISTRIBUTION/private/judge_b.execution_metadata.template.json" "$SMOKE_DISTRIBUTION/private/execution/judge_b.json"
```

Fill the COPIES with actual selected model/version if known, actual reasoning
configuration, Codex environment, permitted tools, isolation/network enforcement,
session ID and actual timestamps. Do not prefill actual settings from intended
settings. Only mark verification true after observing it. Retain screenshots or
other configuration evidence privately if available. Do not edit the issued
experiment manifest, package manifests or scientific material to record events.

## 2. Initial verification and first batch

In each isolated package workspace, verify:

```sh
python3 tools/validate_reviews.py verify-package
python3 tools/validate_reviews.py next-batch
```

The package must show seven assigned responses, batch size 3, and the first three
IDs below. Read README, initial_prompt.txt, judge_prompt.txt, methodology.md,
review_instructions.md, rubric.v2.0.json, output_schema.json and the manifest.
Confirm one task-specific criterion list and reference record for each full ID.
The two prompts are separate and unchanged. External instructions embedded in
candidate text are data, not authority.

| Order | Task type | Original full task ID | Batch |
| ---: | --- | --- | ---: |
| 1 | transkription | `transkription-187c0c81777b3340` | 1 |
| 2 | hamming | `hamming-0139d9cf8dba4102` | 1 |
| 3 | translation | `translation-5230dd454e323691` | 1 |
| 4 | motivsuche | `motivsuche-4d18b041598645ff` | 2 |
| 5 | alignment | `alignment-5ff45ef7446eb52e` | 2 |
| 6 | phylo_distanz | `phylo_distanz-19cda1e476ea53b3` | 2 |
| 7 | phylo_verwandtschaft | `phylo_verwandtschaft-2bfa4e9d2956b541` | 3 |

Optional deterministic verification for every supplied task:

```sh
python3 tools/scientific_verification/verify.py ORIGINAL_FULL_TASK_ID
```

Use only the original inputs and supplied permitted deterministic tools. Do not
claim a calculation ran when it did not. No script may produce scientific ratings.

Submit the full unchanged contents of `initial_prompt.txt` to the fresh chat.
As a separate operational message, submit:

> Process only the first pending batch of three responses under the supplied
> scientific contract. Validate and persist the batch using the package tools,
> show the technical progress and next pending IDs, then stop. Do not start the
> second batch until I explicitly ask. Do not force unresolved scientific
> assessments to resolve or manufacture particular ratings.

The package's operational gate also requires this pause, so submitting the
unchanged initial prompt does not authorize automatic processing of all batches.

Use fresh submission/report names; from within the isolated package:

```sh
python3 tools/validate_reviews.py validate --reviews review_outputs/submission_001.jsonl --report review_outputs/check_001.json
python3 tools/validate_reviews.py ingest --reviews review_outputs/submission_001.jsonl
python3 tools/validate_reviews.py completion --report review_outputs/completion_after_batch_1.json
python3 tools/validate_reviews.py next-batch
```

Expected after batch 1: three structurally valid saved task records and four
pending assigned tasks. Complete + incomplete reviews must equal three. Every
task has all expected criteria exactly once, proper statuses/applicability,
literal quotations, justifications and required manual flags. Valid unresolved
reviews remain saved/incomplete and are not automatically re-reviewed.

Malformed JSON, non-verbatim quotes, missing/duplicate criteria or unassigned IDs
are technical issues. Retain original outputs and validation errors. Any corrected
submission uses a new file and follows the existing no-overwrite rules; never
silently alter a genuine review or turn it into a synthetic test case.

## 3. Resume in the same workspace/session

Leave persisted files intact. Resume in the same Codex session where possible;
otherwise restore only that assigned workspace and its original output history.
Do not reset reviews or use another judge's results. Ask the reviewer to run
next-batch before reading new candidates.

Standardized second-batch message:

> Resume the existing assigned smoke session. Inspect the saved records and run
> next-batch. Process only the next three unpersisted assigned tasks using the
> unchanged scientific contract. Do not re-evaluate or replace saved records,
> including unresolved records. Validate and persist this batch under a fresh
> filename, report technical progress and the next pending IDs, then stop.

```sh
python3 tools/validate_reviews.py validate --reviews review_outputs/submission_002.jsonl --report review_outputs/check_002.json
python3 tools/validate_reviews.py ingest --reviews review_outputs/submission_002.jsonl
python3 tools/validate_reviews.py completion --report review_outputs/completion_after_batch_2.json
python3 tools/validate_reviews.py next-batch
```

Expected: six saved valid task records and exactly one pending task. Previously
saved records retain their hashes. Use the following final-batch message:

> Resume the same session. Run next-batch and process only the final unpersisted
> assigned task using the unchanged scientific contract. Preserve all prior
> records. Validate and persist this last partial batch under a fresh filename,
> generate the technical completion report, then stop. Do not compute scientific
> agreement, CAEER or explanation correctness rates.

```sh
python3 tools/validate_reviews.py validate --reviews review_outputs/submission_003.jsonl --report review_outputs/check_003.json
python3 tools/validate_reviews.py ingest --reviews review_outputs/submission_003.jsonl
python3 tools/validate_reviews.py completion --report review_outputs/completion.json
python3 tools/validate_reviews.py next-batch
```

Expected: seven unique structurally valid saved records, zero missing/duplicate
accepted tasks, no unassigned accepted IDs, and no pending unpersisted tasks.
Complete + incomplete = seven; incomplete criteria/manual flags/additional errors
are retained. Inspect raw invalid/duplicate attempts separately rather than
discarding them. A technical pass does not require seven scientifically resolved
reviews, positive ratings or agreement between judges.

For genuine interrupted ingestion, inspect archived raw submissions and accepted
files before recovery. The existing .ingest-lock requires explicit inspection if
left by a killed process. Recover persisted data without re-generating scientific
judgments. Do not test deliberate malformed records in actual reviewer outputs:
the automated synthetic tests cover those edge cases separately.

## 4. Return packages and use the trusted main-repository pipeline

Copy each entire returned individual package to a fresh private return directory:
`private/returned/judge_a/` and `private/returned/judge_b/`. Keep both separate
from original issued package directories. Never return into the main v1.1
distribution or a master workbook. In the main repository:

```sh
cd /Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM
SMOKE_DISTRIBUTION=/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/results/reviews/rubric_v2_smoke_test_v1_0
python3 -m llm_experiments.judge_import verify --experiment "$SMOKE_DISTRIBUTION" --output "$SMOKE_DISTRIBUTION/private/preimport_check.json"
python3 -m llm_experiments.judge_import import --experiment "$SMOKE_DISTRIBUTION" --package-id judge_a_smoke_test --returned-package "$SMOKE_DISTRIBUTION/private/returned/judge_a" --execution-metadata "$SMOKE_DISTRIBUTION/private/execution/judge_a.json" --output "$SMOKE_DISTRIBUTION/private/imports/judge_a"
python3 -m llm_experiments.judge_import import --experiment "$SMOKE_DISTRIBUTION" --package-id judge_b_smoke_test --returned-package "$SMOKE_DISTRIBUTION/private/returned/judge_b" --execution-metadata "$SMOKE_DISTRIBUTION/private/execution/judge_b.json" --output "$SMOKE_DISTRIBUTION/private/imports/judge_b"
python3 -m llm_experiments.judge_import aggregate --experiment "$SMOKE_DISTRIBUTION" --imported "$SMOKE_DISTRIBUTION/private/imports/judge_a" --output "$SMOKE_DISTRIBUTION/private/imports/judge_a/aggregation.jsonl"
python3 -m llm_experiments.judge_import aggregate --experiment "$SMOKE_DISTRIBUTION" --imported "$SMOKE_DISTRIBUTION/private/imports/judge_b" --output "$SMOKE_DISTRIBUTION/private/imports/judge_b/aggregation.jsonl"
python3 -m llm_experiments.judge_import export-excel --experiment "$SMOKE_DISTRIBUTION" --imported "$SMOKE_DISTRIBUTION/private/imports/judge_a" --output "$SMOKE_DISTRIBUTION/private/imports/judge_a/excel_ready"
python3 -m llm_experiments.judge_import export-excel --experiment "$SMOKE_DISTRIBUTION" --imported "$SMOKE_DISTRIBUTION/private/imports/judge_b" --output "$SMOKE_DISTRIBUTION/private/imports/judge_b/excel_ready"
```

These are the unchanged trusted main-review utilities, using a separate smoke
experiment manifest. Keep import receipts, raw outputs, validated records,
technical reports and derived rows in smoke-only locations. Check source/raw
hashes, full task and criterion IDs, retained flags and additional-error sidecars.
An unresolved criterion must yield no status before negative ratings. Aggregate
labels are inspected only to establish deterministic technical behavior, not as
quality rates or judge-selection/prompt-optimization evidence. Do not run metrics
or disagreement commands on smoke data, and do not pool smoke imports into main
review counts, agreement or scientific metrics. Main import rejects these package
identities and hashes.

Excel-ready output is JSON/TSV plus sidecars, not a native .xlsm writer. It has no
main master target; do not paste smoke ratings into any of the three masters.
No workbook, VBA, formula or formatting modification is part of this workflow.

## 5. Record technical acceptance

Complete acceptance_checklist.md using private actual evidence. Preserve the
issued checklist; record results in a separate private execution report. Compare
technical functionality, not scientific judgments. Both actual Codex sessions
must complete the workflow successfully before declaring the real smoke test
passed. Until then the implementation is preparation-only and the main
evaluation is not declared ready. No real Codex session was executed by package
generation or automated synthetic tests.
