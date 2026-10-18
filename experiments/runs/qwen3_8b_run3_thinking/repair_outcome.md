# Run 3 repair outcome

- Tasks retried: **3**, through **5 additional requests**.
- Retried tasks completed: **1** (phylogenetic distance, correct final answer).
- Remaining truncations: **2** (transcription and alignment), after exhausting both permitted budgets.
- Active final answers: **4 correct, 1 incorrect, 2 non-evaluable**.
- The 8192-token target was insufficient for two tasks; their one final 12288-token attempt also failed to produce final JSON. No further retries were made.
- Final-answer comparison remains incomplete for those two tasks. All explanation assessments remain unscored v1.1 templates.
- **116 tests passed**; 38 backup files and 30 protected historical files verified; four completed sample records/templates preserved byte-for-byte.


Same experiment and seven original tasks. Only truncated tasks were regenerated. Scientific explanation assessments remain unscored.

| Task ID | Original status | Retried? | Old limit | Active limit | Final status | Answer correct? |
| --- | --- | --- | ---: | ---: | --- | --- |
| transkription-187c0c81777b3340 | truncated | Yes | 4096 | 12288 | output_truncated | Not evaluable |
| hamming-0139d9cf8dba4102 | completed | No | 4096 | 4096 | completed | Yes |
| translation-5230dd454e323691 | completed | No | 4096 | 4096 | completed | No |
| motivsuche-4d18b041598645ff | completed | No | 4096 | 4096 | completed | Yes |
| alignment-5ff45ef7446eb52e | truncated | Yes | 4096 | 12288 | output_truncated | Not evaluable |
| phylo_distanz-19cda1e476ea53b3 | truncated | Yes | 4096 | 8192 | completed | Yes |
| phylo_verwandtschaft-2bfa4e9d2956b541 | completed | No | 4096 | 4096 | completed | Yes |

Run 3: 4/7 correct; Run 2: 1/7 correct.

The 8192-output requests use context 12288 and timeout 240 s; a still-truncated sample may receive only one 12288-output request with context 16384 and timeout 360 s. Sampling, prompts, model and Thinking control are unchanged. Context and timeout changes are explicit technical necessities, not additional sampling interventions.

Native finish reason is unavailable unless returned; token-boundary truncation remains a conservative inference. Historical weight-file identity cannot be proven without a Run 2 digest. No explanation labels are assigned.

Original results are recoverable under `retry_backup/before_budget_repair/`; every additional request is stored under `retry_attempts/`. `active_revision.json` atomically identifies the complete active artifact set.
