"""Read-only analysis/report generation for the completed local pilot."""
import json
from collections import Counter
from pathlib import Path
import evaluate_pilot as e


def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+
                     ['| '+' | '.join(str(x).replace('|','/') for x in row)+' |' for row in rows])


def historical():
    records=e.records(e.ROOT/'experiments/error_analysis/response_classifications.jsonl')
    groups=[]
    names=[('Run 1: 8B, uncontrolled OFF','20261015T083449Z-c36f197c',False),
           ('Run 2: 8B, OFF','20261015T091903Z-b6a13494',False),
           ('Run 3: 8B ON, original','qwen3_8b_run3_thinking',False),
           ('Run 3: 8B ON, repaired active','qwen3_8b_run3_thinking',True),
           ('14B OFF','qwen3_14b_screening_no_thinking',False),
           ('14B ON, bounded','qwen3_14b_screening_thinking_bounded',False)]
    for label,run,active in names:
        rs=[r for r in records if r['run_id']==run and (r['is_active_response'] if active else r['attempt_role']=='original')]
        assert len(rs)==7 and len({r['task_id'] for r in rs})==7
        groups.append({'view':label,'n':len(rs),'scientifically_correct':sum(r['answer_correctness']=='Correct' for r in rs),
            'strict_success':sum(r['answer_correctness']=='Correct' and r['format_validity']=='Valid' for r in rs),
            'valid_format':sum(r['format_validity']=='Valid' for r in rs),
            'not_complete':sum(r['answer_correctness']=='Not complete' for r in rs),
            'overlap_warning':'Run 3 original/repaired overlap; selected retries are not independent observations' if 'Run 3' in label else '',
            'source':{'path':'experiments/error_analysis/response_classifications.jsonl','sha256':e.digest(e.ROOT/'experiments/error_analysis/response_classifications.jsonl')}})
    return groups


def main():
    summary=e.read_json(e.HERE/'evaluation_summary.json');names=e.NAMES
    classifications=e.records(e.HERE/'response_classifications.jsonl')
    metrics=[m for n in names for m in e.records(e.HERE/n/'metrics.jsonl')]
    assert len(classifications)==14
    primary=[]
    labels=[('total_tasks','Total tasks'),('complete_final_answers','Complete final answers'),('completion_rate','Completion rate'),
       ('scientifically_correct_answers','Scientifically correct answers'),('scientific_accuracy','Scientific accuracy'),
       ('valid_format_responses','Valid-format responses'),('strict_success_count','Strict success'),
       ('mean_reasoning_tokens','Mean reported reasoning tokens'),('median_reasoning_tokens','Median reported reasoning tokens'),
       ('mean_generation_duration','Mean request duration (s)'),('median_generation_duration','Median request duration (s)'),
       ('mean_output_tokens','Mean output tokens'),('incorrect_explanations','Incorrect explanations'),
       ('insufficient_explanations','Insufficient explanations'),('correct_explanations','Correct explanations'),
       ('available_user_facing_explanations','Available completed public explanations'),
       ('available_partial_public_message_fragments','Incomplete public fragments'),('manual_review_required','Rubric records requiring human review')]
    for key,label in labels:
        values=[]
        for n in names:
            v=summary[n][key]
            values.append('Pending human review' if v is None else f'{v:.1%}' if key.endswith('rate') or key=='scientific_accuracy' else f'{v:.2f}' if type(v) is float else v)
        primary.append([label,*values])
    taskrows=[]
    for row in e.read_json(e.HERE/'thinking_off/selected_tasks.json')['tasks']:
        fields=[row['task_type']]
        for n in names:
            r=next(r for r in classifications if r['run_id'].endswith('/'+n) and r['task_id']==row['id'])
            m=next(m for m in metrics if m['configuration_id']==n and m['task_id']==row['id'])
            fields.append(f"{r['answer_correctness']}; {r['format_validity']}; {m['reported_reasoning_tokens']} reasoning tokens; {m['generation_duration_seconds']:.2f}s; {r['completion_status']}; errors: {', '.join(r['error_types']) or 'none observed'}")
        taskrows.append(fields)
    errors=e.read_json(e.HERE/'error_type_summary.json')
    hist=historical();e.write_csv(e.HERE/'historical_comparison.csv',[{k:v for k,v in r.items() if k!='source'} for r in hist])
    e.write_json(e.HERE/'historical_comparison.json',hist)
    changes=[]
    for task in sorted({r['task_type'] for r in classifications}):
        pair=[next(r for r in classifications if r['task_type']==task and r['run_id'].endswith('/'+n)) for n in names]
        if pair[0]['answer_correctness']!=pair[1]['answer_correctness']:
            changes.append(f"{task}: OFF {pair[0]['answer_correctness']} → ON {pair[1]['answer_correctness']}")
    cap_counts={n:sum(m['output_limit_reached'] for m in metrics if m['configuration_id']==n) for n in names}
    resource=[o['available_percentage'] for n in names for o in e.records(e.HERE/n/'resource_observations.jsonl') if o['available_percentage'] is not None]
    details=(f"Observed answer-status changes: {'; '.join(changes) or 'none'}. "
        f"Output-limit outcomes: OFF {cap_counts[names[0]]}/7; ON DEFAULT {cap_counts[names[1]]}/7. "
        "The Hamming answer is correct in both modes; OFF has a recoverable flat object plus prose, whereas ON satisfies the complete JSON contract. "
        "OFF phylogenetic distance explicitly submits 59 despite repeatedly calculating the correct path sum 26; this shows useful intermediate evidence alongside a wrong final answer. "
        "More reasoning does not guarantee an available final answer: capped ON reasoning-only generations contain no assessable public final answer. "
        f"Pre-request available-memory observations range from {min(resource)}% to {max(resource)}%; the below-10% safety gate did not fire. "
        "These snapshots are not a continuous memory-pressure trace.\n\n")
    report='''# Qwen3.5-9B controlled pilot

## Design and provenance

The completed pilot uses Design B: Thinking OFF and Thinking ON DEFAULT, seven identical task instances per configuration, one primary attempt each, sequentially, without retries. It does not start the main study.

The exact artifact is `qwen/qwen3.5-9b`, Qwen3.5 9B, MLX 4-bit (`qwen/qwen3.5-9b@4bit`), 5,977,257,833 bytes of weights. The complete local artifact manifest hashes both weight shards, tokenizer, configuration and chat template. `runtime_metadata.json` records discovery, user-reported M4 Pro / 24 GB hardware, local app provenance and installed MLX runtime manifest. The active runtime version and GPU offload configuration are not exposed by the API; installed runtime information is not presented as server-confirmed active runtime information.

The installed native `/api/v1/chat` accepts `reasoning=off/on`. Both `medium` and `low` receive explicit HTTP 400 unsupported-value errors. A separate arithmetic probe reports 175 reasoning tokens despite a requested independent budget of 16; that control is ineffective here and is omitted entirely from the pilot. OFF diagnostic output has zero reported reasoning tokens and no separate reasoning content; ON has positive reported reasoning and a separate reasoning segment. Four capability probes are separate from the 14 primary observations. Full requests, responses and limitations are in `capability_report.md` and `diagnostic_*.json`.

## Fixed settings

The user approved context **6,144**, maximum total output **4,096**, reserving prompt capacity. Timeout is **300 s**, one request at a time. Common sampling is temperature **1.0**, top_p **0.95**, top_k **20**, min_p **0**, repeat_penalty **1**, presence_penalty **1.5**. The native API does not submit the recorded selection seed as a generation seed. No structured decoding, reasoning cap, prompt hints or effort simulation is used. Questions, order, system/user templates, answer schemas and model files match across conditions; native thinking template tokens account for a small prompt-token difference.

These common settings follow the [Qwen model card's sampling Tip](https://huggingface.co/Qwen/Qwen3.5-9B/blob/main/README.md) and installed model defaults. The card's later non-thinking guidance differs; the selected common set is documented, not claimed optimal. [LM Studio's native chat API](https://lmstudio.ai/docs/developer/rest/chat) defines the interface. Submitted sampler fields are not echoed individually; their exact MLX effects are not independently verified. Context/output limits are not echoed per response. All 14 responses identify instance `qwen/qwen3.5-9b:3`; the post-run model listing confirms that instance has context 6,144. The pre-existing 8,192-context instance remains listed, but none of these responses names it. Runtime parallel capacity is 4; the client sends only one request at a time.

## Primary results

'''+table(['Metric','Thinking OFF','Thinking ON DEFAULT'],primary)+'''

Completion rate means an explicit complete final answer is recoverable, independent of format and correctness. Generation completion, complete final message, complete answer, format validity, scientific correctness and strict success remain separate fields in `metrics.jsonl`. Strict success requires scientific correctness and the original full response contract. Explanation classifications are unavailable pending human review, rather than zero errors.

'''+details+table(['Task','OFF: answer; format; performance; completion; diagnostics','ON DEFAULT: answer; format; performance; completion; diagnostics'],taskrows)+'''

Every task's formal explanation classification is **unassessed / manual adjudication required**. `task_comparison.csv` contains the expanded fields, task IDs and error types.

## Measurement and completion limitations

Reasoning counts are direct native `stats.reasoning_output_tokens`, never estimates. Time to first token and tokens/s are native measurements; duration is client wall-clock request time and can include model loading (the first OFF request reports loading time). No separately reported final-answer token count exists; it stays null. Total-minus-reasoning is not relabeled as a direct final-answer count. Native finish_reason is absent for these responses and remains null.

The installed runtime commonly stops at 4,095 tokens for a 4,096-token budget. Truncation at that boundary is explicitly identified from output-count and absent/partial/invalid final output; it is an inference with preserved evidence, not a fabricated `finish_reason=length`. Incomplete outputs are **Not complete**, never scientifically Incorrect merely because they are incomplete. Partial OFF public-channel text is retained for review; private ON reasoning is never substituted for a public scientific explanation or final answer. OFF outputs with reported zero reasoning and no separate segment verify the runtime's channel behavior, not the absence of all possible reasoning in public prose. See each metric's thinking verification fields.

## Format-independent scientific validation

The existing deterministic reference solvers and retrospective classification logic are reused without changing biological answers or rubrics. An analysis-only adapter additionally recovers one unambiguous flat task-answer object, a single enclosing JSON fence, public prose after one object, or an explicit scalar distance answer. Original outputs and their Invalid JSON / Schema violation labels remain unchanged. For example, a scalar answer 59 is not replaced by a different sum 26 in its explanation. Multiple candidate objects remain ambiguous; no missing answer is inferred from private reasoning. This recovery policy is documented and tested, and records the exact method per response.

## Rubric v1.1 and error analysis

All 46 catalog criteria (21 RE, 25 VC) are represented across seven tasks per mode, for 92 criterion records. The motif overlap RE-M3/VC-M3 are not applicable to this instance; translation termination RE-TR3 is applicable because the terminal codon is incomplete. Applicable criterion statuses remain unassessed; inapplicable criteria alone are marked Not applicable. All 14 assessment records require human adjudication. RE completeness and VC validity remain independent, and final-answer correctness does not determine explanation correctness. No canonical reference trace is mandatory.

`rubric_review_materials.jsonl` supplies exact descriptions, applicability, public explanation, pointers and reference evidence. `manual_review_queue.csv` contains evidence and incomplete fragments where present. Deterministic and provisional error-taxonomy observations remain separate from human rubric labels. Counts below are multi-label diagnostic frequencies, not definitive latent cognitive causes or completed rubric assessments.

'''+table(['Error type','OFF','ON DEFAULT'],[[c,errors[names[0]][c],errors[names[1]][c]] for c in e.retro.CODES])+'''

## Historical comparison under the same definitions

'''+table(['Historical view','n','Scientific correct','Strict success','Valid format','Not complete'],[[r['view'],r['n'],r['scientifically_correct'],r['strict_success'],r['valid_format'],r['not_complete']] for r in hist])+'''

These numbers are read from the immutable retrospective classifications, using scientific answer correctness independently of format and strict success as correct plus valid format. Run 3 original and repaired active views overlap in task slots; selected retries are never pooled as independent observations. Historical contexts, output budgets, samplers, runtime/format and quantization differ, so cross-model comparisons are descriptive. Seven reused tasks and one sampled generation per condition do not support statistical significance or causal superiority claims.

## Recommendation and reproducibility

Do not proceed directly to the 140-question main study. Resolve human rubric reviews and assess completion/format reliability before considering a larger task-balanced validation set. Neither a correct final answer nor a large reasoning count proves a valid explanation. No further experiment is automatically scheduled.

The experiment directory was relocated to `experiments/runs/qwen3_5_9b_pilot`. Request/response logs and scientific results are unchanged. Original configurations, the executed pilot source and the previous artifact manifest remain in `relocation_origin/`; current configuration source pointers refer to that exact executed source snapshot. Configuration digests were recomputed for the relocated references, with original digests preserved explicitly. `request.md` remains the verbatim original request, including its historical directory names. `relocation_verification.json` records the integrity checks. Derived evidence paths and offline commands use the new location.

Reproduce offline tables and pending review records from the stored responses with `python3 experiments/runs/qwen3_5_9b_pilot/evaluate_pilot.py` and `python3 experiments/runs/qwen3_5_9b_pilot/build_report.py`. The one-shot inference runner refuses to reuse an existing pilot; these commands never rerun the model. See `preservation_verification.json`, `test_results.json` and `artifact_manifest.json` for final integrity/test checks. All new artifacts are confined to this directory; historical files and annotations remain unchanged.
'''
    (e.HERE/'pilot_report.md').write_text(report)


if __name__=='__main__':main()
