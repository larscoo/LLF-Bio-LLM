### Technical Smoke-Test Configuration

The technical smoke test uses the same judge models, reasoning
settings, scientific evaluation prompt, rubric, and operational
infrastructure as the main evaluation.

| Parameter | Judge A | Judge B |
|---|---|---|
| Model | GPT-6.2 Sol | GPT-6.2 Astra |
| Reasoning Effort | High | High |
| Assigned Responses | 7 | 7 |
| Task Type Coverage | All 7 | All 7 |
| Candidate Responses | Identical | Identical |
| Batch Size | 3 | 3 |
| Batch Distribution | 3 + 3 + 1 | 3 + 3 + 1 |
| Separate Review Sessions | 1 | 1 |
| Interruption and Resumption Test | Yes | Yes |
| Scientific Calibration | None | None |
| Inclusion in Main Evaluation | No | No |
| Account Memory | Disabled | Disabled |
| Custom Instructions | Disabled | Disabled |
| Project Isolation | Separate project per candidate | Separate project per candidate |
| Source Folder Access | Assigned package only | Assigned package only |
| Cross-Session Context | Prohibited | Prohibited |

The smoke test serves exclusively to verify the technical
functionality of the review workflow. Scientific review outcomes
are not used for prompt optimization, rubric calibration, or
judge selection.