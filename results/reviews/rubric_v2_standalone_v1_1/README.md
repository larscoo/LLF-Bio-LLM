# Private review distribution

Never give this parent directory or `private/` to a reviewer. Copy exactly one individual `judge_review_packages/<slot>/<candidate>/` directory into a fresh isolated Codex workspace. Configure the judge privately first. See the repository documentation for commands, limitations and smoke-test prerequisites. No scientific reviews have been performed.

Infrastructure v1.1 applies finalized response eligibility policy v1.0. Use this
distribution for the technical smoke test. The preceding
`results/reviews/rubric_v2_standalone` remains an unchanged historical artifact.

| Judge slot | Individual package | Expected reviews |
| --- | --- | ---: |
| A | [candidate_01](judge_review_packages/judge_a/candidate_01/README.md) | 140 |
| A | [candidate_02](judge_review_packages/judge_a/candidate_02/README.md) | 133 |
| A | [candidate_03](judge_review_packages/judge_a/candidate_03/README.md) | 79 |
| B | [candidate_01](judge_review_packages/judge_b/candidate_01/README.md) | 140 |
| B | [candidate_02](judge_review_packages/judge_b/candidate_02/README.md) | 133 |
| B | [candidate_03](judge_review_packages/judge_b/candidate_03/README.md) | 79 |

There are 352 eligible responses and 704 expected reviews across the two judges.
The 68 exclusions are recorded privately and receive no scientific assessments
or classifications. The shared reference artifact still covers 140 unique tasks.
Human task assignments are unchanged; eligible workload per human is 38 or 57
for the nested 10% or 15% subsets. Neither workload is selected automatically.

Deliver only one individual package directory to each fresh isolated chat. The
private mapping, eligibility reasons, correctness, sampling and execution metadata
must not accompany it. Select the two judge models and complete the technical
smoke test before starting the main evaluation. No scientific reviews or new
inference have been performed, and master workbooks remain untouched.
