# Exploratory Model Screening — Qwen3-8B and Qwen3-14B

## Objective

Conduct an exploratory model-screening experiment to identify a suitable model size and inference configuration for a subsequent scientific study on the correctness and sufficiency of LLM-generated explanations for classical bioinformatics problems.

The immediate objective is **not** to evaluate explanations using Rubric v1.1.

Instead, evaluate:

1. **Completion Rate:** How reliably does each model produce a complete, valid response?
2. **Answer Accuracy:** How frequently are the final bioinformatics answers correct?
3. **Thinking efficiency:** Does bounded reasoning allow Thinking-enabled models to complete their responses without exhausting the output-token budget?

The screening should help determine which model configurations produce sufficiently many correct final answers to support a later evaluation of explanation quality conditional on answer correctness.

This is an exploratory pilot, not the main study.

---

## 1. Inspect the existing project

Before implementing anything, inspect the repository structure, existing experiment pipeline, configurations, datasets, validators, and previous runs.

Relevant existing experiments:

- Run 2: Qwen3-8B, Thinking OFF
- Run 3: Qwen3-8B, Thinking ON
- Run 3 retry attempts and diagnostics

The previous Thinking-enabled experiment produced incomplete generations for transcription and global alignment. The stored traces indicate extensive repetitive reasoning and exhaustion of the output-token budget.

Do not assume that increasing `max_output_tokens` will solve this problem.

Reuse the existing experiment infrastructure wherever possible.

### Preservation requirements

Do not modify, overwrite, rename, delete, or regenerate:

- Run 2 or Run 3 artifacts
- Existing retry attempts or diagnostic files
- Existing assessments and review workbooks
- Rubric v1.1
- Existing task definitions and reference solutions
- Existing response files or experiment metadata

Any necessary shared code changes must be minimal, backward-compatible, and documented.

---

## 2. Investigate separate Thinking-budget support

Before running any new inference, investigate whether the installed LM Studio version and the actual inference API support a **separate reasoning-token budget**.

Inspect:

- The existing LM Studio backend implementation
- The API route currently used by the project
- LM Studio's locally available API capabilities
- Relevant current official documentation, if accessible
- Qwen3's supported reasoning controls
- Any model-specific configuration options or chat-template parameters

Distinguish explicitly between:

1. Maximum total output tokens, including reasoning
2. Maximum reasoning tokens, independently of final-answer tokens
3. Context-window length
4. Prompt-based requests to limit reasoning
5. Forced termination or two-stage generation

These are not equivalent mechanisms.

### Verification requirements

Determine whether a separate reasoning budget can be:

- Configured through the API
- Submitted to the actual backend
- Verified as supported
- Independently observed or confirmed in the response

Do not assume that a parameter works merely because the API accepts the request.

Do not invent unsupported API parameters.

### Decision point

**If a genuine separate reasoning budget is supported:**

Use it for the Thinking-enabled experiments.

Initial target:

- Maximum reasoning tokens: 2048
- Maximum total output tokens: 4096

Reserve sufficient output capacity for the final answer and explanation.

**If a separate reasoning budget is not supported or cannot be verified:**

Do not silently replace it with `max_output_tokens=2048` or a prompt instruction.

Before executing Thinking-enabled experiments:

1. Document the limitation.
2. Investigate whether a supported model-native or backend-native alternative exists.
3. Explain the available alternatives and their methodological consequences.
4. Recommend the most suitable approach for this exploratory screening.
5. Stop and request approval before implementing a workaround that changes the inference procedure.

Do not claim to have implemented bounded reasoning unless the mechanism is genuinely supported and verified.

Save the findings in:

`experiments/model_screening/thinking_budget_capability_report.md`

---

## 3. Experimental configurations

Use the same seven pilot task instances from the existing experiments.

Test the following configurations:

| Configuration | Model | Thinking | Action |
|---|---|---|---|
| Baseline | Qwen3-8B | OFF | Reuse existing Run 2 results |
| Screening A | Qwen3-8B | ON, bounded | New experiment |
| Screening B | Qwen3-14B | OFF | New experiment |
| Screening C | Qwen3-14B | ON, bounded | New experiment |

Do not rerun Qwen3-8B with Thinking OFF.

Do not reuse the original Run 3 results as if they were obtained with bounded reasoning.

Run 3 remains historical diagnostic evidence.

### Task selection

Use the exact seven existing pilot questions, covering:

1. Transcription
2. Hamming distance
3. RNA translation
4. Exact DNA motif search
5. Global alignment
6. Phylogenetic distance
7. Phylogenetic relatedness

Preserve:

- Task IDs
- Input sequences and trees
- Problem statements
- Task-specific assumptions
- Scoring parameters
- Expected output schemas
- Original system prompt
- Reference answers

Do not regenerate or simplify any task.

Each new configuration should attempt all seven tasks exactly once.

No automatic retries.

---

## 4. Model configuration

### Qwen3-8B

Use the same installed model variant as Run 3 wherever possible:

- Model: `qwen/qwen3-8b`
- Quantization: existing 4-bit variant
- Backend: LM Studio

### Qwen3-14B

Use the locally installed Qwen3-14B model.

Before execution, inspect and record:

- Exact model identifier
- Quantization
- Model format
- Model size
- Context-window configuration
- Reasoning capabilities
- LM Studio model metadata

Do not assume that the 14B model has the same quantization or API capabilities as the 8B model.

If Qwen3-14B is unavailable or cannot be loaded, report the problem rather than silently substituting another model.

### Thinking ON sampling

Use the following initial sampling configuration, subject to API support:

- Temperature: 0.6
- Top-p: 0.95
- Top-k: 20, if supported
- Thinking: ON
- Separate reasoning budget: 2048 tokens, if genuinely supported
- Maximum total output tokens: 4096
- Context length: 16384, if supported
- Timeout: 300 seconds per request

These values are exploratory starting points, not previously validated optimal settings.

Verify and record which parameters were actually submitted.

If `top_k` is unsupported, omit it and document the deviation.

If the separate reasoning budget is unsupported, follow the decision point in Section 2.

### Thinking OFF sampling

For Qwen3-14B Thinking OFF, use the existing Run 2 inference settings as the initial baseline wherever technically supported.

Keep the system prompt and output requirements identical across configurations.

Record all differences between Thinking ON and OFF, including sampling parameters.

The screening compares practical inference configurations; it is not intended to isolate the causal effect of Thinking alone.

---

## 5. Execution and reproducibility

Create independent run directories, for example:

`experiments/runs/qwen3_8b_screening_thinking_bounded/`

`experiments/runs/qwen3_14b_screening_no_thinking/`

`experiments/runs/qwen3_14b_screening_thinking_bounded/`

Do not reuse existing Run 2 or Run 3 directories.

For every task, preserve:

- Exact system and user prompts
- Submitted API request
- Raw API response
- Separate reasoning output, if present
- Final message
- Parsed answer and explanation
- Model metadata
- Sampling parameters
- Requested and verified inference limits
- Token usage
- Generation duration
- Finish reason, if available
- Errors and diagnostic information

Ensure that reasoning content is not accidentally treated as the user-facing explanation.

Do not silently change prompts or inference parameters between tasks.

If a task fails, record the failure and continue where technically possible.

Do not retry automatically.

---

## 6. Completion assessment

Determine the completion status independently of scientific correctness.

Use the following statuses:

**Complete**
- A final message exists.
- It contains valid JSON.
- The required outer keys `answer` and `explanation` are present.
- The task-specific answer schema is satisfied.
- The explanation is a non-empty string.

**Incomplete**
- No complete final response was produced, including cases where reasoning exhausted the output budget.

**Invalid format**
- A final message exists but does not satisfy the required JSON format or schema.

**Timeout**
- The request exceeded the timeout.

**API error**
- The backend failed.

Calculate:

`Completion Rate = Complete responses / Total attempted tasks`

Report incomplete and invalid-format responses separately.

Do not interpret a failed generation as a scientifically incorrect answer.

---

## 7. Answer Accuracy

Evaluate the correctness of final answers using the existing deterministic reference solutions and task-specific validators.

Reuse existing validation code where possible.

Verify that validators correctly implement the task assumptions, especially:

- Reverse complement and strand orientation for transcription
- Reading frame and stop-codon handling for translation
- One-based indexing and overlapping matches for motif search
- Gap penalties and optimal-score calculation for global alignment
- Branch lengths for phylogenetic distance
- Rooted-tree topology and most recent common ancestors for phylogenetic relatedness

For global alignment, accept any valid optimal alignment if multiple optimal solutions exist.

Do not require exact string equality when multiple scientifically equivalent answers are possible.

If no trustworthy validator exists for a task, implement or independently verify a deterministic reference calculation.

Do not use an LLM as the sole correctness judge.

Calculate and report both:

**Unconditional Answer Accuracy**

`Correct final answers / All attempted tasks`

**Conditional Answer Accuracy**

`Correct final answers / Complete responses`

Use clear denominators and label both metrics explicitly.

Do not classify incomplete or invalid responses as biologically incorrect. They contribute zero to unconditional success but must remain separate categories.

If a response is complete but the answer cannot be evaluated reliably, classify it as `Not assessable`, explain why, and report the affected denominator separately.

Do not evaluate explanations with Rubric v1.1 during this screening.

---

## 8. Results and comparison

Create a screening summary comparing:

- Existing Qwen3-8B Thinking OFF baseline
- New Qwen3-8B bounded Thinking
- New Qwen3-14B Thinking OFF
- New Qwen3-14B bounded Thinking

Report the results in a table:

| Model | Thinking | Complete / 7 | Correct / 7 | Correct / Complete | Mean output tokens | Mean duration |
|---|---|---|---|---|---|---|

Also provide a task-level comparison showing:

- Task type
- Completion status
- Answer correctness
- Output-token usage
- Reasoning-token usage, where available

Include a separate comparison with the historical Run 3 failures, but do not merge those attempts into the new screening dataset.

### Interpretation

Discuss:

1. Whether Qwen3-14B improves answer accuracy compared with Qwen3-8B
2. Whether bounded Thinking improves completion reliability
3. Whether Thinking ON improves answer accuracy within each model size
4. Whether any task types remain consistently problematic
5. Whether the available number of correct answers is sufficient to justify proceeding to a larger evaluation dataset

Clearly distinguish descriptive observations from causal conclusions.

The sample contains only seven tasks per configuration, so avoid claims of statistical significance or general model superiority.

Do not automatically select a winner based on a difference of one correct answer.

---

## 9. Output artifacts

Save a complete independent set of artifacts for each new run.

At minimum:

- `config.json`
- `selected_tasks.json`
- `requests.jsonl`
- `responses.jsonl`
- `completion_summary.json`
- `answer_accuracy.json`
- `diagnostic_report.md`

Create an overall screening report:

`experiments/model_screening/model_screening_report.md`

The report should include:

- Experimental design
- Reasoning-budget capability findings
- Configuration comparison
- Completion statistics
- Answer accuracy
- Per-task results
- Limitations
- Recommendation for the next screening or main-study step

Preserve the original raw responses even if parsing or validation fails.

---

## 10. Final verification

Before finishing:

1. Confirm that the seven original pilot tasks were reused unchanged.
2. Confirm that Qwen3-8B Thinking OFF was not rerun.
3. Confirm that the original Run 2 and Run 3 artifacts were not modified.
4. Confirm that no assessment files or review workbooks were modified.
5. Confirm that each new configuration was executed only once per task.
6. Confirm that Thinking ON/OFF was verified where technically possible.
7. Confirm that any claimed separate reasoning budget is genuinely supported.
8. Confirm that all new artifacts are stored in independent directories.
9. Report any shared source-code changes.

If an unsupported reasoning-budget mechanism prevents the Thinking-enabled runs, do not silently continue with an alternative. Produce the capability report, run only configurations that remain valid, and request approval for the next step.

Provide a concise final summary of completed work, the comparison table, and the paths of the new artifacts.

Do not begin the main study or modify Rubric v1.1.