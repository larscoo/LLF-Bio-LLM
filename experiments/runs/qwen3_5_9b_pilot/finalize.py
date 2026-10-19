"""Final local integrity checks; no inference or historical writes."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
import evaluate_pilot as e


def verify_relocation():
    origin=e.HERE/'relocation_origin'
    if not origin.exists():return None
    original=e.read_json(origin/'original_files_sha256.json')
    assert not (e.ROOT/'experiments/qwen3_5_9b_pilot').exists()
    unchanged=[]
    for relative,sha in original.items():
        path=e.HERE/relative
        # Frozen inference observations, diagnostics, question snapshots and
        # original instructions must stay byte-for-byte identical.
        frozen=(path.name in ('requests.jsonl','responses.jsonl','selected_tasks.json',
            'response_schemas.json','request.md') or path.name.startswith('diagnostic_'))
        if frozen:
            assert e.digest(path)==sha,relative
            unchanged.append(relative)
    assert e.read_json(e.HERE/'evaluation_summary.json')==e.read_json(origin/'evaluation_summary.json')
    configs={}
    for name in e.NAMES:
        before=e.read_json(origin/name/'config.json');after=e.read_json(e.HERE/name/'config.json')
        assert all(after[k]==v for k,v in before.items() if k not in ('source_sha256','request_configuration_sha256'))
        assert after['relocation']['original_request_configuration_sha256']==before['request_configuration_sha256']
        from llm_experiments.run import configuration_digest
        assert configuration_digest(after)==after['request_configuration_sha256']
        configs[name]={'original_snapshot_sha256':e.digest(origin/name/'config.json'),
            'original_request_configuration_sha256':before['request_configuration_sha256'],
            'relocated_request_configuration_sha256':after['request_configuration_sha256']}
    result={'original_directory':'experiments/qwen3_5_9b_pilot',
        'current_directory':str(e.HERE.relative_to(e.ROOT)),'old_directory_absent':True,
        'frozen_artifacts_byte_identical':unchanged,'scientific_results_unchanged':True,
        'inference_configuration_values_unchanged':True,'model_requests_repeated':0,
        'configuration_provenance':configs,
        'historical_paths_policy':'Old paths retained only in original instructions, provenance snapshots and explicit relocation metadata.'}
    e.write_json(e.HERE/'relocation_verification.json',result)
    return result


def main():
    relocation=verify_relocation()
    tests=[]
    for directory in ('tests','experiments/error_analysis','experiments/runs/qwen3_5_9b_pilot'):
        command=[sys.executable,'-m','unittest','discover','-s',directory,'-p','test_*.py','-q']
        p=subprocess.run(command,cwd=e.ROOT,text=True,capture_output=True)
        output=p.stdout+p.stderr;match=re.search(r'Ran (\d+) tests?',output)
        tests.append({'command':command,'returncode':p.returncode,'tests':int(match[1]) if match else None,'output':output})
    e.write_json(e.HERE/'test_results.json',{'total_tests':sum(t['tests'] or 0 for t in tests),'all_passed':all(t['returncode']==0 for t in tests),'suites':tests})
    (e.HERE/'test_results.txt').write_text('\n\n'.join(' '.join(t['command'])+'\n'+t['output'] for t in tests))
    assert all(t['returncode']==0 for t in tests)
    protected=e.read_json(e.HERE/'protected_source_hashes.json')
    changed=[p for p,sha in protected.items() if not (e.ROOT/p).is_file() or e.digest(e.ROOT/p)!=sha]
    manifest=e.read_json(e.HERE/'model_artifact_manifest.json');model=Path(manifest['directory'])
    model_files={p:{'sha256':e.digest(model/p),'size_bytes':(model/p).stat().st_size} for p in manifest['files']}
    assert model_files==manifest['files'],'Model artifact changed.'
    baseline=e.read_json(e.ROOT/'experiments/runs/20261015T091903Z-b6a13494/selected_tasks.json')['tasks']
    keys=('id','task_type','question','input','difficulty')
    payloads={};checks={};criterion_count=0
    for name in e.NAMES:
        d=e.HERE/name;requests=e.records(d/'requests.jsonl');responses=e.records(d/'responses.jsonl')
        ms=e.records(d/'metrics.jsonl');cfg=e.read_json(d/'config.json');rows=e.read_json(d/'selected_tasks.json')['tasks']
        assert len(requests)==len(responses)==len(ms)==len(rows)==7
        assert [r['task_id'] for r in requests]==[r['task_id'] for r in responses]==[r['id'] for r in baseline]
        assert len({r['task_id'] for r in responses})==7
        assert all(all(a[k]==b[k] for k in keys) for a,b in zip(rows,baseline))
        assert cfg['prompt']['sha256']=='e57f6ccacd1553a1aa102ed84f47bdb485ed530ce3e7eef5c715a7f088f7f05a'
        assert all(e.digest(e.ROOT/p)==sha for p,sha in cfg['source_sha256'].items())
        assert e.digest(d/'selected_tasks.json')==cfg['selected_tasks_sha256']
        assert e.digest(d/'response_schemas.json')==cfg['response_schemas_sha256']
        for request,response,m in zip(requests,responses,ms):
            p=request['payload'];assert request['attempt']==1 and request['timeout_seconds']==300
            assert json.loads(request['request_body'])==p
            assert p['model']=='qwen/qwen3.5-9b' and p['context_length']==6144 and p['max_output_tokens']==4096
            assert p['reasoning']==('off' if name=='thinking_off' else 'on')
            assert not any(k in p for k in ('reasoning_effort','reasoning_budget','seed'))
            assert p['input']==next(r['question'] for r in rows if r['id']==request['task_id'])
            assert p['system_prompt']==cfg['prompt']['content']
            assert response['usage']['input_tokens']+4096<=6144
            assert m['reported_reasoning_tokens']==response['api_response']['stats']['reasoning_output_tokens']
            assert m['estimated_reasoning_tokens'] is None and m['final_answer_tokens'] is None
            assert m['model_instance_id']=='qwen/qwen3.5-9b:3' and m['post_run_instance_context_length']==6144
            if name=='thinking_off':assert m['reasoning_absence_verified']
            else:assert m['reported_reasoning_tokens']>0 and m['reasoning_segment_present'] and response['effective_thinking'] is True
            if m['output_limit_reached']:assert m['answer_correctness']=='Not complete' and not m['strict_success']
        payloads[name]=[{k:v for k,v in r['payload'].items() if k!='reasoning'} for r in requests]
        checks[name]={'primary_attempts':7,'unique_tasks':7,'recorded_request_attempts':[r['attempt'] for r in requests],
            'prompt_token_counts':[r['usage']['input_tokens'] for r in responses],
            'all_frozen_source_hashes_match':True,'thinking_behavior_consistent':True,
            'zero_separate_reasoning_verified':name=='thinking_off',
            'native_context_limits_echoed_per_response':False,'response_instance_post_run_context':6144,
            'response_instance_id':'qwen/qwen3.5-9b:3'}
    assert payloads[e.NAMES[0]]==payloads[e.NAMES[1]],'Controls differ beyond thinking.'
    full={r['id']:r for r in e.records(e.ROOT/'datasets/pilot_v3/dataset.jsonl')}
    assessments=e.records(e.HERE/'rubric_v1_1_assessments.jsonl');assert len(assessments)==14
    for a in assessments:
        row=full[a['task_id']];e.validate_assessment(a,row)
        assert a['label'] is None and a['human_validated'] is False and a['requires_adjudication']
        app=row['rubric']['criteria_applicability'];assert set(a['criterion_assessments'])==set(app)
        assert all(c['status']==(None if app[k] else 'Not applicable') for k,c in a['criterion_assessments'].items())
        criterion_count+=len(a['criterion_assessments'])
    assert criterion_count==92
    required=('capability_report.md','experiment_config.json','runtime_metadata.json','answer_evaluations.jsonl',
        'response_classifications.jsonl','rubric_v1_1_assessments.jsonl','manual_review_queue.csv',
        'configuration_comparison.csv','task_comparison.csv','pilot_report.md')
    assert all((e.HERE/p).is_file() for p in required)
    assert not changed
    verification={'protected_files_checked':len(protected),'protected_files_unchanged':not changed,'changed_files':changed,
        'model_files_rehashed':model_files,'model_artifact_unchanged':True,'primary_records':14,
        'per_configuration':checks,'matched_payloads_except_reasoning':True,'no_retries':True,
        'all_92_criterion_records_present':True,'all_applicable_criteria_unassessed':True,
        'historical_assessments_unchanged':True,'all_tests_passed':True,'tests_passed':sum(t['tests'] for t in tests),
        'no_additional_inference_during_analysis':True,
        'relocation_verified':relocation is not None,
        'limitation':'Effective per-response context/output limits not echoed; active runtime version and per-sampler effects unavailable.'}
    e.write_json(e.HERE/'preservation_verification.json',verification)
    files={str(p.relative_to(e.HERE)):e.digest(p) for p in sorted(e.HERE.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json'}
    e.write_json(e.HERE/'artifact_manifest.json',{'files_sha256':files,'policy':'Manifest excludes itself and Python bytecode caches; response/request files included in full.'})
    print(json.dumps({'tests_passed':verification['tests_passed'],'protected_files_unchanged':len(protected),'primary_records':14,'criterion_records':92,'model_files_unchanged':len(model_files)},indent=2))


if __name__=='__main__':main()
