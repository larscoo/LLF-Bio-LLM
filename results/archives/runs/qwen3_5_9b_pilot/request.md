# Qwen3.5-9B — Controlled Bioinformatics Pilot with Rubric v1.1

## Objective

Run the existing seven-question bioinformatics pilot using the locally installed **Qwen3.5-9B** model in LM Studio.

The primary objective is to evaluate scientific answer correctness, explanation correctness, format validity, and inference performance, and to compare the model with previous Qwen3-8B and Qwen3-14B pilots.

Investigate three candidate configurations:

1. **Thinking OFF**
2. **Thinking ON — reasoning effort MEDIUM**
3. **Thinking ON — reasoning effort LOW**

However, do not assume that Qwen3.5-9B or its LM Studio runtime supports independent reasoning-effort levels.

If `low` and `medium` are not supported or cannot be reliably enforced, use the following fallback design:

- `thinking_off`
- `thinking_on_default`

Do not simulate reasoning-effort levels using undocumented parameters, arbitrary token limits, or changes to the prompt.

Use the existing seven pilot questions, deterministic reference solvers, response validators, Rubric v1.1, and retrospective error-classification framework.

Measure reasoning-token usage, generation duration, completion rate, and output correctness.

**Do not modify existing experiments, datasets, reference solutions, or rubric assessments. Do not begin the 140-question main study.**

---

## 1. Inspect the existing project

Before implementing or executing anything:

1. Inspect the repository structure.
2. Identify the canonical seven-question pilot dataset.
3. Locate the existing inference pipeline and LM Studio API integration.
4. Locate the deterministic scientific answer validators.
5. Locate Rubric v1.1, including its 46 criteria:
   - 21 Required Elements (RE)
   - 25 Validity Constraints (VC)
6. Inspect the previous Qwen3-8B and Qwen3-14B screening implementations.
7. Inspect `experiments/error_analysis/`, including its classification schema and scripts.
8. Identify existing logging for reasoning traces, token usage, generation duration, completion status, and response-format validity.

Reuse existing code and conventions wherever possible.

Do not recreate functionality that already exists.

---

## 2. Preservation requirements

All previous experiments and assessments must remain unchanged.

Do not overwrite, delete, or modify:

- Existing run directories
- Original response JSONL files
- Pilot question definitions
- Reference answers
- Rubric v1.1
- Existing assessment files and review workbooks
- Previous screening reports
- Retrospective error classifications
- Existing manual-review decisions

Create a new experiment directory:

`experiments/qwen3_5_9b_pilot/`

Store all new outputs, logs, configurations, assessments, and reports there.

If shared inference code requires changes, keep them minimal, backward-compatible, and covered by tests.

Record source-file hashes before and after the experiment.

---

## 3. Verify the model and runtime

Connect to the locally running LM Studio instance.

Identify the exact loaded or available model.

Record:

- Full model identifier
- Model family and version
- Parameter count, if exposed
- GGUF or MLX format
- Quantization
- Backend and runtime version
- LM Studio version
- Context length
- Hardware information available through the runtime
- GPU offload configuration, if available

Verify that the model is actually **Qwen3.5-9B**.

Do not silently substitute Qwen3-8B, Qwen3-14B, Qwen3.5-27B, or another model.

If the intended model is unavailable, stop and report the issue.

### Memory constraints

The experiment runs on an Apple M4 Pro with 24 GB Unified Memory.

Use a conservative context configuration initially.

Avoid excessive context allocation, concurrent inference, or settings that cause sustained memory pressure.

Do not automatically change quantization or model format without approval.

---

## 4. Verify Thinking and reasoning-effort support

Before running the pilot, inspect the LM Studio API capabilities for this exact model and runtime.

Determine:

1. How Thinking is enabled and disabled.
2. Whether both modes can be reliably selected.
3. Whether `reasoning_effort` is supported.
4. Which reasoning-effort values are accepted.
5. Whether `low` and `medium` are actually enforced.
6. Whether reasoning content is exposed separately from final content.
7. Whether reasoning-token usage is reported directly.
8. Whether an independent reasoning-token budget is supported.
9. Whether reasoning controls interact with total output-token limits.

Use the API interface supported by the installed runtime.

Do not assume that an API parameter is effective merely because the server accepts it.

Perform a small number of diagnostic requests if necessary, using simple tasks unrelated to the seven pilot questions.

Save the diagnostic requests, responses, metadata, and conclusions.

### Configuration decision

Use one of two experimental designs.

**Design A — Three configurations**

Use this design only if both `low` and `medium` are demonstrably supported:

| Configuration | Thinking | Reasoning effort |
|---|---|---|
| `thinking_off` | OFF | Not applicable |
| `thinking_medium` | ON | medium |
| `thinking_low` | ON | low |

**Design B — Two configurations**

Use this design if Thinking ON/OFF is supported but independent reasoning-effort levels are unavailable:

| Configuration | Thinking | Reasoning effort |
|---|---|---|
| `thinking_off` | OFF | Not applicable |
| `thinking_on_default` | ON | Runtime default |

Document why Design A or B was selected.

Do not treat `reasoning_effort=low` or `medium` as equivalent to a hard reasoning-token limit.

If Thinking ON/OFF itself cannot be reliably controlled, stop before running the pilot and report the issue.

If support for an effort level remains uncertain rather than demonstrably absent, stop and request clarification instead of silently treating it as supported or unsupported.

---

## 5. Experimental settings

Use the same exact model artifact for all configurations.

Keep all other settings identical wherever technically possible:

- Same seven questions
- Same question order
- Same system prompt
- Same user prompt template
- Same answer schema
- Same context length
- Same total output-token limit
- Same timeout
- Same sampling parameters
- Same deterministic validators
- Same rubric version

Use the model's documented recommended sampling configuration as the starting point.

If Thinking OFF and Thinking ON require different sampling settings, document the differences and their implications for comparability.

Do not claim that a comparison isolates the causal effect of Thinking when other parameters differ.

### Initial resource limits

Start with:

- Context length: 4,096 tokens
- Maximum total output: 4,096 tokens
- Sequential execution: one request at a time

Use the existing project's timeout conventions.

Record all actual settings.

If the context window cannot accommodate the prompt and expected output, report the limitation rather than silently truncating the question.

Do not selectively increase output limits for failed questions.

---

## 6. Run the seven-question pilot

Execute the existing seven tasks for each supported configuration:

1. DNA transcription
2. Hamming distance
3. RNA translation
4. Exact DNA motif search
5. Global sequence alignment
6. Phylogenetic distance
7. Phylogenetic relatedness

Expected number of primary observations:

- Design A: **7 × 3 = 21 responses**
- Design B: **7 × 2 = 14 responses**

Use the exact existing pilot instances.

Do not generate new questions or modify their wording.

Do not add hints, examples, chain-of-thought instructions, or task-specific corrections beyond the established prompt template.

Do not perform automatic retries or repair attempts.

If a request fails, record the failure and continue with the remaining tasks where safe.

Each configuration must have exactly one primary attempt per task.

Store complete raw responses and request metadata.

---

## 7. Record inference metrics

For every response, record at least:

### Identification

- Experiment ID
- Configuration ID
- Model identifier
- Task ID and task category
- Attempt number
- Timestamp

### Generation and performance

- Total generation duration in seconds
- Time to first token, if available
- Prompt-token count, if available
- Total output-token count
- Reasoning-token count
- Final-answer-token count, if available
- Tokens per second, if reliably measurable
- Finish reason
- Whether the output limit was reached
- Whether the request timed out
- Whether a complete final message was produced

### Reasoning-token measurement

Prefer native API usage metadata where available.

If native reasoning-token counts are unavailable, determine whether the runtime exposes a separately identifiable reasoning segment.

If so, calculate an estimated token count using the model's actual tokenizer, if available.

Clearly distinguish:

- `reported_reasoning_tokens`
- `estimated_reasoning_tokens`
- `reasoning_token_count_source`

Do not present estimates as exact API-reported values.

Do not substitute word counts or character counts for token counts without explicitly labeling them as proxies.

If no reliable count is available, record `null` and explain why.

For Thinking OFF, verify whether reasoning content is genuinely absent rather than assuming zero reasoning tokens.

### Completion rate

Record completion separately from scientific correctness.

Distinguish:

- Generation completed
- Complete final answer present
- Output format valid
- Scientific answer correct
- Strict success

A response with a complete final message but invalid JSON is not automatically a generation failure.

Do not classify an incomplete generation as a scientifically incorrect final answer.

---

## 8. Evaluate Answer Correctness and Format Validity

Reuse the retrospective error-analysis definitions and deterministic validation logic.

### Answer Correctness

Allowed values:

- Correct
- Incorrect
- Not assessable
- Not complete

Evaluate scientific correctness independently of format whenever the final answer can be recovered unambiguously.

Accept alternative scientifically valid solutions, including different optimal global alignments.

Do not infer a missing final answer from internal reasoning traces.

### Format Validity

Allowed values:

- Valid
- Invalid JSON
- Schema violation
- Not complete

Check:

- JSON syntax
- Required keys
- Field types
- Task-specific structural constraints
- Equal alignment lengths
- Sequence preservation where applicable

Distinguish:

**Scientific Accuracy:** Correct final answers, including unambiguously recoverable formatting defects.

**Strict Success:** Scientifically correct answers satisfying the complete required output contract.

Report both metrics.

---

## 9. Apply Rubric v1.1

Evaluate the generated user-facing scientific explanations using the existing Rubric v1.1.

Do not modify rubric definitions, criteria, applicability rules, or aggregation rules.

For each response:

1. Identify the task-specific RE and VC criteria.
2. Determine which criteria are applicable.
3. Evaluate explicitly stated scientific claims and required justification.
4. Distinguish missing justification from demonstrably incorrect scientific statements.
5. Preserve evidence excerpts supporting each assessment.
6. Flag ambiguous cases for manual review.

Use the criterion-level statuses defined in the existing rubric.

Aggregate explanations according to its established decision rules.

An Incorrect VC takes precedence over missing RE information, as specified in the existing framework.

Do not infer explanation correctness from final-answer correctness.

Do not substitute internal reasoning traces for user-facing explanations.

### Annotation integrity

If the existing workflow requires human annotation, prepare rubric assessment records and manual-review materials.

Do not invent completed human assessments.

Automated checks may prepopulate deterministic observations, but subjective scientific judgements must be marked as provisional until reviewed.

Do not use an LLM judge as the sole authority for explanation correctness.

---

## 10. Error Type classification

Apply the existing retrospective Error Type taxonomy to all responses.

Reuse the existing implementation and controlled vocabulary.

Allow multiple error types per response.

Preserve evidence and confidence levels.

Flag uncertain diagnoses for manual review.

Do not modify the previously classified historical runs.

Error Type analysis is complementary to Rubric v1.1 and must not replace explanation evaluation.

---

## 11. Comparative analysis

Generate a comparison of the supported configurations.

### Primary comparison table

| Metric | Thinking OFF | Thinking ON MEDIUM | Thinking ON LOW |
|---|---|---|---|
| Total tasks | | | |
| Complete final answers | | | |
| Completion rate | | | |
| Scientifically correct answers | | | |
| Scientific accuracy | | | |
| Valid-format responses | | | |
| Strict success | | | |
| Mean reasoning tokens | | | |
| Median reasoning tokens | | | |
| Mean generation duration | | | |
| Median generation duration | | | |
| Mean output tokens | | | |
| Incorrect explanations | | | |
| Insufficient explanations | | | |
| Correct explanations | | | |
| Manual review required | | | |

For Design B, replace the two Thinking ON columns with one `Thinking ON DEFAULT` column.

Report the number of evaluable explanations and distinguish verified rubric classifications from provisional assessments.

Do not assign zero to unavailable reasoning-token measurements.

### Task-level comparison

Provide one row per task showing:

- Scientific answer correctness across configurations
- Format validity across configurations
- Explanation classification, where available
- Error types
- Reasoning-token count
- Generation duration
- Completion status

Highlight cases where:

- Thinking improves or worsens answer correctness
- Medium and low differ, if supported
- A correct answer has an incorrect or insufficient explanation
- A wrong answer contains scientifically correct intermediate steps
- More reasoning tokens do not correspond to a better final answer
- A failure is primarily caused by formatting or generation rather than scientific content

These are descriptive comparisons based on seven tasks, not statistical significance claims.

---

## 12. Output artifacts

Create the following directory structure:

```text
experiments/qwen3_5_9b_pilot/
├── capability_report.md
├── experiment_config.json
├── runtime_metadata.json
├── thinking_off/
│   ├── requests.jsonl
│   ├── responses.jsonl
│   └── metrics.jsonl
├── thinking_medium/
│   ├── requests.jsonl
│   ├── responses.jsonl
│   └── metrics.jsonl
├── thinking_low/
│   ├── requests.jsonl
│   ├── responses.jsonl
│   └── metrics.jsonl
├── answer_evaluations.jsonl
├── response_classifications.jsonl
├── rubric_v1_1_assessments.jsonl
├── manual_review_queue.csv
├── configuration_comparison.csv
├── task_comparison.csv
├── pilot_report.md
└── preservation_verification.json
```

For Design B, replace `thinking_medium/` and `thinking_low/` with `thinking_on_default/`.

Use existing repository conventions if file naming differs, but keep all new outputs within this experiment directory.

The report should include:

1. Model and runtime identification
2. Verification of Thinking/effort support
3. Exact inference settings
4. Per-task results
5. Completion and format validity
6. Scientific answer accuracy
7. Reasoning-token usage
8. Generation duration
9. Rubric v1.1 findings
10. Error-type distribution
11. Comparison with previous Qwen3-8B and Qwen3-14B pilots
12. Limitations and unresolved manual-review cases
13. Recommendation on whether this model should proceed to a larger validation set

Historical comparisons must use the same definitions of scientific correctness and strict success.

Do not pool repaired Run 3 retries with independent original observations.

---

## 13. Validation and quality assurance

Before finishing:

- Verify exactly 21 primary response records for Design A or 14 for Design B, unless execution was stopped for a documented reason.
- Verify seven unique task IDs per configuration.
- Verify that all configurations used the same model artifact.
- Verify that Thinking settings were actually applied.
- Verify that token metrics are correctly sourced and labeled.
- Verify that incomplete outputs are not counted as incorrect scientific answers.
- Verify that scientifically correct but invalid JSON outputs remain distinguishable.
- Verify that all applicable Rubric v1.1 criteria are represented in assessment records.
- Verify that provisional assessments are not presented as human-validated results.
- Verify that all original files remain unchanged.
- Run relevant existing automated tests.

If the experiment cannot be completed because of model availability, unsupported Thinking controls, memory constraints, or runtime incompatibility, stop safely and report the issue without substituting another model.

**Do not run additional experiments or start the main study.**

Finally, provide a concise summary of the configurations, main results, methodological limitations, and paths to the generated artifacts.