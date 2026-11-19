# Qwen3.5-9B capability and execution decision

Design **B**: `thinking_off` and `thinking_on_default`. No LOW/MEDIUM configurations are created.

## Model/runtime identity

Native GET /api/v1/models identifies `qwen/qwen3.5-9b`, architecture qwen3_5, 9B parameters, MLX 4bit, selected variant `qwen/qwen3.5-9b@4bit`, 5,977,257,833 bytes, advertised maximum context 262144. The initially loaded instance used context 8192 and parallel=4. Other language models were unloaded. The exact two local weight shards, configuration, tokenizer and chat template were SHA256-hashed before inference in model_artifact_manifest.json. No model artifact or quantization was substituted.

The installed LM Studio version is recorded from its plist, not claimed as a server-confirmed version. The installed MLX runtime manifest reports 1.13.1; the API does not independently identify its active engine version. Hardware is Apple M4 Pro / 24 GB from the user; memory_pressure confirms total system memory 25,769,803,776 bytes (24 GiB). GPU offload details are not exposed for this MLX model; unavailable values remain null. Runtime model listings and local provenance are retained in runtime_metadata.json.

## Native controls and diagnostics

The project uses POST /api/v1/chat. Its [official contract](https://lmstudio.ai/docs/developer/rest/chat) exposes model-dependent reasoning options. This model explicitly advertises only `off` and `on`; its local model.yaml maps a single boolean enableThinking to the enable_thinking template variable.

Four separately logged arithmetic-only diagnostic requests precede primary observations:

- `reasoning=medium`: HTTP 400, explicitly unsupported; supported settings off/on.
- `reasoning=low`: HTTP 400, explicitly unsupported; supported settings off/on.
- `reasoning=off`: separate final message, no reasoning item, reported reasoning tokens 0.
- `reasoning=on, reasoning_budget=16`: separate reasoning and final items, reported reasoning tokens 175. This exceeds the requested cap, so acceptance does not establish effective budget support. Total output 255 at requested ceiling 256 contains an incomplete final message.

There is no unresolved effort-level support question: both documented native effort options were explicitly rejected for the exact model. An OpenAI-compatible reasoning_effort field is not submitted or assumed portable to the native route. No prompt-based effort simulation, unsupported effort parameter, separate budget or client forced termination is used in the primary pilot.

Native reasoning_output_tokens is available directly. Estimates and word/character proxies are not needed. Thinking OFF is checked per response for absent reasoning plus reported zero; Thinking ON is checked for separately identifiable reasoning or positive reported usage. No effective control is inferred only from HTTP acceptance.

## Fixed pilot settings

The initial diagnostics use context 4096 and total output 256. A 4096-token context cannot reserve 4096 output tokens plus a nonempty prompt. The user explicitly approved **context 6144 / total output 4096** for every primary configuration. Questions and system prompt are unchanged. The text-input byte-count preflight conservatively fits prompt plus envelope inside the 2048-token reservation; actual prompt usage is checked after inference.

Both configurations use the same sampling: temperature 1.0, top_p .95, top_k 20, min_p 0, native repeat_penalty 1.0 and presence_penalty 1.5. This common starting point follows the [official Qwen model card](https://huggingface.co/Qwen/Qwen3.5-9B/blob/main/README.md) Tip recommendations for thinking-general and non-thinking-reasoning tasks, and the local model catalog defaults. The card's later Best Practices gives a different non-thinking-reasoning set; this pilot explicitly chooses the Tip set and does not claim a uniquely validated optimum. Sampling fields are supported by the installed native request schema; individual sampling effects are not echoed or proven by acceptance. Presence penalty in particular is submitted rather than claimed independently verified on MLX.

Timeout is 300 seconds for both configurations, following existing thinking-pilot conventions. Requested seed 42 is recorded but not sent because the native adapter does not document seed. No structured decoding, tools, hints, task-specific corrections or scientific-prompt edits are introduced. No retries or per-task budget increases are permitted.

A read-only memory_pressure -Q snapshot is captured before each request. Available memory below 10% stops dispatch rather than spawning concurrent requests or changing quantization. Initial available percentage was 54%. One request runs at a time; context stays conservative relative to the model's advertised maximum.

## Rubric integrity

The existing dataset_pipeline.rubrics module explicitly prepares and validates human-authored assessment decisions; it does not automatically grade prose. All 46 catalog criteria (21 RE / 25 VC) remain unchanged. Each output receives the appropriate versioned assessment template and applicability map. Applicable criterion statuses remain unassessed until reviewer adjudication; deterministic observations and provisional diagnostics are presented separately. Human-reviewed explanation counts are unavailable until that review. No private reasoning segment is substituted for the user-facing explanation.
