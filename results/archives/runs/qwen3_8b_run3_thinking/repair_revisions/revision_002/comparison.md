# Repaired Run 3: increased output budget

Same experiment and seven original tasks. Only truncated tasks were regenerated. Scientific explanation assessments remain unscored.

| Task ID | Original status | Retried? | Old limit | Active limit | Final status | Answer correct? |
| --- | --- | --- | ---: | ---: | --- | --- |
| transkription-187c0c81777b3340 | truncated | Yes | 4096 | 12288 | output_truncated | Not evaluable |
| hamming-0139d9cf8dba4102 | completed | No | 4096 | 4096 | completed | Yes |
| translation-5230dd454e323691 | completed | No | 4096 | 4096 | completed | No |
| motivsuche-4d18b041598645ff | completed | No | 4096 | 4096 | completed | Yes |
| alignment-5ff45ef7446eb52e | truncated | No | 4096 | 4096 | invalid_response_format | Not evaluable |
| phylo_distanz-19cda1e476ea53b3 | truncated | No | 4096 | 4096 | invalid_response_format | Not evaluable |
| phylo_verwandtschaft-2bfa4e9d2956b541 | completed | No | 4096 | 4096 | completed | Yes |

Run 3: 3/7 correct; Run 2: 1/7 correct.

The 8192-output requests use context 12288 and timeout 240 s; a still-truncated sample may receive only one 12288-output request with context 16384 and timeout 360 s. Sampling, prompts, model and Thinking control are unchanged. Context and timeout changes are explicit technical necessities, not additional sampling interventions.

Native finish reason is unavailable unless returned; token-boundary truncation remains a conservative inference. Historical weight-file identity cannot be proven without a Run 2 digest. No explanation labels are assigned.

Original results are recoverable under `retry_backup/before_budget_repair/`; every additional request is stored under `retry_attempts/`. `active_revision.json` atomically identifies the complete active artifact set.
