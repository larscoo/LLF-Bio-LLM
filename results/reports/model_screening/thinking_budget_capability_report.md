# Thinking-budget capability report

Inspected 2026-10-18. Decision: **Screening A (8B MLX bounded ON) is blocked; Screening B (14B OFF) and Screening C (14B GGUF bounded ON) are valid.** No client workaround has been implemented.

## Installed controls and evidence

The project uses native `POST http://127.0.0.1:1234/api/v1/chat`. The installed app reports 0.4.26+4 through its local plist; this is installation provenance, not a server-confirmed version. Official [native chat documentation](https://lmstudio.ai/docs/developer/rest/chat) lists `reasoning`, `max_output_tokens`, `context_length`, temperature, top-p and top-k, but does not document a numeric reasoning budget. The [API changelog](https://lmstudio.ai/docs/developer/api-changelog) alone cannot establish the installed runtime's behavior.

Inspection of the actual installed application establishes an experimental, **separate** native request field `reasoning_budget` (nonnegative integer or false). The request schema forwards it to `reasoning.budgetTokens`. The bundled official LM Studio SDK explicitly describes `reasoningBudget` as separate from `maxTokens`, with usable runtime/template reasoning delimiters required. Its `reasoningBudgetMessage` documentation describes a llama.cpp backend closing the reasoning section when the cap is exhausted. Local paths, complete-file SHA256 hashes and relevant excerpts are retained in `installed_budget_evidence.json`; no application code was executed to inspect it.

This is an actual installed API field, not an invented parameter, a GUI setting, or a portable OpenAI-compatible control. Public REST documentation is behind the installed schema. Support is runtime-specific and **not inferred from HTTP acceptance**.

## Direct runtime verification before screening

Three arithmetic-only capability probes are stored independently of the seven-task experiments. They used a separate diagnostic prompt, not a modified scientific screening prompt. All three raw requests/responses, timings and counters are retained.

| Runtime/model | Reasoning budget | Total output ceiling | Context | Observed reasoning tokens | Observed total tokens | Final message |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 8B MLX 4bit | 16 | 256 | 8192 | 254 | 255 | Empty |
| 14B GGUF Q4_K_M | 16 | 256 | 8192 | 15 | 89 | JSON present |
| 14B GGUF Q4_K_M | 32 | 256 | 16384 | 31 | 101 | JSON present |

8B accepted the field but exceeded it. **The cap is ineffective/unverified for the installed MLX runtime.** It is not used for Screening A.

14B generated reasoning up to each independently changed boundary and then a final JSON message, with the total output limit held fixed. These paired observations, plus the installed schema and SDK contract, verify a working separate backend cap for the currently inspected 14B GGUF configuration. Observed counts are one below the submitted budget, consistent with delimiter/token accounting; no exact accounting convention is inferred beyond these observations. The response does not echo an effective budget or a budget-hit flag. Verification is empirical and installation-specific, not a universal guarantee. Each screening response will separately record token-count consistency.

`model_discovery.json` records the preflight model list. The installed 8B is `qwen/qwen3-8b`, MLX 4bit, 4,623,961,222 bytes, max context 40960. The installed 14B is `qwen3-14b`, GGUF Q4_K_M, 9,001,753,376 bytes, max context 32768; it advertised reasoning off/on and was initially unloaded. The API loaded it successfully for the probes. Different context requests create additional instance IDs, recorded in discovery and raw responses. Installed runtime manifests include MLX 1.13.1 and llama.cpp 2.58.0/2.60.0; file presence alone does not identify a running engine version.

## Mechanisms and methodological distinctions

- `max_output_tokens` limits the complete generation, including reasoning and final output. It does not reserve final-answer capacity.
- `reasoning_budget` is a separate backend reasoning-section limit. On the tested GGUF runtime it terminates the reasoning section and continues final output **within one native request**. This is backend-enforced delimiter closure, not a claim that Qwen naturally decides to stop thinking. It is the installed, empirically verified native cap, not an added client-side procedure.
- `context_length` limits available context, not reasoning duration. Submitted values are not fabricated as echoed effective settings; observed loaded-instance contexts are kept separately.
- Prompt requests such as “think briefly” are soft instructions, not caps. None are added.
- Client forced termination or two-stage generation would alter the inference procedure and is not implemented. Qwen's [official thinking-budget example](https://github.com/QwenLM/Qwen3/blob/main/docs/source/getting_started/thinking_budget.md) uses two calls, appending a closing reasoning delimiter/continuation before generating the final response; it is not proof of an independent LM Studio MLX API cap.

## Execution decision and alternatives

Proceed with 14B OFF using Run 2's submitted settings (temperature 0, total 1024, context 8192, timeout 120; native reasoning off). Proceed with 14B bounded ON using native reasoning on, separate budget 2048, total 4096, context 16384, timeout 300, temperature .6, top-p .95, top-k 20. Seed 42 remains a requested value but is omitted by the native adapter because that route does not document seed. OFF retains omitted top-p/top-k as in Run 2; actual defaults are unknown.

**Do not execute the 8B bounded seven-task run.** A larger total limit, a UI change, or a prompt instruction cannot repair the demonstrated MLX cap failure.

For 8B, alternatives requiring a separate decision are: (1) use a GGUF 8B variant with the working engine and repeat capability verification, changing quantization/format/runtime relative to historical MLX; (2) implement Qwen's documented two-stage closure/continuation approach with the same MLX weights, after verifying the required continuation endpoints/templates, changing the number of calls and inference procedure; (3) wait for a verified MLX runtime supporting the cap, with any runtime update recorded as a new environment. No downloads, runtime updates, model substitutions or client continuation changes were made.

Recommendation: use the verified single-request 14B native cap for the immediately valid screening, and obtain approval for a separately labeled 8B GGUF screening rather than mixing a two-stage procedure into the main four-configuration comparison. A GGUF model must be explicitly selected and its cap independently verified before use. Section 2 of the user's attached screening request requires approval before implementing an alternative where the original cap cannot be verified.

## Observed screening outcome

The completed 14B bounded run returned all seven final messages without output truncation. Six met the strict JSON/schema contract; phylogenetic distance placed an arithmetic expression in a numeric JSON field and is classified Invalid format. Reasoning counters were available for 7/7 requests, with a maximum of 2047 tokens and four observations at that empirically established boundary. Three complete final answers were correct. The 14B OFF run had zero reasoning tokens in 7/7 responses and response-consistent thinking off; it produced six Complete responses and one Invalid format response. No 8B bounded screening request or client workaround was executed.

Post-screening discovery independently observed the 14B response instance with context_length 16384. The prior OFF context 8192 was independently observed at the subsequent ON preflight. These observations are retained in each run's runtime_observations.json, separate from effective-limit echoes, which the API does not provide.
