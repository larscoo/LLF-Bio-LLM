"""Run explicit Mercury follow-up conditions inside Slurm; preserve baseline samples."""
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


def now():
    return datetime.now(timezone.utc).isoformat()


def write(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temporary.replace(path)


def validate(plan, project=PROJECT):
    from llm_experiments.selection import load_dataset
    for name, expected in {**plan['source_sha256'], **plan['baseline_sha256']}.items():
        if hashlib.sha256((project / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Source/dataset/baseline changed: ' + name)
    rows = load_dataset(project / 'datasets/pilot_v3')[0]
    valid_ids = {r['id'] for r in rows}
    if len(rows) != 140 or len(valid_ids) != 140:
        raise ValueError('Expected 140 original unique questions.')
    run_ids = [c['run_id'] for c in plan['cases']]
    if len(set(run_ids)) != len(run_ids):
        raise ValueError('Duplicate follow-up run IDs.')
    for case in plan['cases']:
        ids = case['task_ids']
        if not ids or len(ids) != len(set(ids)) or not set(ids) <= valid_ids or len(ids) != case['expected_count']:
            raise ValueError('Invalid follow-up task selection: ' + case['run_id'])
        baseline = project / 'experiments/runs' / case['baseline_run']
        records = [json.loads(line) for line in (baseline / 'responses.jsonl').read_text().splitlines()]
        selected = {r['task_id'] for r in records if r['status'] == 'output_truncated'} if case['profile'] == 'tokens' else {r['task_id'] for r in records}
        if not set(ids) <= selected or (case['profile'] == 'format' and set(ids) != selected):
            raise ValueError('Task selection is outside its declared baseline condition.')
        config = json.loads((baseline / 'config.json').read_text())
        if case['model'] != config['parameters']['model'] or case['thinking'] != config['parameters']['thinking']:
            raise ValueError('Model/Thinking differs from the declared baseline.')
        if case['profile'] not in ('format', 'tokens'):
            raise ValueError('Unknown follow-up profile.')
        params = case['parameters']
        expected_params = dict(plan['profiles'][case['profile']])
        if case['profile'] == 'tokens' and case['model'] in ('qwen3:32b', 'gemma3:27b') and case['thinking'] == 'false':
            expected_params['structured_output'] = 'schema'
        if params != expected_params:
            raise ValueError('Case parameters differ from the declared profile.')
        if params['context_size'] <= params['max_tokens'] or case['gpus'] not in (1, 2):
            raise ValueError('Invalid context/output budget or GPU request.')
        if case['profile'] == 'format' and params['structured_output'] != 'schema':
            raise ValueError('Format follow-ups require schema-constrained output.')
    # Token subsets must cover every original truncation exactly once per baseline.
    for baseline in {c['baseline_run'] for c in plan['cases']}:
        selected = [t for c in plan['cases'] if c['baseline_run'] == baseline and c['profile'] == 'tokens' for t in c['task_ids']]
        records = [json.loads(line) for line in (project / 'experiments/runs' / baseline / 'responses.jsonl').read_text().splitlines()]
        expected = {r['task_id'] for r in records if r['status'] == 'output_truncated'}
        if len(selected) != len(set(selected)) or set(selected) != expected:
            raise ValueError('Token follow-ups must cover each original truncation once.')


def benchmark_command(case, endpoint, python, project=PROJECT):
    params = case['parameters']
    return [python, '-m', 'llm_experiments.run', '--backend', 'ollama', '--endpoint', endpoint,
            '--dataset', str(project / 'datasets/pilot_v3'), '--model', case['model'],
            '--selection', 'ids', '--task-ids', *case['task_ids'], '--selection-seed', '42',
            '--thinking', case['thinking'], '--temperature', str(params['temperature']),
            '--seed', str(params['seed']), '--context-size', str(params['context_size']),
            '--max-tokens', str(params['max_tokens']), '--timeout', str(params['timeout']),
            '--structured-output', params['structured_output'], '--run-id', case['run_id']]


def run(group):
    plan = json.loads((HERE / 'plan.json').read_text())
    validate(plan)
    if not os.environ.get('SLURM_JOB_ID') or not os.environ.get('CUDA_VISIBLE_DEVICES'):
        raise ValueError('A Slurm GPU allocation is required.')
    cases = [c for c in plan['cases'] if c['group'] == group]
    if not cases:
        raise ValueError('Unknown campaign group: ' + group)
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
        state.update(endpoint=endpoint, ollama_version=version, state='running')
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
            checked = subprocess.run(check_command, cwd=PROJECT, env=env, capture_output=True, text=True)
            (case_dir / 'backend-check.stdout').write_text(checked.stdout)
            (case_dir / 'backend-check.stderr').write_text(checked.stderr)
            if checked.returncode:
                raise RuntimeError('Backend preflight failed: ' + case['run_id'])
            metadata = json.loads(checked.stdout)
            if case.get('expected_digest') and metadata['metadata'].get('digest') != case['expected_digest']:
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
                finished = subprocess.run(command, cwd=PROJECT, env=env, stdout=runner_log, stderr=subprocess.STDOUT)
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
    sys.path.insert(0, str(PROJECT))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('group', nargs='?')
    parser.add_argument('--validate-only', action='store_true')
    args = parser.parse_args()
    if args.validate_only:
        validate(json.loads((HERE / 'plan.json').read_text()))
        print('Follow-up source, dataset, baseline evidence and task selections verified; no inference performed.')
    elif args.group:
        run(args.group)
    else:
        parser.error('Specify a group or --validate-only.')
