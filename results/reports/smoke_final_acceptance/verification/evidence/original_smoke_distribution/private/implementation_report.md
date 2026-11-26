# Standalone technical smoke-test package implementation report

Distribution version 1.0; source main infrastructure v1.1; eligibility policy
1.0; Rubric v2.0; scientific review output schema v2.1.

## Outcome and scope

Two isolated packages contain the same seven eligible historical candidate
responses, one per bioinformatics task type. Batch size is 3, with expected
batches 3, 3 and 1. This is preparation and automated infrastructure verification
only: **no actual scientific reviews, Codex smoke sessions, inference,
calibration, agreement/CAEER/quality-rate analysis or main evaluation were run**.

| Slot | Exact package path | Content SHA-256 |
| --- | --- | --- |
| judge_a_smoke_test | `/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/results/reviews/rubric_v2_smoke_test_v1_0/judge_a/smoke_test` | `f41ef5cdb21595f1327bd592edeedfd203ac181821cce83870abbc66d1e05471` |
| judge_b_smoke_test | `/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/results/reviews/rubric_v2_smoke_test_v1_0/judge_b/smoke_test` | `f41ef5cdb21595f1327bd592edeedfd203ac181821cce83870abbc66d1e05471` |

Deliver only the assigned individual directory to each fresh isolated Codex chat.
Never deliver the parent distribution, private manifests, main repository or the
other judge's package. Packages have no outside imports, symlinks, credentials,
raw run directories, original model/run identifiers, human labels or other
reviewer results. Review outputs are initialized empty.

## Existing implementation reused unchanged

The scientific prompt, rubric, methodology, output schema and all tools are
copied from the verified issued main package. The standalone validator, batch
persistence/resumption, reference solver implementations, trusted import,
deterministic aggregation and Excel-ready export are the main implementation,
not a simplified smoke-specific review engine. Existing private eligibility and
reference-export helpers verify the selected original responses/evidence. The
clean Excel input is authored with the same bundled artifact-tool builder and
exactly matches the JSONL source; both judge copies are byte-identical.

New code only orchestrates smoke selection/packaging and supplies researcher
session-control documentation: `llm_experiments/judge_smoke.py`,
`judge_smoke_config.v1.json`, `tests/test_judge_smoke.py`, and three templates under
`docs/templates/judge_smoke_*.md`. Existing frozen implementation files and the
main distribution are not edited. The usual `judge_import` command operates with
a separate compatible smoke experiment manifest, distinct package identities
and private smoke-only output paths. Main package provenance checks reject these
packages/imports; no main review counts or scientific metrics include them.

## Historical selection and provenance

Source model (private): `qwen/qwen3-8b`.
Source directory: `results/runs/qwen3-8b/smoke`.
Recorded original run ID: `20261015T091903Z-b6a13494` (historical Run 2).

Selection procedure: `historical-development-seven-1.0`. Retain this existing
historical seven-task development run after verifying recorded run identity,
one response per task type, current availability requirements and original
task/reference joins. Canonical task-type order determines batches. No
explanation classification, historical rating, expected judge agreement,
correctness value or anticipated scientific difficulty enters selection. Known
historical human labels are not loaded or exposed to judges.

| Order | Task type | Original full task ID | Batch |
| ---: | --- | --- | ---: |
| 1 | transkription | `transkription-187c0c81777b3340` | 1 |
| 2 | hamming | `hamming-0139d9cf8dba4102` | 1 |
| 3 | translation | `translation-5230dd454e323691` | 1 |
| 4 | motivsuche | `motivsuche-4d18b041598645ff` | 2 |
| 5 | alignment | `alignment-5ff45ef7446eb52e` | 2 |
| 6 | phylo_distanz | `phylo_distanz-19cda1e476ea53b3` | 2 |
| 7 | phylo_verwandtschaft | `phylo_verwandtschaft-2bfa4e9d2956b541` | 3 |

All seven have an evaluable stored answer, established stored correctness and a
nonempty original public explanation. Incorrect final answers remain eligible.
No explanation is edited, shortened, reconstructed, repaired or generated. All
original questions, inputs, full IDs and public strings match source records
exactly. Eligibility and original file hashes are recorded in task_selection.json
and response_eligibility.jsonl; full raw source artifacts remain unchanged.

These seven task IDs also exist in the main dataset (7/7 task-ID overlap), but
the historical generating-model/run responses are outside the three-model final
response population (0 response-identity overlap). Neither the 10% nor 15% human
validation selection includes any of these seven IDs. Detailed per-candidate
eligible-ID overlaps are recorded privately. No main population or sample is
altered/redrawn. Task familiarity from historical development remains a limitation;
it is not calibrated away or used to modify the scientific instructions.

The original tasks, inputs, questions and factual features match the current
verified dataset. The revised transcription criteria apply consistently. Existing
reference solvers reverify all seven gold answers/evidence/features against
stored data and the main reference artifact. The seven-record reference subset
contains complete evidence, including alternative optimal alignment acceptance,
and no candidate-specific conclusions or expected ratings. No new scientific
algorithm or LLM reference explanation was introduced. No fallback or synthetic
replacement of historical tasks was needed.

## Prompts, operational changes and hashes

Only one direct TXT file was found in results/reviews: `Initial Judge Prompt.txt`.
Its text is the standardized session-start instruction: read/verify the supplied
material, follow scientific/operational rules, process assigned tasks in the
prescribed order/batch size, persist batches and produce a technical report.
It is copied unchanged as initial_prompt.txt and remains distinct from the
unchanged scientific judge_prompt.txt. Multiple direct TXT files cause generation
to stop and report ambiguity rather than pick one arbitrarily.

| Material | SHA-256 |
| --- | --- |
| Initial prompt | `b7094d59d46e9579fbfca8d5420f07e3235ad6cce0dc26f672290f7d6b5db544` |
| Scientific prompt | `f10a4520425048e7de84d8998316a50bfc47805fa1aee8c92d838e0cba5898d3` |
| Rubric | `004cfd33d069a309108d13146632d56abac8f57abf7756c9286470e0ef377df4` |
| Reference subset | `8a19533b35a0344c13efe0ce7fadef752af65a743905a8c633ee6ce1aad65357` |
| Output schema | `a1aea5e3d01e90e3bafc3f50fee07c7a93849c0d13e655828136ec1f64b5c663` |
| Smoke operational instructions | `b7093c22e70dcdd24d2c6db9cee512b4f9caf61bb6553691fb7ef045f260ebde` |

The initial prompt is compatible with the scientific/operational contract.
Its general instruction to process assigned tasks does not itself request the
first-batch pause. The smoke operational preamble and separate researcher message
therefore explicitly require one batch per request and a stop after persistence.
Neither prompt is changed or merged. The main operational source remains
unchanged; the smoke copy has only technical adaptations: the pause gate,
manifest batch size 3, an explicit web/network prohibition, and replacement of
the baseline's unselected-model sentence with private researcher assignment.
No criterion, status, scientific reasoning rule or threshold changes.

Every frozen file and package manifest hash is recorded. Both judge packages
have identical scientific/data/tool/operational inventories; only package identity
and judge slot in package manifests differ. New XLSX builds may have different
archive internals despite equivalent cell values; each issued build is frozen by
its actual hashes and both judges get byte-identical copies within the build.

## Blinding and intended versus actual configurations

Private intended configurations are GPT-6.2 Astra / High for A, GPT-6.2 Sol / High
for B, both in Codex, separate sessions, package-local deterministic tools allowed,
external LLMs/web prohibited. Actual model/version/reasoning/environment/session
fields are null and verification flags are false until researchers observe and
record actual settings. **Model availability and execution settings have not
been independently verified.** Do not infer actual settings from intended ones.

No intended or actual judge model identity appears in scientific instructions,
candidate inputs or package metadata. Candidate model/run identifiers and
final-answer correctness are private only; separate candidate answer fields and
historical ratings are absent. The source explanation identity scan found
0 potentially explicit identity-bearing explanations; any IDs
are recorded privately without changing original text. Task IDs and scientific
content can still support stylistic/familiarity inference; no perfect model
anonymity claim is made. Actual filesystem/network enforcement is a researcher
setup responsibility, not established by instruction text alone.

## Execution, stopping and continuation

See [execution_guide.md](execution_guide.md) for the full six-stage protocol and
exact commands rendered for this distribution. It includes:

1. Copy one package into each fresh external workspace; select intended model
   and High effort manually; configure/record actual isolation and network state.
2. Read both separate prompts, methodology, rubric/schema/manifest; verify the
   package and seven task/reference joins; run local deterministic verification.
3. Submit unchanged initial_prompt.txt with the standardized first-batch-only
   operational message; validate/persist three records, verify four pending, stop.
4. Resume the same session/workspace, preserving saved hashes and unresolved
   records; continue only the next three, stop; then explicitly request the last one.
5. Produce completion.json: seven accepted unique assigned IDs, no missing or
   duplicate accepted IDs, complete/incomplete counts separate, flags/errors
   retained. Valid unresolved scientific outcomes do not fail this technical test.
6. Return each complete package privately; use the unchanged trusted importer,
   aggregator and Excel-ready exporter with the smoke manifest and smoke-only paths.

The [acceptance checklist](acceptance_checklist.md) covers isolation, blinding,
prompt loading, rubric/reference/tool access, output/evidence validation,
persistence, resumption, completion, trusted import, aggregation, export and
provenance. Scientific agreement, positive ratings and scientific resolution are
not acceptance conditions. No smoke data is transferred to master workbooks.
Excel output remains a validated intermediate, not a new native .xlsm writer.

## Automated verification and remaining real-session checks

The generation checks passed: two self-contained seven-task packages, identical
judge material, exact main scientific/tool files, eligible original inputs,
clean values-only Excel/JSONL agreement, and 592 protected files
unchanged. See [distribution_check.json](distribution_check.json).

Regression command:

```sh
python3 -m unittest discover -s tests
```

For this issued delivery, final observed test results are recorded separately in
[automated_test_results.json](automated_test_results.json). Package generation
itself does not run real Codex sessions or generate scientific test judgments.
Fresh reproductions require running the test suite separately; do not assume a
past test result covers a changed build.

Synthetic fixtures use synthetic explanation text and task IDs, separate from
actual outputs, to test unresolved assessments, RE Incorrect flags, additional
errors, missing/duplicate criteria, bad statuses/quotes, duplicate tasks,
interrupted storage/recovery, unassigned IDs, 3/3/1 batches and trusted
import/aggregation/export for both slots. No genuine judge output is altered or
manufactured to create edge cases. The actual output directories remain empty.

## Reproduction and readiness

From the repository root, choose a fresh output path:

```sh
python3 -m llm_experiments.judge_smoke --output results/reviews/rubric_v2_smoke_test_v1_0_reproduction
```

See execution_guide.md for exact verification, batch validation/ingest,
continuation, completion, import, aggregation and export commands. All source
main-distribution version/hash, task/eligibility/reference provenance, prompt/
rubric/schema/operational hashes, intended settings, actual metadata templates,
batch order and package hashes are frozen in the private manifests. Main batch
size remains 10; smoke batch size 3 is an intentional technical difference.

The packages are prepared for the two researcher-controlled technical smoke
sessions, subject to manual model availability/settings and isolation setup.
**The actual smoke test has not passed or even been executed.** It must succeed
in both real Codex sessions before declaring it passed or the main evaluation
ready. No calibration or scientific outcome optimization is authorized.
