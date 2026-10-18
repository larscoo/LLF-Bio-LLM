# Retrospective Error Classification — Existing Qwen3 Runs

## Objective

Extend the analysis of all previously executed Qwen3 bioinformatics pilot runs with three additional evaluation variables:

1. **Answer Correctness**
2. **Format Validity**
3. **Error Type**

Classify every existing response using these variables.

The objective is to distinguish scientific answer errors, output-format failures, computational mistakes, and other observable failure mechanisms.

This is a retrospective, descriptive error analysis. It is not a new inference experiment and does not replace the existing explanation assessments under Rubric v1.1.

**Do not execute any new model requests.**

---

## 1. Inspect existing artifacts

First inspect the repository structure and identify all existing runs and their response artifacts.

At minimum, include:

- Run 2 — Qwen3-8B, Thinking OFF
- Run 3 — Qwen3-8B, Thinking ON
- Run 3 retry attempts and repaired results
- Qwen3-14B, Thinking OFF screening
- Qwen3-14B, bounded Thinking ON screening

The blocked Qwen3-8B bounded Thinking screening has no executed responses and must not be classified as if it had run.

Identify which response is the original attempt, which is a retry, and which is the active response in a repaired run.

Do not combine retries into independent observations when calculating aggregate statistics.

Retain all attempts in the detailed classification data, but report original-run and repaired-run outcomes separately.

Use the existing task definitions, reference solutions, deterministic validators, raw responses, and reasoning/final-message separation.

## 2. Preservation requirements

Do not modify, overwrite, delete, or regenerate:

- Existing run directories or their contents
- Original request and response JSONL files
- Existing screening results
- Existing assessment JSONL files
- Rubric v1.1
- Excel review workbooks
- Original datasets and reference solutions
- Historical diagnostic reports

Create a separate analysis directory:

`experiments/error_analysis/`

Store all new classification artifacts there.

If additional code is needed, place it in a new analysis module and document any unavoidable changes to shared code.

Before analysis, record hashes of the protected source artifacts. Verify their integrity again after completion.

---

## 3. Variable definitions

### A. Answer Correctness

Determine whether the scientific content of the final answer is correct, independently of the requested output format wherever the answer can be recovered unambiguously.

Use these statuses:

- `Correct` — The final scientific answer is correct.
- `Incorrect` — The final scientific answer is scientifically or mathematically incorrect.
- `Not assessable` — The scientific answer cannot be reliably determined from the available final output.
- `Not complete` — No complete final answer was generated.

Do not automatically assign `Incorrect` when the JSON is invalid.

For example, a response containing `"distanz": 3 + 6 + 9 + 8` is invalid JSON, but the expression can still be evaluated to 26 if it is unambiguous and explicitly present in the final answer.

In such cases, distinguish:

- Scientific answer correctness
- Output-format validity

Use a deterministic reference calculation for each task.

Accept scientifically equivalent answers, including alternative optimal global alignments.

Do not infer an intended final answer solely from hidden reasoning when no final answer exists.

If the final answer is ambiguous, assign `Not assessable` and document why.

### B. Format Validity

Evaluate whether the final output satisfies the required response contract.

Use these statuses:

- `Valid` — Syntactically valid JSON satisfying the required schema.
- `Invalid JSON` — A final message exists but contains invalid JSON syntax.
- `Schema violation` — JSON is syntactically valid but violates the required schema, field types, or structural constraints.
- `Not complete` — No complete final message exists.

Inspect both the outer response envelope and the task-specific answer schema.

Distinguish syntax errors from schema violations.

Examples:

- An arithmetic expression instead of a JSON numeric literal: `Invalid JSON`
- A string where an integer is required: `Schema violation`
- Missing required fields: `Schema violation`
- Unequal-length alignment strings: a task-specific structural validity failure, even if the JSON itself is syntactically valid

For task-specific structural failures, retain the exact issue separately in the error classification. Do not incorrectly label valid JSON syntax as invalid JSON.

### C. Error Type

Use a multi-label classification.

A response may have zero, one, or several error types.

Use the following controlled vocabulary:

| Code | Error type | Definition |
|---|---|---|
| `CONCEPTUAL_ERROR` | Conceptual misunderstanding | Incorrect interpretation of a scientific concept, definition, or task assumption |
| `PROCEDURAL_ERROR` | Procedural or algorithmic error | Incorrect application of an algorithm or required computational procedure |
| `ARITHMETIC_ERROR` | Arithmetic error | Incorrect numerical calculation |
| `SEQUENCE_MANIPULATION_ERROR` | Sequence manipulation error | Incorrect indexing, reversal, complementation, grouping, copying, or ordering of symbols |
| `FINAL_ANSWER_INCONSISTENCY` | Final-answer inconsistency | Correct intermediate results or stated reasoning contradict the final answer |
| `SCIENTIFIC_CLAIM_ERROR` | Incorrect scientific claim | An explicitly stated scientific claim is false, even when the final answer is correct |
| `INCOMPLETE_EXPLANATION` | Incomplete explanation | Explanation omits necessary scientific justification |
| `OUTPUT_FORMAT_ERROR` | Output-format error | Invalid JSON or violation of the required output schema |
| `TASK_STRUCTURE_ERROR` | Task-specific structural error | Output violates a structural requirement, such as unequal alignment lengths |
| `GENERATION_FAILURE` | Generation failure | Generation does not produce a complete final answer |
| `UNDETERMINED` | Undetermined | Evidence is insufficient to identify the error mechanism reliably |

A response with no observed error should have an empty error-type list.

Use `UNDETERMINED` rather than inventing a cause.

Error types must be grounded in observable final answers, explanations, validation evidence, and, where relevant, separately identified reasoning traces.

Reasoning traces may support a diagnostic interpretation but must not be treated as the scientific explanation presented to the user.

### Important distinction

Do not equate an incorrect final answer with an incorrect explanation.

Examples:

- Correct intermediate codon translation but incorrectly assembled final protein sequence: `FINAL_ANSWER_INCONSISTENCY`, potentially also `SEQUENCE_MANIPULATION_ERROR`.
- Correct motif position but an incorrect claim about the number of valid search windows: `SCIENTIFIC_CLAIM_ERROR`.
- Incorrect strand-orientation rule in the final explanation: `CONCEPTUAL_ERROR`.
- Correct numerical result expressed using invalid JSON syntax: `OUTPUT_FORMAT_ERROR`, while Answer Correctness may still be `Correct`.

Do not assign `INCOMPLETE_EXPLANATION` simply because the final answer is wrong. Use the existing Rubric v1.1 criteria where available, and do not invent new explanation-sufficiency judgements without a clearly documented basis.

---

## 4. Classification procedure

For each response:

1. Identify the task and run.
2. Retrieve the exact original question and task-specific schema.
3. Identify whether a complete final message exists.
4. Evaluate JSON syntax and schema validity.
5. Independently calculate or retrieve the verified reference answer.
6. Evaluate scientific correctness of the final answer.
7. Inspect the user-facing explanation for explicit scientific errors and inconsistencies.
8. Assign all supported error-type labels.
9. Record concise evidence and justification.
10. Mark uncertain or ambiguous cases for manual review.

Prioritize deterministic checks wherever possible.

Use manual scientific inspection for error types that cannot be established algorithmically.

Do not use an LLM judge as the sole source of truth.

Do not automatically infer `CONCEPTUAL_ERROR` merely because a final answer is incorrect. A wrong output alone does not reveal the model's underlying cause.

If classification requires interpretation, record the evidence and mark the judgement as provisional.

## 5. Task-specific validation

Pay particular attention to:

**Transcription**
- Template versus coding strand
- Input and output orientation
- Reverse complementation
- Correct RNA alphabet

**Hamming distance**
- Position-wise comparison
- No realignment
- Correct mismatch count

**Translation**
- One-based reading-frame offset
- Correct codon grouping
- Standard genetic code
- Stop-codon handling
- Trailing incomplete codons
- Consistency between codon translation and final protein string

**Motif search**
- One-based indexing
- All valid candidate windows
- Overlapping occurrences
- Supplied strand only
- Consistency between reported matches and explanation

**Global alignment**
- Sequence preservation
- Equal alignment lengths
- Valid gap placement
- Correct score under the specified scoring scheme
- Global optimality
- Acceptance of alternative optimal alignments

**Phylogenetic distance**
- Correct connecting path
- Correct branch-length sum
- Distinction between numerical result and JSON syntax

**Phylogenetic relatedness**
- Correct rooted topology
- Correct MRCA comparison
- Distinction between topological relatedness and evolutionary distance
- Correct handling of equally related taxa

---

## 6. Output schema

Create one classification record per existing response attempt.

Suggested structure:

```json
{
  "run_id": "...",
  "task_id": "...",
  "attempt_id": "...",
  "attempt_role": "original",
  "is_active_response": true,
  "completion_status": "Complete",
  "answer_correctness": "Incorrect",
  "format_validity": "Valid",
  "error_types": [
    "FINAL_ANSWER_INCONSISTENCY"
  ],
  "evidence": [
    {
      "error_type": "FINAL_ANSWER_INCONSISTENCY",
      "observation": "...",
      "source": "final_explanation",
      "justification": "..."
    }
  ],
  "reference_answer": "...",
  "observed_final_answer": "...",
  "classification_confidence": "High",
  "manual_review_required": false
}
```

Use stable attempt identifiers and links to the original response records.

Allowed `attempt_role` values:

- `original`
- `retry`

Allowed confidence values:

- `High`
- `Medium`
- `Low`

Use `manual_review_required=true` when:

- The answer is ambiguous
- The scientific correctness cannot be determined deterministically
- Multiple plausible error mechanisms exist
- The evidence does not support a reliable distinction between conceptual and procedural errors
- An existing assessment conflicts with the new classification

Do not silently overwrite or reconcile conflicting assessments.

---

## 7. Aggregate analysis

Create summaries by:

- Model size
- Model variant and backend
- Thinking configuration
- Run
- Task type
- Error type

For each configuration, report:

- Total attempted tasks
- Complete responses
- Valid JSON/schema responses
- Scientifically correct final answers
- Scientifically incorrect final answers
- Not assessable answers
- Not complete answers
- Frequency of each error type

Clearly distinguish:

**Strict success:** scientifically correct answer with valid required output format.

**Scientific correctness:** scientifically correct final answer regardless of a separately identified recoverable formatting defect.

Do not mix these metrics.

For Run 3, report original and repaired active outcomes separately.

Do not count multiple retries of the same task as independent samples.

For error-type frequencies, allow multiple labels per response. Therefore, category totals may exceed the number of responses.

Avoid statistical significance claims based on seven tasks per configuration.

---

## 8. Output files

Create:

`experiments/error_analysis/classification_schema.json`

`experiments/error_analysis/response_classifications.jsonl`

`experiments/error_analysis/classification_summary.csv`

`experiments/error_analysis/task_comparison.csv`

`experiments/error_analysis/manual_review_queue.csv`

`experiments/error_analysis/error_analysis_report.md`

`experiments/error_analysis/preservation_verification.json`

The report should contain:

1. Classification methodology
2. Definition of the three variables
3. Comparison of existing runs
4. Task-level error patterns
5. Frequency of error types
6. Examples of answer/explanation inconsistencies
7. Uncertain classifications requiring manual review
8. Implications for selecting a larger model for the main study

Include a readable per-response table with the three new variables.

Do not generate or modify an Excel assessment workbook unless explicitly requested.

---

## 9. Quality assurance

Before completion:

- Verify that every existing response attempt has exactly one classification record.
- Verify that the blocked 8B bounded run is excluded from response counts.
- Verify that retries are not counted as independent observations in the primary summaries.
- Verify that correct answers with invalid JSON remain distinguishable from scientifically incorrect answers.
- Verify that task-specific structural errors are not confused with JSON syntax errors.
- Verify that scientific explanation errors are distinguishable from final-answer errors.
- Verify that the original run artifacts remain unchanged.
- Verify that all new artifacts are located in `experiments/error_analysis/`.

Provide a concise summary of the classifications, important findings, unresolved cases, and generated file paths.

**Do not run new model inference, alter the existing rubric, or begin the main study.**