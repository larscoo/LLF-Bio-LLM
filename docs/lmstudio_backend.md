# LM Studio and the shared local experiment runner

LM Studio now uses its **native `/api/v1/chat` inference route by default**.
The CLI keeps `http://127.0.0.1:1234/v1` as its discovery base; native requests
address `/api/v1/chat` on that same server origin. `--lmstudio-api openai` explicitly
selects the older `/v1/chat/completions` route. No automatic route fallback occurs.
Python 3.10+ and the standard library suffice.

Both routes and Ollama share selection, the unchanged version 1.0 scientific
prompt, strict JSON/schema parser, final-answer evaluator, serialization and
summaries. Explanations remain unassessed. Dataset, gold answers, solvers,
Difficulty v1.0 is unchanged. The default dataset is now `datasets/pilot_v3`
with [Rubric v1.1 bindings](rubric_v1.1_migration.md); historical Rubric v1.0
records remain available via an explicit dataset path.

## Root cause and supported control

The first saved smoke run had six `finish_reason="length"` responses, each with
1022 reasoning tokens and empty final content. The seventh returned JSON after
814 reasoning tokens. The old compatible adapter sent no thinking control;
`thinking=false` was a requested setting, explicitly marked unverified. Qwen's
native model metadata advertised default reasoning `on`. The 1024-token budget
was therefore consumed before a final answer in six cases.

LM Studio's [native chat API](https://lmstudio.ai/docs/developer/rest/chat)
documents `reasoning: "off"`, and says unsupported reasoning settings error.
The [model listing API](https://lmstudio.ai/docs/developer/rest/list) advertises
allowed reasoning options per model. The installed `qwen/qwen3-8b` advertises
`off` and `on`. The adapter checks this before generation, then sends `off` for
`--thinking false`, `on` for `true`, or omits the control for `auto`.
An explicit mode without advertised support fails preflight; it never becomes
an uncontrolled request. No GUI setting, prompt suffix or template edit is used.

A small **non-benchmark diagnostic** on the installed server accepted `off`,
returned `{"ok": true}` and reported zero reasoning tokens. Its request and raw
response are preserved in [the diagnostic report](../results/provenance/validation/lmstudio_native_thinking_diagnostic.json).
This establishes observed support on the installed MLX model; it does not prove
that every future request will honor the setting. No benchmark was rerun.

## Start and check

In LM Studio, open Developer and start the local server on port 1234. Use the
already downloaded model; the runner never downloads or replaces models.

```sh
python3 -m llm_experiments.check_backend --backend lmstudio --base-url http://127.0.0.1:1234/v1
python3 -m llm_experiments.check_backend --backend lmstudio --lmstudio-api native --base-url http://127.0.0.1:1234/v1 --model qwen/qwen3-8b
```

Checks perform metadata GETs only, never inference. Model ID presence establishes
addressability, not successful generation. Auto-selection requires exactly one
suitable candidate; multiple candidates require `--model`. Known embeddings are
excluded. Optional `--output PATH` writes a new report without overwriting files.
The older `lmstudio_backend_check.json` is historical evidence from the compatible
adapter, before native controls were implemented.

Discovery found `qwen/qwen3-8b`, `qwen3-14b`, `deepseek-r1-distill-qwen-7b` and an
embedding model. The selected loaded Qwen is MLX 4bit, with an 8192-token context.
Installed app version `0.4.26+4` is local installation provenance, not a
server-confirmed version or cryptographic model identity.

## Repeat the seven-question smoke test

Run from the repository root, creating a new run rather than resuming the old one:

```sh
python3 -m llm_experiments.run \
  --backend lmstudio --lmstudio-api native \
  --base-url http://127.0.0.1:1234/v1 --model qwen/qwen3-8b \
  --mode smoke --temperature 0 --thinking false \
  --require-verified-thinking --max-tokens 1024 --context-size 8192
```

`--require-verified-thinking` requires preflight support for the requested control;
it is not a claim that an unexecuted request has already behaved consistently.
Every response records its own verification evidence.

```sh
# 21 questions with reproducible difficulty strata
python3 -m llm_experiments.run --backend lmstudio --model qwen/qwen3-8b --mode stratified --thinking false

# All 140, only when explicitly requested
python3 -m llm_experiments.run --backend lmstudio --model qwen/qwen3-8b --mode full --thinking false

# Prepare selection/configuration without HTTP requests
python3 -m llm_experiments.run --backend lmstudio --model qwen/qwen3-8b --mode smoke --prepare-only

# Same scientific pipeline using Ollama
python3 -m llm_experiments.run --backend ollama --model qwen3:8b --mode smoke --thinking false
```

`--mode` aliases `--selection`; `--base-url` aliases `--endpoint`. Other options
include `--selection-seed 42`, `--seed 42`, `--timeout 120`,
`--runs-dir experiments/runs`, and `--run-id YOUR_NEW_ID`.
The Python `prepare()` API retains its earlier Ollama backend default for
compatibility. The CLI defaults to LM Studio.

## Settings and verification

| Setting | Native LM Studio | Compatible LM Studio |
| --- | --- | --- |
| Thinking false/true | Advertised `reasoning: off/on` required | No established portable control; warning and unverified |
| Thinking auto | Omit control, unverified | Omit control, unverified |
| Temperature | Submitted as `temperature` | Submitted as `temperature` |
| Output limit | Submitted as `max_output_tokens` | Submitted as `max_tokens` |
| Context | Submitted as `context_length` | Cannot set through this adapter; observed loaded context recorded |
| Generation seed | Not documented; omitted with warning and unsupported-parameter entry | Submitted as `seed` |
| Structured output | Explicitly rejected by this adapter | Optional `--structured-output json` or `schema`; off by default |

The native API does not document a generation seed or structured-output setting;
none is guessed. Selection remains seeded and reproducible independently of
model sampling. Temperature zero does not guarantee byte-identical generations.
Submitted parameters are distinct from confirmed effective values.
Ollama retains its documented `think` control and options; see the
[Ollama guide](local_llm_experiments.md).

Native requests send the original system prompt as `system_prompt`, and exactly
the original question as `input`. They set `store: false`, omit conversation IDs,
and send no integrations. Questions cannot inherit prior model conversations.
Reasoning items are preserved separately and never copied into `explanation`.
HTTP rejections preserve the raw body, with no retry, weaker settings or route
fallback. Optional compatible structured decoding changes experimental conditions.

Preflight metadata uses `supported_api_control`, with effective thinking still
unknown. A native `off` response gets `supported_control_response_consistent`
and `effective_thinking: false` only when it has final content, explicitly reports
zero reasoning tokens, contains no nonempty reasoning, and is not truncated.
Returned reasoning yields `contradicted_by_response`, an explicit warning and
unknown effective thinking. Missing token evidence stays `unverified`. This is
observable consistency, not access to the model's internal computation.

## Truncation and output files

A compatible response with `finish_reason: "length"` receives distinct status
`output_truncated`, including empty content or syntactically valid partial JSON.
Raw assistant text, API body, reasoning content, nested token usage and normalized
`reasoning_tokens` are preserved. Parsing diagnostics are retained, but truncated
outputs are not evaluated as completed scientific answers.

Native v1 does not document a finish-reason field. If it returns one indicating
length, that is honored. Otherwise a reported output-token count reaching the
requested limit is conservatively classified as truncation, with diagnostic
`truncation_basis: output_token_budget_reached`; no finish reason is fabricated.
A natural stop exactly at the budget can therefore be conservatively classified
as truncated; an early native stop without a reported reason cannot be definitively
classified. Missing evidence remains explicit.

Summaries count `truncated_generations` and retain truncations in the denominator
of overall success. Accuracy among evaluable answers excludes them. Completed
HTTP response times include truncated outputs. Explanation assessment remains null.

Run files remain `config.json`, `selected_tasks.json`, `response_schemas.json`,
`responses.jsonl`, `summary.json`, and `sessions.jsonl`. Configurations record the
API route, requested settings, submitted controls, unavailable metadata and support
basis. Each response records requested thinking, effective thinking if supported
by evidence, and verification status. Full backend metadata remains separate from
scientific results. Missing model digest/revision/server version stays null.

Resume never retries a recorded outcome, including truncation. Source hashes
prevent resuming old prepared runs with changed code; create a new experiment.
The first smoke run and its original classifications are preserved for audit.
See the [shared results and resume guide](local_llm_experiments.md#results-and-denominators).

## Implementation and tests

Changes are limited to `lmstudio.py`, `backends.py`, `run.py`,
`check_backend.py`, tests, README and this guide. `test_lmstudio_native.py` adds
mocked tests for supported/unsupported thinking controls, identical scientific
messages, response consistency/contradictions, missing evidence, preserved
reasoning usage, truncation, no fallback and resume without duplicate generations.
Existing compatible and Ollama tests remain in place. No live server is needed.

```sh
python3 -m unittest discover -s tests -q
python3 -m dataset_pipeline.validate
```
