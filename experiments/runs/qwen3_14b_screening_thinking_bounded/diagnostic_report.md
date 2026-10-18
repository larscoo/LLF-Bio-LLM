# Screening C: Qwen3-14B bounded Thinking ON

One request per original pilot task. No retries or explanation assessment.

Completion: 6/7; correct/all attempted: 3/7; correct/Complete: 3/6.

Exact prompts and payloads: requests.jsonl. Original API bodies, reasoning, final messages, parsing and validator evidence: responses.jsonl.

Configured output/context limits are submitted settings; confirmed_effective_parameters remains empty unless the API echoes them. Model metadata captures observed loaded instances separately.

Native separate reasoning_budget=2048, total output=4096, context=16384, temperature=.6, top_p=.95, top_k=20, timeout=300; seed omitted. Cap support established by separate paired probes; per-response consistency is retained.

| Task | Completion | Answer | Output tokens | Reasoning tokens | Seconds |
| --- | --- | --- | ---: | ---: | ---: |
| transkription | Complete | Incorrect | 2166 | 2047 | 207.98 |
| hamming | Complete | Correct | 348 | 279 | 46.82 |
| translation | Complete | Incorrect | 1950 | 1818 | 218.12 |
| motivsuche | Complete | Correct | 2165 | 2047 | 241.77 |
| alignment | Complete | Incorrect | 2222 | 2047 | 185.84 |
| phylo_distanz | Invalid format | Not evaluated | 2185 | 2047 | 184.18 |
| phylo_verwandtschaft | Complete | Correct | 754 | 636 | 100.28 |

Additional runtime observation: runtime_observations.json records the loaded instance context separately from requested limits. Exact executed package/solver/prompt sources are retained under screening_source_snapshot/.
