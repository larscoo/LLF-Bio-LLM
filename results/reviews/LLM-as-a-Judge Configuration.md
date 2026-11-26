## LLM-as-a-Judge Configuration

| Parameter | Judge A | Judge B |
|---|---|---|
| Model | GPT-6.2 Sol | GPT-6.2 Astra |
| Reasoning Effort | High | High |
| Execution Environment | Codex | Codex |
| Scientific Evaluation Prompt | Identical | Identical |
| Rubric Version | v2.0 | v2.0 |
| Reference Evidence | Identical | Identical |
| Deterministic Tool Use | Permitted | Permitted |
| Web Access | Disabled | Disabled |
| External LLM Access | Prohibited | Prohibited |
| Batch Size | 10 | 10 |
| Task Order | Deterministic | Identical to Judge A |
| Candidate Blinding | Enabled | Enabled |
| Reviewer Blinding | Enabled | Enabled |
| Separate Review Sessions | 3 | 3 |
| Calibration | None | None |
| Account Memory | Disabled | Disabled |
| Custom Instructions | Disabled | Disabled |
| Project Isolation | Separate project per candidate | Separate project per candidate |
| Source Folder Access | Assigned package only | Assigned package only |
| Cross-Session Context | Prohibited | Prohibited |