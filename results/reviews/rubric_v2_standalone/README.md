# Private review distribution

Never give this parent directory or `private/` to a reviewer. Copy exactly one individual `judge_review_packages/<slot>/<candidate>/` directory into a fresh isolated Codex workspace. Configure the judge privately first. See the repository documentation for commands, limitations and smoke-test prerequisites. No scientific reviews have been performed.

| Judge slot | Candidate package |
| --- | --- |
| A | [candidate_01](judge_review_packages/judge_a/candidate_01/README.md) |
| A | [candidate_02](judge_review_packages/judge_a/candidate_02/README.md) |
| A | [candidate_03](judge_review_packages/judge_a/candidate_03/README.md) |
| B | [candidate_01](judge_review_packages/judge_b/candidate_01/README.md) |
| B | [candidate_02](judge_review_packages/judge_b/candidate_02/README.md) |
| B | [candidate_03](judge_review_packages/judge_b/candidate_03/README.md) |

Each linked README belongs to its self-contained package directory. Deliver that
directory alone. The model/run mapping, human subsets and session metadata are
private researcher material under `private/`.

The delivered distribution contains 420 task records, including 352 available
public explanations and 68 null/unavailable inputs. Main evaluation remains
pending judge configuration, a real Codex technical smoke test and a researcher
decision on unavailable explanations. Original master workbooks remain unchanged.
