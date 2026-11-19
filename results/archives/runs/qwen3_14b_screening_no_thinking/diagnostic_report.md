# Screening B: Qwen3-14B Thinking OFF

One request per original pilot task. No retries or explanation assessment.

Completion: 6/7; correct/all attempted: 1/7; correct/Complete: 1/6.

Exact prompts and payloads: requests.jsonl. Original API bodies, reasoning, final messages, parsing and validator evidence: responses.jsonl.

Configured output/context limits are submitted settings; confirmed_effective_parameters remains empty unless the API echoes them. Model metadata captures observed loaded instances separately.

Native seed unsupported and omitted; top-p/top-k/repetition options omitted as in Run 2, with effective defaults unknown.

| Task | Completion | Answer | Output tokens | Reasoning tokens | Seconds |
| --- | --- | --- | ---: | ---: | ---: |
| transkription | Complete | Incorrect | 147 | 0 | 21.52 |
| hamming | Complete | Correct | 69 | 0 | 5.16 |
| translation | Complete | Incorrect | 126 | 0 | 8.59 |
| motivsuche | Complete | Incorrect | 107 | 0 | 6.65 |
| alignment | Complete | Incorrect | 119 | 0 | 10.65 |
| phylo_distanz | Invalid format | Not evaluated | 146 | 0 | 12.78 |
| phylo_verwandtschaft | Complete | Incorrect | 152 | 0 | 10.39 |

Additional runtime observation: runtime_observations.json records the loaded instance context separately from requested limits. Exact executed package/solver/prompt sources are retained under screening_source_snapshot/.
