# Fabian — Qwen3-32B smoke experiments

These are four distinct seven-question conditions. All four use the same task selection within Fabian's series; they must not be treated as duplicate files or pooled with Lars's different smoke cohort. Original run IDs and scientific file bytes are preserved.

| Original run | Thinking | Output limit | Correct | Format errors | Truncated |
| --- | --- | ---: | ---: | ---: | ---: |
| [qwen32b-pilot-off-1527](qwen32b-pilot-off-1527) | off | 1,024 | 0/7 | 4 | 0 |
| [qwen32b-pilot-on-1528](qwen32b-pilot-on-1528) | on | 1,024 | 2/7 | 0 | 5 |
| [qwen32b-pilot-on-4096-1528](qwen32b-pilot-on-4096-1528) | on | 4,096 | 4/7 | 0 | 1 |
| [qwen32b-pilot-on-6144-1528](../../../runs/qwen3-32b/smoke) | on | 6,144 | 5/7 | 0 | 0 |

The selected best condition now lives under `results/runs/qwen3-32b/smoke/`; its table link follows that move. Each original run contains the original `responses.jsonl`, `config.json`, `summary.json`, question selection, schemas and session journal. Only the four empty runtime lock files were removed. [Original import validation](import_validation.json) retains the original external source paths and hashes; the [relocation manifest](../../../provenance/layout/repository-cleanup-manifest.json) accounts for the new directory and removed locks.

See [all Mercury results](../../../README.md) and [detailed run links](../../../runs.md).
