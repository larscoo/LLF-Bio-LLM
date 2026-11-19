# Run 3 comparison after offline technical truncation review

No model calls or scientific explanation assessments were performed by this review. Original responses and comparison are preserved.

| Task ID | Run 2 answer | Run 3 answer | Run 3 status | Reasoning tokens |
| --- | --- | --- | --- | --- |
| transkription-187c0c81777b3340 | Incorrect | Not evaluable | output_truncated | 4094 |
| hamming-0139d9cf8dba4102 | Correct | Correct | completed | 814 |
| translation-5230dd454e323691 | Incorrect | Incorrect | completed | 3324 |
| motivsuche-4d18b041598645ff | Incorrect | Correct | completed | 3091 |
| alignment-5ff45ef7446eb52e | Incorrect | Not evaluable | output_truncated | 4094 |
| phylo_distanz-19cda1e476ea53b3 | Incorrect | Not evaluable | output_truncated | 4094 |
| phylo_verwandtschaft-2bfa4e9d2956b541 | Incorrect | Correct | completed | 2490 |

The 4096-token budget was fixed before the diagnostic and pilot. Samples were not retried. Empty final output at 4095 reported tokens is conservatively classified as truncation; no native finish reason is fabricated.

All configuration changes, sampling/weights limitations and explanation-annotation caveats in `comparison.md` still apply. Complete explanations and timings are in `comparison.reviewed.json`. Fresh v1.1 templates contain final explanations only and remain unscored.
