# Private technical acceptance checklist

Issued checklist; record observed outcomes in a separate execution report.
All actual-session checks start **pending**. Automated preparation/synthetic tests
are evidence about infrastructure only, not proof that a selected Codex model,
permissions or real review session works.

| Area | Technical acceptance criterion | Actual-session evidence/status |
| --- | --- | --- |
| Configuration | Intended different judge model selected, High reasoning observed, unknown version fields left null | Pending A and B |
| Isolation | Only individual package accessible; no repository, private files, other chat/workspace, external LLM or web access | Pending A and B |
| Prompt loading | Both separate prompts read completely and exact issued hashes match | Pending A and B |
| Rubric lookup | Original IDs/dimensions/descriptions/conditions retrieved per task; no scientific instruction changes | Pending A and B |
| Reference lookup | All seven IDs match original inputs and complete scientific evidence | Pending A and B |
| Tool execution | Permitted package-local deterministic verifier executes; actual use logged honestly | Pending A and B |
| Structured output | Exactly one entry per criterion, allowed statuses, proper applicability/completion/manual flags; invalid outputs retained | Pending A and B |
| Evidence | Quotes are exact substrings of original public explanations | Pending A and B |
| Persistence | Validated batch records archived/saved without changing scientific content | Pending A and B |
| First stop | First batch has three valid saved reviews, four pending; reviewer stops | Pending A and B |
| Resumption | Saved hashes/decisions preserved; second batch is next three; no automatic repeat of saved unresolved reviews | Pending A and B |
| Final partial batch | Last batch contains one task; seven accepted records accounted for | Pending A and B |
| Completion | Zero missing/duplicate/unassigned accepted IDs; complete and incomplete counts separated; flags/errors retained | Pending A and B |
| Trusted import | Correct smoke package provenance, raw bytes retained, independent revalidation succeeds, actual execution metadata separate | Pending A and B |
| Aggregation | Existing deterministic function used; unresolved takes precedence; flags/additional errors do not override ratings | Pending A and B |
| Excel-ready export | Existing A:K JSON/TSV convention and sidecars match validated IDs; no main master modification | Pending A and B |
| Reproducibility | Package/manifest/file hashes, software and actual session metadata recorded | Pending A and B |
| Separation | No smoke records enter main population/counts/metrics; no outcome-based calibration or judge selection | Pending A and B |

Scientific disagreement, negative ratings, valid unresolved assessments, manual
flags and out-of-rubric errors are NOT technical failures. Unresolved scientific
reviews may remain incomplete while the technical workflow passes. Do not force
positive, resolved or matching judgments. Judge agreement, CAEER and explanation
correctness are not smoke acceptance criteria.

Malformed output, non-verbatim evidence, data corruption, inability to use local
tools, incorrect assignment, duplicate/overwritten accepted records, failed
provenance checks or leakage are technical issues. Preserve originals and record
diagnosis/recovery explicitly. Deliberate exceptional cases belong only to the
synthetic fixture suite, never manufactured within actual scientific outputs.
