"""Run the isolated DeepSeek legacy-compatibility retry; preserve all original campaigns."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
import urllib.request


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
SOURCE = HERE / "runner_source"


def now():
    return datetime.now(timezone.utc).isoformat()


def write(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temporary.replace(path)


def validate(plan, project=SOURCE):
    from llm_experiments.selection import load_dataset, select
    for name, expected in plan['source_sha256'].items():
        if hashlib.sha256((project / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Source/dataset changed: ' + name)
    for name, expected in plan['source_sha256'].items():
        if name.startswith('datasets/') and hashlib.sha256((PROJECT / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Main dataset differs from the frozen DeepSeek dataset: ' + name)
    rows = load_dataset(project / 'datasets/pilot_v3')[0]
    all_ids = {r['id'] for r in rows}
    smoke = {r['id'] for r in select(rows, 'smoke', 42)[0]}
    if len(all_ids) != 140 or len(rows) != 140:
        raise ValueError('Expected 140 original questions.')
    if len({c['run_id'] for c in plan['cases']}) != len(plan['cases']) or len({c['group'] for c in plan['cases']}) != len(plan['cases']):
        raise ValueError('Duplicate case identifiers.')
    for condition in plan['conditions']:
        cases = [c for c in plan['cases'] if c['condition'] == condition['id']]
        for c in cases:
            if c['parameters'] != plan['parameters'] or c['model'] != condition['model'] or c['thinking'] != condition['thinking'] or c['gpus'] != 1:
                raise ValueError('Case differs from its declared condition.')
            if c['expected_count'] != len(c['task_ids']) or len(set(c['task_ids'])) != len(c['task_ids']):
                raise ValueError('Invalid case task IDs.')
        pilot = [c for c in cases if c['phase'] == 'smoke']
        full = [c for c in cases if c['phase'] == 'full']
        ids = [t for c in full for t in c['task_ids']]
        if len(pilot) != 1 or set(pilot[0]['task_ids']) != smoke or len(pilot[0]['task_ids']) != 7:
            raise ValueError('Smoke selection changed.')
        if len(full) != 14 or {c['index'] for c in full} != set(range(14)) or len(ids) != 140 or set(ids) != all_ids or any(len(c['task_ids']) != 10 for c in full):
            raise ValueError('Full chunks must cover all 140 tasks exactly once.')


def smoke_output_acceptable(record, allow_truncation=False):
    """Allow only an explicit, completed length-stop exception; never hide other errors."""
    from llm_experiments.schema import parse_response
    api = record.get('api_response') or {}
    if not record['request_completed']:
        return False
    if record['status'] == 'output_truncated':
        return bool(allow_truncation and api.get('done') is True and api.get('done_reason') == 'length' and record['answer_correct'] is None)
    return (record['status'] == 'completed' and record['response_schema_valid']
            and parse_response(record['raw_response'], record['task_type'])['status'] == 'completed'
            and api.get('done_reason') != 'length')


def execution_smoke_gate(plan, case, here=HERE, project=PROJECT):
    if case['phase'] != 'full':
        return None
    path = here / 'submissions' / ('full-' + case['condition'] + '.json')
    record = json.loads(path.read_text()) if path.exists() else {}
    allow = record.get('allow_smoke_truncation') is True
    if allow and (record.get('phase') != 'full' or record.get('condition') != case['condition']):
        raise ValueError('Invalid smoke-truncation acknowledgement.')
    gate = smoke_gate(plan, case['condition'], project, allow_smoke_truncation=allow)
    if allow and (record.get('smoke_gate') or {}).get('responses_sha256') != gate['responses_sha256']:
        raise ValueError('Smoke evidence changed after the truncation acknowledgement.')
    return gate


def smoke_gate(plan, condition_id, project=PROJECT, allow_smoke_truncation=False):
    """Technical gate only: incorrect scientific answers do not block a full run."""
    from llm_experiments.run import configuration_digest, summarize
    from llm_experiments.schema import parse_response
    case = next(c for c in plan['cases'] if c['condition'] == condition_id and c['phase'] == 'smoke')
    directory = project / 'experiments/runs' / case['run_id']
    config = json.loads((directory / 'config.json').read_text())
    results = [json.loads(line) for line in (directory / 'responses.jsonl').read_text().splitlines()]
    selected_file = directory / 'selected_tasks.json'
    selected = json.loads(selected_file.read_text())['tasks']
    state = json.loads((project / 'mercury_artifacts/campaigns/20261118-deepseekfix/status' / case['group'] / 'state.json').read_text())
    if state['state'] != 'finished' or len(results) != 7 or {r['task_id'] for r in results} != set(case['task_ids']):
        raise ValueError('Smoke test is not complete: ' + condition_id)
    if configuration_digest(config) != config['request_configuration_sha256'] or hashlib.sha256(selected_file.read_bytes()).hexdigest() != config['selected_tasks_sha256']:
        raise ValueError('Smoke configuration/selection hash changed.')
    expected = {**plan['parameters'], 'model': case['model'], 'thinking': case['thinking']}
    if any(config['parameters'][k] != v for k, v in expected.items()) or config['source_sha256'].items() - plan['source_sha256'].items():
        raise ValueError('Smoke source or parameters differ from the full condition.')
    if any(not smoke_output_acceptable(r, allow_smoke_truncation) for r in results):
        raise ValueError('Inspect smoke failures/truncations before submitting the full run: ' + condition_id)
    effective = config['effective_configuration']['thinking']
    requested_value = {'false': False, 'true': True}.get(case['thinking'], case['thinking'])
    if effective.get('verification') != 'supported_api_control' or type(effective.get('value')) is not type(requested_value) or effective.get('value') != requested_value:
        raise ValueError('Smoke Thinking control is not explicit and supported.')
    if any(r.get('thinking_control_warning') for r in results):
        raise ValueError('Inspect contradictory Thinking output before the full run.')
    overall = summarize(selected, results, 'finished')['overall']
    summary = json.loads((directory / 'summary.json').read_text())
    if summary['execution_status'] != 'finished' or overall != summary['overall']:
        raise ValueError('Smoke summary differs from recorded responses.')
    digest = config['model_metadata'].get('digest')
    if not digest or any(r['model_digest'] != digest for r in results):
        raise ValueError('Smoke model identity is not consistent.')
    return {'digest': digest, 'ollama_version': config['model_metadata'].get('backend_version'),
            'run_id': case['run_id'], 'responses_sha256': hashlib.sha256((directory / 'responses.jsonl').read_bytes()).hexdigest(),
            'overall': overall, 'allow_smoke_truncation': bool(allow_smoke_truncation),
            'acknowledged_truncations': overall['truncated_generations'] if allow_smoke_truncation else 0}


def benchmark_command(case, endpoint, python, project=PROJECT):
    params = case['parameters']
    return [python, '-m', 'llm_experiments.run', '--backend', 'ollama', '--endpoint', endpoint,
            '--dataset', str(project / 'datasets/pilot_v3'), '--model', case['model'],
            '--selection', 'ids', '--task-ids', *case['task_ids'], '--selection-seed', '42',
            '--thinking', case['thinking'], '--temperature', str(params['temperature']),
            '--seed', str(params['seed']), '--context-size', str(params['context_size']),
            '--max-tokens', str(params['max_tokens']), '--timeout', str(params['timeout']),
            '--runs-dir', str(project / 'experiments/runs'), '--structured-output', params['structured_output'], '--require-verified-thinking', '--run-id', case['run_id']]


def run(group):
    plan = json.loads((HERE / 'plan.json').read_text())
    validate(plan)
    if not os.environ.get('SLURM_JOB_ID') or not os.environ.get('CUDA_VISIBLE_DEVICES'):
        raise ValueError('A Slurm GPU allocation is required.')
    cases = [c for c in plan['cases'] if c['group'] == group]
    if not cases:
        raise ValueError('Unknown campaign group: ' + group)
    gate = execution_smoke_gate(plan, cases[0])
    for case in cases:
        if (PROJECT / 'experiments/runs' / case['run_id']).exists():
            raise ValueError('Existing run will not be repeated: ' + case['run_id'])
    required_gpus = max(c['gpus'] for c in cases)
    if len(os.environ['CUDA_VISIBLE_DEVICES'].split(',')) != required_gpus:
        raise ValueError('GPU allocation differs from the plan.')
    state_dir = HERE / 'status' / group
    state_dir.mkdir(parents=True, exist_ok=False)
    state = {'group': group, 'slurm_job_id': os.environ['SLURM_JOB_ID'], 'started_at': now(),
             'state': 'starting', 'cases': [], 'gpu_environment': {k: os.environ.get(k) for k in
             ('CUDA_VISIBLE_DEVICES', 'SLURM_JOB_GPUS', 'SLURM_CPUS_PER_TASK', 'SLURM_MEM_PER_NODE')}}
    write(state_dir / 'state.json', state)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    endpoint = 'http://127.0.0.1:' + str(port)
    env = {**os.environ, 'OLLAMA_HOST': '127.0.0.1:' + str(port),
           'OLLAMA_MODELS': '/scratch/coolslars/models/ollama', 'OLLAMA_NO_CLOUD': '1',
           'OLLAMA_NUM_PARALLEL': '1', 'OLLAMA_MAX_LOADED_MODELS': '1',
           'OLLAMA_CONTEXT_LENGTH': str(max(c['parameters']['context_size'] for c in cases)),
           'OLLAMA_LOAD_TIMEOUT': '15m', 'PYTHONDONTWRITEBYTECODE': '1'}
    ollama = '/scratch/coolslars/software/ollama/bin/ollama'
    python = str(PROJECT / '.mercury-venv/bin/python')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def api(route, payload=None, timeout=30):
        body = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(endpoint + route, data=body,
                                         headers={'Content-Type': 'application/json'})
        with opener.open(request, timeout=timeout) as response:
            return json.load(response)

    log = (state_dir / 'ollama.log').open('w')
    server = subprocess.Popen([ollama, 'serve'], env=env, stdout=log, stderr=subprocess.STDOUT,
                              start_new_session=True)
    try:
        for _ in range(120):
            if server.poll() is not None:
                raise RuntimeError('Owned Ollama server exited; see ollama.log.')
            try:
                version = api('/api/version', timeout=2)
                break
            except (OSError, ValueError):
                time.sleep(1)
        else:
            raise RuntimeError('Ollama server did not become ready.')
        if gate and version.get('version') != gate['ollama_version']:
            raise ValueError('Ollama version differs from the smoke test.')
        state.update(endpoint=endpoint, ollama_version=version, state='running', smoke_gate=gate)
        state['gpu_before'] = subprocess.check_output(['/usr/bin/nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv'], text=True)
        write(state_dir / 'state.json', state)
        for case in cases:
            validate(plan)
            case_dir = state_dir / case['run_id']
            case_dir.mkdir()
            print('CASE START', case['run_id'], now(), flush=True)
            if not any(m.get('name') == case['model'] for m in api('/api/tags').get('models', [])):
                with (case_dir / 'pull.log').open('w') as pull_log:
                    subprocess.run([ollama, 'pull', case['model']], env=env, stdout=pull_log,
                                   stderr=subprocess.STDOUT, check=True)
            check_command = [python, '-m', 'llm_experiments.check_backend', '--backend', 'ollama',
                             '--endpoint', endpoint, '--model', case['model'], '--thinking', case['thinking'], '--timeout', '30']
            checked = subprocess.run(check_command, cwd=SOURCE, env=env, capture_output=True, text=True)
            (case_dir / 'backend-check.stdout').write_text(checked.stdout)
            (case_dir / 'backend-check.stderr').write_text(checked.stderr)
            if checked.returncode:
                raise RuntimeError('Backend preflight failed: ' + case['run_id'])
            metadata = json.loads(checked.stdout)
            condition = next(c for c in plan['conditions'] if c['id'] == case['condition'])
            expected_digest = gate['digest'] if gate else condition.get('expected_digest')
            if expected_digest and metadata['metadata'].get('digest') != expected_digest:
                raise ValueError('Existing model digest changed: ' + case['model'])
            # Empty request only loads the model; it does not ask an extra question.
            preload = api('/api/generate', {'model': case['model'], 'stream': False,
                          'keep_alive': '30m', 'options': {'num_ctx': case['parameters']['context_size']}}, timeout=1200)
            write(case_dir / 'preload.json', preload)
            if preload.get('response') or (preload.get('message') or {}).get('content'):
                raise RuntimeError('Unexpected generated content during empty preload.')
            loaded = api('/api/ps')
            write(case_dir / 'gpu-model-placement.json', loaded)
            instance = next((m for m in loaded.get('models', []) if (m.get('name') or m.get('model')) == case['model']), None)
            if not instance or instance.get('size', 0) <= 0 or instance.get('size_vram', 0) < instance['size'] * 0.98:
                raise RuntimeError('Model is not fully resident on the allocated GPU: ' + case['model'])
            command = benchmark_command(case, endpoint, python)
            write(case_dir / 'command.json', {'command': command, 'submitted_at': now()})
            with (case_dir / 'runner.log').open('w') as runner_log:
                finished = subprocess.run(command, cwd=SOURCE, env=env, stdout=runner_log, stderr=subprocess.STDOUT)
            if finished.returncode:
                raise RuntimeError('Runner failed; recorded samples will not be retried: ' + case['run_id'])
            summary = json.loads((PROJECT / 'experiments/runs' / case['run_id'] / 'summary.json').read_text())
            if summary['execution_status'] != 'finished' or summary['overall']['recorded'] != case['expected_count']:
                raise RuntimeError('Incomplete result count: ' + case['run_id'])
            state['cases'].append({'run_id': case['run_id'], 'finished_at': now(), 'overall': summary['overall']})
            write(state_dir / 'state.json', state)
            print('CASE FINISHED', case['run_id'], json.dumps(summary['overall']), flush=True)
            api('/api/generate', {'model': case['model'], 'keep_alive': 0, 'stream': False}, timeout=120)
        state.update(state='finished', finished_at=now())
        write(state_dir / 'state.json', state)
    except BaseException as error:
        state.update(state='failed', failed_at=now(), error=str(error))
        write(state_dir / 'state.json', state)
        raise
    finally:
        if server.poll() is None:
            os.killpg(server.pid, signal.SIGTERM)
            try:
                server.wait(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(server.pid, signal.SIGKILL)
                server.wait()
        log.close()


if __name__ == '__main__':
    sys.path.insert(0, str(SOURCE))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('group', nargs='?')
    parser.add_argument('--validate-only', action='store_true')
    args = parser.parse_args()
    if args.validate_only:
        validate(json.loads((HERE / 'plan.json').read_text()))
        print('Campaign source, dataset and all smoke/full selections verified; no inference performed.')
    elif args.group:
        run(args.group)
    else:
        parser.error('Specify a group or --validate-only.')
