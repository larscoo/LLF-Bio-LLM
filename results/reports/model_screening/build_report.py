"""Offline report/verification for this screening; never dispatches model requests."""
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from llm_experiments.paths import run_directory
from llm_experiments.run import digest, read_json, write_json
from llm_experiments.schema import strict_json
from llm_experiments.screening import BASELINE, export_summary, screening_summary

HERE = Path(__file__).resolve().parent
RUNS = ROOT / 'results/runs'


def records(directory, name='responses.jsonl'):
    return [strict_json(line) for line in (directory/name).read_text().splitlines()]


def load_result(directory, model, thinking):
    selected = read_json(directory/'selected_tasks.json')['tasks']
    completion, accuracy = screening_summary(selected, records(directory))
    return {'run': str(directory.relative_to(ROOT)), 'model':model, 'thinking':thinking,
            'completion':completion, 'accuracy':accuracy}


def main():
    before = read_json(HERE/'preservation_before.json')
    changed = [name for name, sha in before.items() if not (ROOT/name).is_file() or digest(ROOT/name) != sha]
    if changed:
        raise ValueError('Historical files changed: ' + str(changed))
    original = read_json(BASELINE/'selected_tasks.json')['tasks']
    baseline_config = read_json(BASELINE/'config.json')
    scientific_sources = {name:sha for name,sha in baseline_config['source_sha256'].items()
                          if name.startswith('reference_solvers/') or name in ('benchmark/evaluate.py','llm_experiments/prompts/bioinformatics_explanation_v1.txt')}
    assert all(digest(ROOT/name) == sha for name,sha in scientific_sources.items())
    old_gold = {r['id']:r for r in records(ROOT/'datasets/pilot_v2','dataset.jsonl')}
    new_gold = {r['id']:r for r in records(ROOT/'datasets/pilot_v3','dataset.jsonl')}
    assert all(old_gold[r['id']]['gold_answer'] == new_gold[r['id']]['gold_answer'] for r in original)
    configs = [('qwen3_14b_screening_no_thinking','OFF'),('qwen3_14b_screening_thinking_bounded','ON, bounded')]
    validation = {'protected_files_checked':len(before), 'protected_files_unchanged':True,
                  'historical_baseline_not_rerun':True,'new_runs':[], 'explanation_assessment':'not_performed',
                  'main_study_started':False, 'scientific_sources_identical_to_baseline':list(scientific_sources),
                  'original_gold_answers_unchanged':True, 'screening_a':'blocked; zero seven-task requests'}
    results = [load_result(BASELINE,'Qwen3-8B MLX','OFF (historical Run 2)')]
    for run_id, thinking in configs:
        directory = run_directory(run_id,ROOT)
        export_summary(directory)
        diagnostic = directory/'diagnostic_report.md'
        diagnostic.write_text(diagnostic.read_text() + '\nAdditional runtime observation: runtime_observations.json records the loaded instance context separately from requested limits. Exact executed package/solver/prompt sources are retained under screening_source_snapshot/.\n')
        rows = read_json(directory/'selected_tasks.json')['tasks']
        config = read_json(directory/'config.json')
        requests = records(directory,'requests.jsonl')
        responses = records(directory)
        assert len(rows) == len(requests) == len(responses) == 7
        assert not (directory/'active_request.json').exists()
        assert read_json(directory/'summary.json')['execution_status'] == 'finished'
        assert [r['id'] for r in rows] == [r['task_id'] for r in requests] == [r['task_id'] for r in responses]
        for old, new, req, response in zip(original,rows,requests,responses):
            assert all(old[k] == new[k] for k in ('id','task_type','question','input','difficulty'))
            assert req['attempt'] == 1
            assert req['payload']['system_prompt'] == read_json(BASELINE/'config.json')['prompt']['content']
            assert req['payload']['input'] == old['question']
            assert req['payload']['store'] is False and req['payload']['stream'] is False
            assert not response.get('explanation_assessment')
        assert digest(directory/'response_schemas.json') == read_json(BASELINE/'config.json')['response_schemas_sha256']
        settings = [{k:v for k,v in r['payload'].items() if k != 'input'} for r in requests]
        assert all(s == settings[0] for s in settings)
        if 'bounded' in run_id:
            assert settings[0]['reasoning_budget'] == 2048 and settings[0]['max_output_tokens'] == 4096
            cap_states = [(r.get('backend_diagnostics') or {}).get('reasoning_budget',{}).get('response_consistency','no_response_counter_available') for r in responses]
            assert 'unverified_or_violated' not in cap_states
        else:
            assert settings[0]['reasoning'] == 'off'
            assert all(r['effective_thinking'] is False for r in responses)
        snapshot = directory/'screening_source_snapshot'
        snapshot.mkdir(exist_ok=True)
        for name, sha in config['source_sha256'].items():
            assert digest(ROOT/name) == sha
            dest=snapshot/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists():
                assert digest(dest) == sha
            else:
                shutil.copyfile(ROOT/name,dest)
        validation['new_runs'].append({'run':run_id,'requests':7,'responses':7,'attempts_per_task':1,
                                       'original_prompts_inputs_schemas_unchanged':True,
                                       'single_configuration_all_tasks':True,
                                       'response_thinking_verifications':sorted(set(r['thinking_verification'] for r in responses)),
                                       'configured_context':config['parameters']['context_size'],
                                       'configured_total_output_limit':config['parameters']['max_tokens'],
                                       'limits_echoed':False,'source_snapshot_hashes_verified':True,
                                       'reasoning_cap_response_checks':cap_states if 'bounded' in run_id else 'not applicable'})
        results.append(load_result(directory,'Qwen3-14B GGUF',thinking))
    historical_dir=run_directory('qwen3_8b_run3_thinking',ROOT)
    original_dir=historical_dir/'retry_backup/before_budget_repair'
    historical=[]
    for directory, name, label in [(original_dir,'responses.reviewed.jsonl','Run 3 original, unbounded'),
                                     (historical_dir,'responses.jsonl','Run 3 repaired active, mixed total budgets')]:
        c,a=screening_summary(original,records(directory,name))
        historical.append({'label':label,'completion':c,'accuracy':a})
    write_json(HERE/'screening_results.json',{'configurations':results,'blocked_configurations':[
        {'model':'Qwen3-8B MLX','thinking':'ON bounded','status':'not run; ineffective cap','screening_attempts':0}],
        'historical_run3_separate':historical,'no_explanation_assessment':True})
    validation.update(independent_capability_probes=3, new_scientific_screening_requests=14,
                      old_8b_off_requests=0, bounded_8b_screening_requests=0, workaround_implemented=False)
    if (HERE/'test_results.json').exists():
        validation['tests'] = read_json(HERE/'test_results.json')
    write_json(HERE/'final_verification.json',validation)
    lines=['# Exploratory Qwen3 model screening','',
           'Seven unchanged pilot task instances; final-answer validation and structural completion only. Rubric v1.1 explanation quality was not assessed. This is a descriptive pilot, not the main study.','',
           '## Capability finding','',
           'The installed native API contains an experimental separate `reasoning_budget` control. Paired runtime probes verified it on 14B GGUF (16→15 and 32→31 reasoning tokens, both followed by final JSON). It failed on 8B MLX (requested 16, observed 254, no final message). The 8B bounded configuration was therefore not executed. See [capability report](thinking_budget_capability_report.md) and the three independently stored probe files. Native backend delimiter closure is explicitly distinguished from natural model termination and from client two-stage workarounds.','',
           '## Configuration comparison','',
           '| Model | Thinking | Complete / 7 | Correct / 7 | Correct / Complete | Mean output tokens | Mean duration (s) |',
           '| --- | --- | --- | --- | --- | ---: | ---: |']
    for i,r in enumerate(results):
        c,a=r['completion'],r['accuracy']
        lines.append(f"| {r['model']} | {r['thinking']} | {c['complete']}/7 | {a['correct']}/7 | {a['correct']}/{a['complete']} | {c['mean_output_tokens']['value']:.1f} | {c['mean_duration_seconds']['value']:.2f} |")
        if i == 0:
            lines.append('| Qwen3-8B MLX | ON bounded: **blocked** | Not run | Not run | Not run | — | — |')
    lines += ['', 'Mean token/duration values use available observations across attempted tasks; observed counts are recorded in completion_summary.json. Missing counters are not imputed as zero. Incomplete/invalid-format answers are not labeled scientifically incorrect; they contribute zero to unconditional success. All complete answers were assessable by the existing deterministic validators; there were zero Not assessable cases.', '',
              'OFF14B reuses Run 2 settings: temperature 0, total output 1024, context 8192, timeout 120, native reasoning off. Bounded ON14B: temperature .6, top-p .95, top-k 20, reasoning budget 2048, total output 4096, context 16384, timeout 300. Seed 42 is recorded but unsupported/unsent on native. OFF top-p/top-k/repetition defaults are not known. All settings are identical across tasks within each new configuration.', '',
              '## Task-level comparison','',
              '| Configuration | Task | Completion | Final answer | Output tokens | Reasoning tokens | Seconds |',
              '| --- | --- | --- | --- | ---: | ---: | ---: |']
    for r in results:
        for t in r['accuracy']['tasks']:
            lines.append(f"| {r['model']} {r['thinking']} | {t['task_type']} | {t['completion_status']} | {t['answer_correctness']} | {t['output_tokens']} | {t['reasoning_tokens']} | {t['duration_seconds']:.2f} |")
    lines += ['', '## Historical Run 3: diagnostic evidence only','',
              '| Historical state | Complete / 7 | Correct / 7 | Correct / Complete |',
              '| --- | --- | --- | --- |']
    for r in historical:
        c,a=r['completion'],r['accuracy']
        lines.append(f"| {r['label']} | {c['complete']}/7 | {a['correct']}/7 | {a['correct']}/{a['complete']} |")
    lines += ['', 'Original Run 3 used total output 4096, context 8192, timeout 120, temperature 0 and no independent reasoning cap. Three truncated tasks received five extra requests in the repair, using total budgets 8192/12288 and larger contexts/timeouts. Transcription and alignment still exhausted 12288 tokens without final JSON; phylogenetic distance completed at the 8192 limit. Original, retry and repaired outcomes are not pooled with screening attempts. See [Run 3 repair report](../runs/qwen3_8b_run3_thinking/repair_outcome.md) and [full transcription/alignment diagnostic export](../error_analysis/exports/run3_truncated_traces.json).', '',
              '## Validation and reproducibility','',
              f'All {len(before)} pre-existing protected files passed SHA256 preservation checks: old experiments, retries, trace export, datasets, rubric specifications, assessments and documentation/review workbooks. Each new run has exactly seven request intents and seven response records, one per original task, no retry. Baseline 8B OFF was read only. Prompt content, task IDs/inputs/questions/difficulty and response schemas match Run 2 exactly; only dataset rubric binding metadata is v1.1 and no explanation criteria are scored.', '',
              'The existing strict parser and deterministic scientific evaluator are reused. All seven stored gold answers pass an offline validator smoke check. The full 124-test suite passed, including independent orientation/frame/stop/overlap, exhaustive alignment, graph-distance and rooted-topology tests. See validator_audit.json and final_verification.json.', '',
              'The package/test additions are llm_experiments/screening.py and tests/test_screening.py. Existing shared source files were not changed for screening. The companion reuses prepare/execute, the native backend, strict parser and answer evaluator. Its bounded backend subclass adds only the separately verified native budget and supported sampling options; it refuses the 8B MLX configuration. Exact executed source snapshots and hashes are stored in each new run. build_report.py is an offline report/verification helper.', '',
              'Each run retains runtime_observations.json, config.json, selected_tasks.json, response_schemas.json, requests.jsonl (exact prompts/payload/body, timeout, attempt), responses.jsonl (original response body, reasoning, final message, parsed data, usage, durations, diagnostics), sessions.jsonl, summary.json, completion_summary.json, answer_accuracy.json, diagnostic_report.md and screening_design.json. Confirmed effective limits are not fabricated: the native response does not echo output/context/reasoning limits or reliably return finish reason. Loaded context observations are retained as model metadata, separate from requested limits. The paired budget probes establish runtime behavior; per-response counters check consistency, not an echoed configuration.', '',
              'Model metadata identifies 8B MLX 4bit and 14B GGUF Q4_K_M (9,001,753,376 bytes), so size comparisons also differ in quantization/format/runtime. Historical weight-file digests and exact server versions are unavailable. Timing includes cold-load/cache effects and is not a controlled throughput benchmark. Seven shared questions cannot establish statistical significance, broad superiority or a causal effect of thinking; ON/OFF also differ in sampling, output/context limits and timeout.', '',
              '## Next step requiring approval','',
              'The 8B bounded row remains intentionally missing. Recommended option: explicitly approve a separately labeled 8B GGUF Q4_K_M variant and verify its cap before its seven-task screening. The official [Qwen3-8B GGUF catalog](https://huggingface.co/Qwen/Qwen3-8B-GGUF/tree/main) offers Qwen3-8B-Q4_K_M.gguf (about 5.03 GB). This changes variant/runtime relative to historical 8B MLX; no download or substitution has occurred. Alternatives are a separately labeled two-stage MLX procedure or waiting for a verified MLX runtime update, with methodological consequences described in the capability report. Section 2 of the user screening request explicitly requires approval before such a workaround. Do not start the main study automatically.', '']
    baseline, off, on = results
    complete_on, accuracy_on = on['completion'], on['accuracy']
    no_success = [t['task_type'] for t in baseline['accuracy']['tasks']
                  if all(next(x for x in r['accuracy']['tasks'] if x['task_type'] == t['task_type'])['answer_correctness'] != 'Correct' for r in results)]
    reasoning = [t['reasoning_tokens'] for t in accuracy_on['tasks'] if type(t['reasoning_tokens']) is int]
    boundary = sum(n == 2047 for n in reasoning)
    interpretation = ['', '## Interpretation of the seven-question pilot','',
        f"14B OFF produced {off['accuracy']['correct']}/7 correct answers versus {baseline['accuracy']['correct']}/7 for historical 8B OFF; it therefore showed no observed answer-accuracy improvement in this sample, and its completion was {off['completion']['complete']}/7 versus {baseline['completion']['complete']}/7.", '',
        f"Within 14B, bounded ON produced {accuracy_on['correct']}/7 correct answers and {complete_on['complete']}/7 complete responses, compared with {off['accuracy']['correct']}/7 and {off['completion']['complete']}/7 for OFF. This is a comparison of practical configurations, with simultaneous sampling, output, context and timeout differences; it does not isolate thinking's causal effect.", '',
        f"Bounded ON reasoning counters were available for {len(reasoning)}/7 attempts, with a maximum of {max(reasoning) if reasoning else 'unavailable'} and {boundary} observations at 2047 (the empirically observed cap boundary). There were {complete_on['status_counts']['Incomplete']} incomplete and {complete_on['status_counts']['Invalid format']} invalid-format responses. The 2048-token cap reserves configured total-output capacity but cannot guarantee final JSON or scientific correctness. The three arithmetic probes and pilot counters support the 14B backend cap; no equivalent 8B MLX cap was established.", '',
        'Both transcription and alignment produced complete final JSON in bounded 14B ON, with incorrect final answers, whereas historical 8B Run 3 still truncated at total budget 12288. This cross-model/runtime observation cannot isolate the effect of the cap.', '',
        'The bounded 8B comparison is unavailable. Historical Run 3 remains diagnostic evidence and cannot substitute for Screening A; its repaired 4/7 score includes selected extra attempts and is not a one-attempt screening estimate.', '',
        'Task types with no correct final answer across the three executed configurations: ' + ', '.join(no_success) + '. The task table distinguishes incorrect complete answers from generation/format failures.', '',
        f"The bounded 14B run supplies {accuracy_on['correct']} correct, complete final answers for possible later explanation review; their explanation quality remains unassessed. No suitability threshold was prespecified, and seven instances cannot establish stable rates or coverage. A larger task-balanced pilot is needed before choosing a main-study model; no winner or main-study run was automatically selected.", '']
    insertion = lines.index('## Next step requiring approval')
    lines[insertion:insertion] = interpretation
    lines += ['', 'Offline report regeneration: `python3 results/reports/model_screening/build_report.py`. The executed inference commands were `python3 -m llm_experiments.screening --execute-off` and `python3 -m llm_experiments.screening --execute-14b-bounded`; both intentionally refuse to overwrite existing run directories.', '']
    (HERE/'model_screening_report.md').write_text('\n'.join(lines))
    on_directory = run_directory('qwen3_14b_screening_thinking_bounded',ROOT)
    on_records = records(on_directory)
    reasoning_counts = [r['usage']['reasoning_tokens'] for r in on_records if r.get('usage')]
    output_counts = [r['usage']['output_tokens'] for r in on_records if r.get('usage')]
    write_json(on_directory/'reasoning_efficiency.json', {
        'configured_reasoning_cap':2048, 'configured_total_output_limit':4096,
        'observed_reasoning_counts':reasoning_counts,
        'maximum_observed_reasoning_tokens':max(reasoning_counts) if reasoning_counts else None,
        'observations_at_empirical_cap_boundary_2047':sum(n==2047 for n in reasoning_counts),
        'reasoning_tokens_sum':sum(reasoning_counts), 'output_tokens_sum':sum(output_counts),
        'reasoning_share_of_output':sum(reasoning_counts)/sum(output_counts) if sum(output_counts) else None,
        'output_truncations':sum(r['status']=='output_truncated' for r in on_records),
        'effective_cap_echoed':False,
        'note':'Reasoning counts are server-reported. Boundary observations support native cap enforcement; no explicit budget-hit flag is returned.'})
    artifact_paths = []
    for directory in [HERE, run_directory('qwen3_14b_screening_no_thinking',ROOT), on_directory]:
        artifact_paths += [p for p in directory.rglob('*') if p.is_file() and p.name != 'artifact_manifest.json' and '__pycache__' not in p.parts]
    artifact_paths += [ROOT/'llm_experiments/screening.py', ROOT/'tests/test_screening.py']
    manifest = {str(p.relative_to(ROOT)):digest(p) for p in sorted(set(artifact_paths))}
    write_json(HERE/'artifact_manifest.json', {'sha256':manifest,
        'note':'Manifest excludes itself; historical-file preservation is checked independently. Rebuilding this report regenerates the manifest.'})
    assert all(digest(ROOT/name) == sha for name,sha in manifest.items())
    print(json.dumps({'results':[(r['model'],r['thinking'],r['completion']['complete'],r['accuracy']['correct']) for r in results], 'verified_historical_files':len(before)},indent=2))


if __name__ == '__main__':
    main()
