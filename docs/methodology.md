# Experimental method

## Questions and reference answers

The standard dataset is `datasets/pilot_v3`: 140 tasks, 20 each for transcription, Hamming distance, translation, motif search, alignment, phylogenetic distance and phylogenetic relatedness. Deterministic [reference solvers](aufgabentypen_und_referenzsolver.md) define scientific answer correctness.

A smoke test selects one task per type with selection seed 42. A full run selects all 140. Targeted retries select only explicitly declared task IDs and remain a separate condition. Different contributors' historical smoke selections may differ; seven-question scores alone do not establish a reliable model ranking.

## Prompt and model controls

New runs default to system prompt version **2.0**, [bioinformatics_explanation_v2.txt](../llm_experiments/prompts/bioinformatics_explanation_v2.txt), which requests an explanation suitable for basic bioinformatics knowledge. Version [1.0](../llm_experiments/prompts/bioinformatics_explanation_v1.txt) remains preserved for historical experiments. Frozen campaign snapshots and existing run configurations keep their original prompt; new server runs require a fresh plan and deployment of the updated code. The user message is the selected row's `question`. The recorded `config.json` stores the actual prompt content, parameters and hashes; `selected_tasks.json` stores the questions used. Gold answers are not included in the messages sent to the model.

The final answer must be a JSON object with `answer` and `explanation`. Task-specific answer fields are defined by the [schema](../llm_experiments/schema.py). Some historical conditions use prompt instructions only; later conditions request JSON-Schema-constrained decoding. These are distinct experimental conditions.

Thinking can be off, on, automatic, or a model-advertised named level. `medium` does not establish equal reasoning compute across model families. API-control support is recorded separately from independent verification of internal reasoning. Exact model digests, quantization, backend versions and requested options are retained in the original configuration.

## Budgets and scoring

Context size and output-token limits are different controls. Reasoning can consume the generation budget before a final JSON answer appears. Historical 6,144-token results and later 32,768-token results must not be treated as a change in model identity alone.

Outcome categories are kept separate:

| Outcome | Meaning |
| --- | --- |
| Correct | Evaluable final answer accepted by the scientific evaluator |
| Incorrect | Evaluable final answer rejected by the evaluator |
| Format/schema error | Final response cannot be evaluated under the declared protocol |
| Truncated | Generation explicitly stopped at its limit; no scientific answer score |
| Request failure | Transport/backend request did not successfully complete |
| Pending | Selected task has no saved terminal response |

Overall success is correct answers divided by **all selected tasks**, including failures and pending tasks. Accuracy among evaluable answers uses a different denominator and is not a substitute for overall success. Explanation quality remains unassessed automatically.

## Arrays, repeated samples and provenance

A full Mercury condition can be split into fourteen ten-task blocks. The results builder checks task-ID uniqueness and matching settings/weights before grouping blocks. Missing blocks remain pending in the denominator. Source records remain in their individual run directories.

Retry successes are not inserted into the original baseline score. Repaired historical canonical views are explicitly identified in the catalogue; they are not single uniform seven-request experiments. Requested deterministic settings do not guarantee identical outputs across repeated model executions.

Original response, configuration and summary bytes remain unchanged. The [cleanup manifest](../results/provenance/layout/repository-cleanup-manifest.json) records relocations and removed empty runtime locks. `scripts/verify_artifacts.py` verifies original imports through that map. Historical source manifests retain their original paths and hashes rather than being rewritten to describe a new layout.
