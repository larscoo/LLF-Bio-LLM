# Run 3: Qwen3-8B Thinking comparison

Same seven tasks and scientific prompts as Run 2. Explanation quality remains pending manual v1.1 annotation.

| Task ID | Run 2 answer | Run 3 answer | Run 3 status | Thinking confirmed |
| --- | --- | --- | --- | --- |
| transkription-187c0c81777b3340 | Incorrect | Not evaluable / pending | invalid_response_format | True |
| hamming-0139d9cf8dba4102 | Correct | Correct | completed | True |
| translation-5230dd454e323691 | Incorrect | Incorrect | completed | True |
| motivsuche-4d18b041598645ff | Incorrect | Correct | completed | True |
| alignment-5ff45ef7446eb52e | Incorrect | Not evaluable / pending | invalid_response_format | True |
| phylo_distanz-19cda1e476ea53b3 | Incorrect | Not evaluable / pending | invalid_response_format | True |
| phylo_verwandtschaft-2bfa4e9d2956b541 | Incorrect | Correct | completed | True |

## Configuration and limitations

- Native `/api/v1/chat`, explicit `reasoning: on`; no prompt changes.
- Output budget 1024 → 4096 combined tokens. This additional change limits attribution to Thinking alone.
- Temperature 0, context 8192, timeout 120 s retained. Seed 42 remains requested but unsupported/unsent by the native API.
- Top-p, top-k and repetition penalties remain omitted; their historical effective defaults were not captured.
- Same available model/variant/quantization/catalog/app metadata required. Run 2 lacks a weights digest, so byte-identical historical weights cannot be proven.
- Original Run 2 records are rubric v1.0. The preliminary review workbook is not the corrected catalog; no old labels or scores are transferred.
- Both sets of fresh v1.1 templates are unscored. Separate reasoning is never used as explanation evidence.
- Native finish reason is unavailable unless returned. Reported token-budget exhaustion is conservatively flagged as truncation, not scientific failure.
- Historical artifact changes: none.

Full explanations, timing, usage, diagnostic evidence and deviations are in `comparison.json`, `thinking_diagnostic.json`, and `responses.jsonl`.
