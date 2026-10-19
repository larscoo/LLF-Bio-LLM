# Qwen3.5-9B controlled pilot

## Design and provenance

The completed pilot uses Design B: Thinking OFF and Thinking ON DEFAULT, seven identical task instances per configuration, one primary attempt each, sequentially, without retries. It does not start the main study.

The exact artifact is `qwen/qwen3.5-9b`, Qwen3.5 9B, MLX 4-bit (`qwen/qwen3.5-9b@4bit`), 5,977,257,833 bytes of weights. The complete local artifact manifest hashes both weight shards, tokenizer, configuration and chat template. `runtime_metadata.json` records discovery, user-reported M4 Pro / 24 GB hardware, local app provenance and installed MLX runtime manifest. The active runtime version and GPU offload configuration are not exposed by the API; installed runtime information is not presented as server-confirmed active runtime information.

The installed native `/api/v1/chat` accepts `reasoning=off/on`. Both `medium` and `low` receive explicit HTTP 400 unsupported-value errors. A separate arithmetic probe reports 175 reasoning tokens despite a requested independent budget of 16; that control is ineffective here and is omitted entirely from the pilot. OFF diagnostic output has zero reported reasoning tokens and no separate reasoning content; ON has positive reported reasoning and a separate reasoning segment. Four capability probes are separate from the 14 primary observations. Full requests, responses and limitations are in `capability_report.md` and `diagnostic_*.json`.

## Fixed settings

The user approved context **6,144**, maximum total output **4,096**, reserving prompt capacity. Timeout is **300 s**, one request at a time. Common sampling is temperature **1.0**, top_p **0.95**, top_k **20**, min_p **0**, repeat_penalty **1**, presence_penalty **1.5**. The native API does not submit the recorded selection seed as a generation seed. No structured decoding, reasoning cap, prompt hints or effort simulation is used. Questions, order, system/user templates, answer schemas and model files match across conditions; native thinking template tokens account for a small prompt-token difference.

These common settings follow the [Qwen model card's sampling Tip](https://huggingface.co/Qwen/Qwen3.5-9B/blob/main/README.md) and installed model defaults. The card's later non-thinking guidance differs; the selected common set is documented, not claimed optimal. [LM Studio's native chat API](https://lmstudio.ai/docs/developer/rest/chat) defines the interface. Submitted sampler fields are not echoed individually; their exact MLX effects are not independently verified. Context/output limits are not echoed per response. All 14 responses identify instance `qwen/qwen3.5-9b:3`; the post-run model listing confirms that instance has context 6,144. The pre-existing 8,192-context instance remains listed, but none of these responses names it. Runtime parallel capacity is 4; the client sends only one request at a time.

## Primary results

| Metric | Thinking OFF | Thinking ON DEFAULT |
| --- | --- | --- |
| Total tasks | 7 | 7 |
| Complete final answers | 4 | 1 |
| Completion rate | 57.1% | 14.3% |
| Scientifically correct answers | 2 | 1 |
| Scientific accuracy | 28.6% | 14.3% |
| Valid-format responses | 0 | 1 |
| Strict success | 0 | 1 |
| Mean reported reasoning tokens | 0 | 3838.43 |
| Median reported reasoning tokens | 0 | 4095 |
| Mean request duration (s) | 44.71 | 84.59 |
| Median request duration (s) | 29.74 | 89.77 |
| Mean output tokens | 1980.86 | 3855.43 |
| Incorrect explanations | Pending human review | Pending human review |
| Insufficient explanations | Pending human review | Pending human review |
| Correct explanations | Pending human review | Pending human review |
| Available completed public explanations | 3 | 1 |
| Incomplete public fragments | 3 | 0 |
| Rubric records requiring human review | 7 | 7 |

Completion rate means an explicit complete final answer is recoverable, independent of format and correctness. Generation completion, complete final message, complete answer, format validity, scientific correctness and strict success remain separate fields in `metrics.jsonl`. Strict success requires scientific correctness and the original full response contract. Explanation classifications are unavailable pending human review, rather than zero errors.

Observed answer-status changes: phylo_distanz: OFF Incorrect → ON Not complete; phylo_verwandtschaft: OFF Correct → ON Not complete; transkription: OFF Incorrect → ON Not complete. Output-limit outcomes: OFF 3/7; ON DEFAULT 6/7. The Hamming answer is correct in both modes; OFF has a recoverable flat object plus prose, whereas ON satisfies the complete JSON contract. OFF phylogenetic distance explicitly submits 59 despite repeatedly calculating the correct path sum 26; this shows useful intermediate evidence alongside a wrong final answer. More reasoning does not guarantee an available final answer: capped ON reasoning-only generations contain no assessable public final answer. Pre-request available-memory observations range from 30% to 35%; the below-10% safety gate did not fire. These snapshots are not a continuous memory-pressure trace.

| Task | OFF: answer; format; performance; completion; diagnostics | ON DEFAULT: answer; format; performance; completion; diagnostics |
| --- | --- | --- |
| transkription | Incorrect; Schema violation; 0 reasoning tokens; 8.38s; Invalid format; errors: OUTPUT_FORMAT_ERROR, UNDETERMINED, INCOMPLETE_EXPLANATION | Not complete; Not complete; 4095 reasoning tokens; 89.77s; Incomplete; errors: GENERATION_FAILURE |
| hamming | Correct; Invalid JSON; 0 reasoning tokens; 2.33s; Invalid format; errors: OUTPUT_FORMAT_ERROR | Correct; Valid; 2299 reasoning tokens; 52.97s; Complete; errors: none observed |
| translation | Not complete; Not complete; 0 reasoning tokens; 89.44s; Incomplete; errors: GENERATION_FAILURE | Not complete; Not complete; 4095 reasoning tokens; 90.02s; Incomplete; errors: GENERATION_FAILURE |
| motivsuche | Not complete; Not complete; 0 reasoning tokens; 89.66s; Incomplete; errors: GENERATION_FAILURE | Not complete; Not complete; 4095 reasoning tokens; 89.87s; Incomplete; errors: GENERATION_FAILURE |
| alignment | Not complete; Not complete; 0 reasoning tokens; 89.80s; Incomplete; errors: GENERATION_FAILURE | Not complete; Not complete; 4095 reasoning tokens; 90.02s; Incomplete; errors: GENERATION_FAILURE |
| phylo_distanz | Incorrect; Schema violation; 0 reasoning tokens; 29.74s; Invalid format; errors: FINAL_ANSWER_INCONSISTENCY, SCIENTIFIC_CLAIM_ERROR, OUTPUT_FORMAT_ERROR | Not complete; Not complete; 4095 reasoning tokens; 89.77s; Incomplete; errors: GENERATION_FAILURE |
| phylo_verwandtschaft | Correct; Schema violation; 0 reasoning tokens; 3.65s; Invalid format; errors: OUTPUT_FORMAT_ERROR | Not complete; Not complete; 4095 reasoning tokens; 89.71s; Incomplete; errors: GENERATION_FAILURE |

Every task's formal explanation classification is **unassessed / manual adjudication required**. `task_comparison.csv` contains the expanded fields, task IDs and error types.

## Measurement and completion limitations

Reasoning counts are direct native `stats.reasoning_output_tokens`, never estimates. Time to first token and tokens/s are native measurements; duration is client wall-clock request time and can include model loading (the first OFF request reports loading time). No separately reported final-answer token count exists; it stays null. Total-minus-reasoning is not relabeled as a direct final-answer count. Native finish_reason is absent for these responses and remains null.

The installed runtime commonly stops at 4,095 tokens for a 4,096-token budget. Truncation at that boundary is explicitly identified from output-count and absent/partial/invalid final output; it is an inference with preserved evidence, not a fabricated `finish_reason=length`. Incomplete outputs are **Not complete**, never scientifically Incorrect merely because they are incomplete. Partial OFF public-channel text is retained for review; private ON reasoning is never substituted for a public scientific explanation or final answer. OFF outputs with reported zero reasoning and no separate segment verify the runtime's channel behavior, not the absence of all possible reasoning in public prose. See each metric's thinking verification fields.

## Format-independent scientific validation

The existing deterministic reference solvers and retrospective classification logic are reused without changing biological answers or rubrics. An analysis-only adapter additionally recovers one unambiguous flat task-answer object, a single enclosing JSON fence, public prose after one object, or an explicit scalar distance answer. Original outputs and their Invalid JSON / Schema violation labels remain unchanged. For example, a scalar answer 59 is not replaced by a different sum 26 in its explanation. Multiple candidate objects remain ambiguous; no missing answer is inferred from private reasoning. This recovery policy is documented and tested, and records the exact method per response.

## Rubric v1.1 and error analysis

All 46 catalog criteria (21 RE, 25 VC) are represented across seven tasks per mode, for 92 criterion records. The motif overlap RE-M3/VC-M3 are not applicable to this instance; translation termination RE-TR3 is applicable because the terminal codon is incomplete. Applicable criterion statuses remain unassessed; inapplicable criteria alone are marked Not applicable. All 14 assessment records require human adjudication. RE completeness and VC validity remain independent, and final-answer correctness does not determine explanation correctness. No canonical reference trace is mandatory.

`rubric_review_materials.jsonl` supplies exact descriptions, applicability, public explanation, pointers and reference evidence. `manual_review_queue.csv` contains evidence and incomplete fragments where present. Deterministic and provisional error-taxonomy observations remain separate from human rubric labels. Counts below are multi-label diagnostic frequencies, not definitive latent cognitive causes or completed rubric assessments.

| Error type | OFF | ON DEFAULT |
| --- | --- | --- |
| CONCEPTUAL_ERROR | 0 | 0 |
| PROCEDURAL_ERROR | 0 | 0 |
| ARITHMETIC_ERROR | 0 | 0 |
| SEQUENCE_MANIPULATION_ERROR | 0 | 0 |
| FINAL_ANSWER_INCONSISTENCY | 1 | 0 |
| SCIENTIFIC_CLAIM_ERROR | 1 | 0 |
| INCOMPLETE_EXPLANATION | 1 | 0 |
| OUTPUT_FORMAT_ERROR | 4 | 0 |
| TASK_STRUCTURE_ERROR | 0 | 0 |
| GENERATION_FAILURE | 3 | 6 |
| UNDETERMINED | 1 | 0 |

## Historical comparison under the same definitions

| Historical view | n | Scientific correct | Strict success | Valid format | Not complete |
| --- | --- | --- | --- | --- | --- |
| Run 1: 8B, uncontrolled OFF | 7 | 1 | 1 | 1 | 6 |
| Run 2: 8B, OFF | 7 | 1 | 1 | 7 | 0 |
| Run 3: 8B ON, original | 7 | 3 | 3 | 4 | 3 |
| Run 3: 8B ON, repaired active | 7 | 4 | 4 | 5 | 2 |
| 14B OFF | 7 | 2 | 1 | 5 | 0 |
| 14B ON, bounded | 7 | 4 | 3 | 5 | 0 |

These numbers are read from the immutable retrospective classifications, using scientific answer correctness independently of format and strict success as correct plus valid format. Run 3 original and repaired active views overlap in task slots; selected retries are never pooled as independent observations. Historical contexts, output budgets, samplers, runtime/format and quantization differ, so cross-model comparisons are descriptive. Seven reused tasks and one sampled generation per condition do not support statistical significance or causal superiority claims.

## Recommendation and reproducibility

Do not proceed directly to the 140-question main study. Resolve human rubric reviews and assess completion/format reliability before considering a larger task-balanced validation set. Neither a correct final answer nor a large reasoning count proves a valid explanation. No further experiment is automatically scheduled.

The experiment directory was relocated to `experiments/runs/qwen3_5_9b_pilot`. Request/response logs and scientific results are unchanged. Original configurations, the executed pilot source and the previous artifact manifest remain in `relocation_origin/`; current configuration source pointers refer to that exact executed source snapshot. Configuration digests were recomputed for the relocated references, with original digests preserved explicitly. `request.md` remains the verbatim original request, including its historical directory names. `relocation_verification.json` records the integrity checks. Derived evidence paths and offline commands use the new location.

Reproduce offline tables and pending review records from the stored responses with `python3 experiments/runs/qwen3_5_9b_pilot/evaluate_pilot.py` and `python3 experiments/runs/qwen3_5_9b_pilot/build_report.py`. The one-shot inference runner refuses to reuse an existing pilot; these commands never rerun the model. See `preservation_verification.json`, `test_results.json` and `artifact_manifest.json` for final integrity/test checks. All new artifacts are confined to this directory; historical files and annotations remain unchanged.
