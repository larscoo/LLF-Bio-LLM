# Local Ollama explanation-collection pilot

The CLI now defaults to LM Studio. This guide uses explicit `--backend ollama`;
see [LM Studio setup and backend differences](lmstudio_backend.md) for that backend.

This runner reads the `datasets/pilot_v3/` files by default (or an explicitly selected historical dataset), collects an answer plus
an explicit explanation, and evaluates **only the final answer** with
`benchmark.evaluate.evaluate()`. Dataset inputs/IDs/answers, Difficulty v1.0,
The v1.1 bindings preserve the original solver evidence and answers; reference solvers are unchanged. No dataset regeneration, RAG,
tools, few-shot examples, LLM judge or explanation classification is involved.

## macOS setup and first smoke test

Install the [official Ollama Mac app](https://ollama.com/download/mac), move it
to Applications and launch it. The official [macOS guide](https://docs.ollama.com/macos)
describes installation and CLI setup; Apple Silicon is supported. Python 3.10+
and its standard library are sufficient for this repository; no pip dependencies.

Download the model while online:

```sh
ollama pull qwen3:8b
```

The model is documented at [Qwen3-8B on Ollama](https://ollama.com/library/qwen3:8b).
If the app is not serving Ollama, run `ollama serve` in another terminal and
leave it open. Do not start a second server if the app already serves port 11434.
Once Ollama and the model are installed, experiments need no internet connection.
The runner never installs, downloads or pulls a model.

From the repository root, run the seven-question smoke test:

```sh
cd /Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM
python3 -m llm_experiments.run --backend ollama --selection smoke --model qwen3:8b --temperature 0 --thinking false
```

The default seed is 42, context window 8192 tokens, maximum generated tokens
1024 and request timeout 120 seconds. These are starting settings, not hardware
benchmarks or a guarantee that no request will time out. Model loading and prompt
evaluation are included in the wall-clock duration. Temperature zero does not
guarantee identical outputs across requests, hardware or server versions.

To inspect selection/configuration **without any HTTP calls or inference**:

```sh
python3 -m llm_experiments.run --backend ollama --selection smoke --prepare-only
```

Run directories are printed by the command; default location is
`experiments/runs/<UTC-timestamp-and-random-suffix>/`. Existing run IDs are never
overwritten. You can supply `--run-id smoke-qwen3-v1`; use a new ID for another run.

## Selection and configuration

```sh
# 21 distinct tasks: easy, medium and hard per question type
python3 -m llm_experiments.run --backend ollama --selection stratified --selection-seed 42

# Full 140-question run: available only when explicitly selected
python3 -m llm_experiments.run --backend ollama --selection full

# Exact IDs, in the supplied order
python3 -m llm_experiments.run --backend ollama --selection ids --task-ids hamming-63c6d460a4d4d182

# Configurable local endpoint and inference parameters
python3 -m llm_experiments.run --backend ollama --selection smoke --model qwen3:8b \
  --temperature 0 --seed 42 --thinking false --context-size 8192 \
  --max-tokens 1536 --timeout 180 --endpoint http://localhost:11434
```

Smoke selection chooses one question per type with seeded sampling from sorted
IDs. Stratified selection chooses easy, medium and hard without replacement per
type. If a requested level is unavailable among remaining questions, it chooses
the nearest available level (easy/medium/hard in that order of distance), with
seeded tie-breaking, and records the substitution. It fails explicitly if fewer
than three distinct questions exist for any type. The current 140-question dataset
has all three levels for all seven types. Full mode selects all questions; no
full model run is executed automatically. Explicit IDs must be known and unique.

`--selection-seed` controls subset choice; `--seed` is the generation seed sent
to Ollama. They are separate. All selected IDs and the selection procedure are
saved, including requested and actual strata. Difficulty affects offline selection
and descriptive summaries only; it never appears in the model messages.

## Prompt, schema and thinking compatibility

The single shared system prompt is
`llm_experiments/prompts/bioinformatics_explanation_v1.txt`, version **1.0**.
The user message is **exactly** the question from `questions.jsonl`. Original
question Return instructions specify the **inner** answer object. The system
prompt explains that this belongs inside an outer object with exactly two keys:

```json
{"answer": {"distanz": 2}, "explanation": "A scientific justification."}
```

This is a structure-only example, not a validated instance or reference
explanation; examples are not sent to the model. The prompt requests informative
scientific justification rather than hidden reasoning traces. It contains no
rubric, difficulty, gold answers or solver evidence. The same prompt is used
for all seven types and both thinking/non-thinking models.

`schema.py` defines a versioned strict validator and exports machine-readable
JSON Schemas into every run's `response_schemas.json`. It checks exact outer and
inner keys, field types, integer/number distinctions, nonnegative Hamming counts,
positive integer motif positions, and non-whitespace explanation text. It permits
empty sequence strings and relatedness null where allowed by the answer contract.
The runtime validator also preserves the evaluator's strict JSON numeric types:
`2.0` is rejected where an integer token is required, even though generic JSON
Schema implementations may treat it as mathematically integral.
Sequence plausibility, motif ordering/completeness, score consistency and
optimality remain the existing evaluator's responsibility. There is no second
scientific evaluator and no requirement to match the stored representative alignment.

No Markdown-fence stripping, embedded-JSON extraction, scientific correction,
permissive parser, repair prompt or automatic retry is implemented. Duplicate JSON
keys and nonfinite numbers are rejected. Explanation text, including spacing, is
preserved. Decoding is **prompt-only by default**: the Ollama `format` parameter is omitted.
Optional `--structured-output json` or `schema` changes this experimental condition
and is recorded in the configuration.

The runner uses non-streaming [Ollama `/api/chat`](https://docs.ollama.com/api/chat)
and records `/api/version`, `/api/tags` and `/api/show` metadata where available.
`/api/tags` supplies the available model digest and quantization details.
[Thinking controls vary by model](https://docs.ollama.com/capabilities/thinking):

- `--thinking false` (default) or `true` uses API `think`, not a changed prompt.
  Advertised `/api/show` boolean values are checked before generation.
- For legacy metadata advertising a thinking-capable Qwen3 model, its documented
  boolean control is used and the compatibility basis is recorded. HTTP rejection
  is recorded without retry or dropping the setting.
- For advertised non-thinking completion models, false omits `think` and records
  the non-thinking capability. Unknown or incompatible controls fail explicitly
  before generation. No assumption is made that every thinking model accepts booleans.
- `--thinking auto` deliberately omits `think` and records the model default if
  advertised, or unknown otherwise. Models with named thinking levels can use
  auto; selecting specific named levels is not supported by this minimal CLI.

Seed, temperature, context and token limits are recorded as **submitted** options;
the API does not echo all effective runtime settings. API rejection bodies and
identifiable unsupported parameters are stored. An unexpected separate thinking
field is retained, with a warning if false was requested; it is not treated as the
explicit explanation or automatically assessed. The loopback endpoint accepts
localhost, 127.0.0.1 or ::1 only, disables HTTP proxies/redirects, and rejects known
cloud-backed models. Arbitrary remote/LAN endpoints are deliberately unsupported.

## Results and denominators

Each run contains:

| File | Meaning |
| --- | --- |
| `config.json` | Exact system prompt/hash/version; requested and submitted settings; dataset/source hashes; available model digest, quantization, server version; platform and Python metadata |
| `selected_tasks.json` | Selection procedure/IDs plus offline snapshots of questions, inputs and difficulty for later evaluation; no gold answers or rubric evidence |
| `response_schemas.json` | Seven task-specific outer/inner response schemas |
| `responses.jsonl` | One terminal outcome per selected request, appended and flushed to disk |
| `summary.json` | Updated counts, rates, wall-clock mean response time, type/difficulty breakdowns and execution state |
| `sessions.jsonl` | Model/server metadata and configuration diagnostics on each execution/resume session |

Every result retains raw assistant content, the raw HTTP response body and API
object where available, parsed JSON, separately stored answer and explanation,
format/schema diagnostics, timestamps, wall-clock duration, API duration/token
counts where available, and final-answer evaluator diagnostics. The available
server duration fields are nanoseconds; `response_seconds` is local wall-clock
seconds. `explanation_assessment` is always null.

| Status | Scientific final-answer classification |
| --- | --- |
| `completed` | Fully schema-valid response; `answer_correct` is true or false, from the existing evaluator |
| `invalid_response_format` | JSON parsing or outer structure failure; correctness null |
| `invalid_answer_schema` | Inner task-specific schema failure; correctness null |
| `invalid_explanation_schema` | Explanation is empty/whitespace; correctness null; this is a format-contract failure, not an Insufficient explanation label |
| `request_failed` | Timeout, transport, HTTP/API failure or interrupted unknown outcome; correctness null |
| `output_truncated` | Output limit reached; raw content and usage retained, correctness null |

`json_valid`, `format_valid`, `answer_schema_valid`, `explanation_schema_valid`
and `response_schema_valid` distinguish validation stages. A scientifically
implausible but structurally valid sequence goes to the authoritative evaluator;
it is never corrected. For this baseline, answer evaluation requires the **whole
response** to satisfy the response schema and generation to be non-truncated. Thus an empty explanation may have
`answer_schema_valid: true` but is not evaluable. Report these cases separately.

Accuracy among evaluable responses divides correct answers by responses with a
non-null correctness result. Overall final-answer success divides by **all selected
questions**, including malformed, failed and pending outputs. These rates answer
different questions and do not imply that format failures are scientifically
incorrect answers. Pending outputs and failure/status counts remain explicit.
Average response time uses completed API requests, including malformed model
outputs, and excludes requests with no completed API response. Zero denominators
produce null. Grouped difficulty results use unvalidated task-specific heuristics,
not a common calibrated difficulty scale. No explanation metrics are calculated.

## Resume and reproducibility

```sh
python3 -m llm_experiments.run --resume experiments/runs/REPLACE_WITH_PRINTED_RUN_ID
```

Resume uses the stored configuration and rejects extra CLI flags. It verifies
configuration/prompt/snapshot/source hashes and checks model digest, advertised
model metadata, server version and thinking settings before new requests. Unknown
identifiers remain explicitly unavailable; they cannot prove immutable model
identity. Changing code or model configuration requires a new run.

Recorded outcomes, including failures, are never retried automatically. A durable
`active_request.json` is written before each request. If interruption leaves an
unknown result, resume records `interrupted_outcome_unknown` and proceeds without
resubmission. Exactly-once delivery cannot be guaranteed across process/server
crashes; this policy prevents a hidden second sample. A truncated/corrupt stored
journal requires manual inspection and is never silently repaired or replayed.
An OS advisory lock prevents concurrent writers and is released on process exit.
The implementation targets macOS/Linux (`fcntl`); native Windows needs a future
lock adapter. New runs with the same selection may be used for explicit repeats.

## Offline review of historical Ollama length stops

The Ollama adapter classifies an explicit `done_reason: "length"` as
`output_truncated`, including responses whose final content happens to be valid
JSON. Truncated generations are never assigned final-answer correctness. Earlier
adapter versions incorrectly classified these as parsing failures or completed
answers. A token count alone is not used as truncation evidence.

Review completed saved runs without inference:

```sh
python3 -m llm_experiments.review_ollama --runs-root experiments/runs
# Or select one or more run directories explicitly:
python3 -m llm_experiments.review_ollama experiments/runs/YOUR_RUN_ID
```

Each review is published atomically under
`RUN/technical_reviews/ollama_truncation_v1/`: `responses.reviewed.jsonl`,
`summary.reviewed.json`, `review.json`, and a hash manifest. Existing root-level
artifacts are not rewritten. Unchanged response lines remain byte-identical;
changed records retain raw API/content/thinking, usage and parsing diagnostics.
Only status and scientific evaluability are corrected, with explicit review
provenance. No JSON repair, new model calls, explanation assessment or retry occurs.
Timeouts remain request failures; missing content alone is not truncation evidence.

Active, incomplete or locked runs are refused. Repeating a review verifies input
and output hashes and reuses the existing review; changed inputs, reviewer or
outputs cause an error rather than an overwrite. For reviewed historical results,
use the separate reviewed summary. Future runs use the corrected adapter. Source
hash protection still prevents resuming an old run after inference code changes.

## Moving the repository to another computer

Recorded absolute paths remain historical provenance and are never rewritten by
path resolution. Controlled-pilot preparation/comparison and Run 3 repair resolve
missing dataset paths against immediate directories under the current repository's
`datasets/`. Exactly one candidate must match both the recorded manifest SHA-256
and every recorded data-file SHA-256. Renamed datasets are supported; missing,
modified or ambiguous copies fail explicitly. An existing recorded directory with
changed contents is rejected rather than replaced with another copy.

Missing baseline and historical-inventory file paths are resolved by their
repository-relative suffix and recorded SHA-256. The longest matching suffix is
preferred so archived source snapshots remain distinct from current source files.
Existing files with changed hashes still fail preservation checks. Resolution
performs no writes to configurations, datasets, manifests or historical results.

Copy the historical `experiments/` artifacts as well as all dataset versions when
moving the project, then run the offline tests and dataset validation below.
Model/server identity checks and source-hash checks remain in force: moving files
does not make an old LM Studio run compatible with Ollama or authorize resampling.
Changing inference code still requires a new run under the shared runner's resume
policy.

## Tests and implementation map

```sh
python3 -m unittest discover -s tests -v
python3 -m dataset_pipeline.validate
```

All Ollama tests are mocked and require no server, model or internet. They cover
strict schemas, unchanged explanation text, 7/21/full/ID selection, missing-stratum
substitution, evaluator integration (alternative alignments, null and tolerance),
timeouts/API failures, serialization and prompt metadata, no metadata leakage,
unsupported thinking controls/options, and interruption/resume safeguards.

New files: `llm_experiments/__init__.py`, `schema.py`, `selection.py`, `ollama.py`,
`run.py`, the versioned prompt, `tests/test_llm_experiments.py`, and this guide.
`README.md` links the entry point. Existing solvers, evaluator, dataset generator,
historical dataset files, Difficulty v1.0 and the original Rubric v1.0 remain preserved.
New exports use Rubric v1.1; the runner records each selected dataset version.

A real Qwen run, local latency/memory behavior and the usefulness of generated
explanations remain untested until an explicitly requested local experiment.
Future explanation assessment should use [Rubric v1.1](rubric_v1.1_migration.md) independently; neither
plausibility nor final-answer correctness establishes explanation correctness.
