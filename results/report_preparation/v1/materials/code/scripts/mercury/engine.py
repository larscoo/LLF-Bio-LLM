"""Shared Mercury planning, source pinning and Slurm execution for layout v2."""
from datetime import datetime,timezone
import hashlib,json,os,re,shutil,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from llm_experiments.paths import run_directory
DEFAULTS={'context_size':40960,'max_tokens':32768,'timeout':2400,'temperature':0,'seed':42,'structured_output':'schema'}


def now():return datetime.now(timezone.utc).isoformat()
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):
    temporary=path.with_suffix(path.suffix+'.tmp');temporary.write_text(json.dumps(value,indent=2)+'\n');temporary.replace(path)
def folders(root=ROOT):return Path(root)/'results/provenance/campaigns'
def requires_smoke(plan):
    value=plan.get('smoke_required',True)
    if type(value) is not bool:raise ValueError('smoke_required must be boolean.')
    if not value:
        for c in plan['conditions']:
            if not isinstance(c.get('expected_digest'),str) or not re.fullmatch('[a-f0-9]{64}',c['expected_digest']):raise ValueError('Full-only campaigns require pinned model digests.')
    return value


def gpu_count(condition):
    count=condition.get('gpus',1)
    if type(count) is not int or count not in (1,2):raise ValueError('Choose one or two GPUs per condition.')
    return count


def safe_id(value):
    if not isinstance(value,str) or not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}',value):raise ValueError('Use a short campaign/condition ID containing letters, digits, underscores or hyphens.')
    return value


def prepare(config,campaign_id,root=ROOT):
    """Create a fresh plan and frozen sources; never discover or query a model."""
    from llm_experiments.selection import load_dataset,select
    root=Path(root);safe_id(campaign_id);folder=folders(root)/campaign_id
    if folder.exists():raise ValueError('Campaign already exists: '+campaign_id)
    params={**DEFAULTS,**config.get('parameters',{})}
    if set(params)!=set(DEFAULTS) or params['structured_output'] not in ('off','json','schema') or not 0<params['max_tokens']<params['context_size'] or params['timeout']<=0:
        raise ValueError('Unsupported parameters or invalid context/output budget.')
    conditions=config['conditions']
    if not conditions or len({safe_id(c['id']) for c in conditions})!=len(conditions):raise ValueError('Conditions must have unique IDs.')
    smoke_required=requires_smoke(config)
    rows=load_dataset(root/'datasets/pilot_v3')[0];smoke=select(rows,'smoke',42)[0]
    all_ids=[r['id'] for r in select(rows,'full',42)[0]]
    if len(all_ids)!=140:raise ValueError('Expected the original 140-task dataset.')
    plan={'schema_version':2,'campaign_id':campaign_id,'created_at':now(),'parameters':params,'conditions':[],'cases':[],'source_sha256':{},'orchestrator_sha256':{},'read_only':False,'smoke_required':smoke_required}
    files=set()
    for c in conditions:
        source=c.get('source','current')
        if source=='current':relative=Path('.')
        elif source=='deepseek-20261118' and c['model']=='deepseek-r1:70b' and c['thinking']=='true':relative=Path('results/provenance/campaigns/20261118-deepseekfix/runner_source')
        else:raise ValueError('Unsupported compatibility source.')
        source_root=root/relative
        if not isinstance(c['model'],str) or not c['model'].strip() or c['thinking'] not in ('false','true','auto','low','medium','high','xhigh'):raise ValueError('Invalid model or Thinking value.')
        condition={**c,'gpus':gpu_count(c),'source_root':relative.as_posix()};plan['conditions'].append(condition)
        for name in ('llm_experiments','reference_solvers','dataset_pipeline','benchmark'):
            files.update(p for p in (source_root/name).rglob('*') if p.is_file() and p.suffix in ('.py','.json','.txt') and '__pycache__' not in p.parts)
        files.update(p for p in (source_root/'datasets/pilot_v3').glob('*') if p.is_file())
        for phase,chunks in (('smoke',[[r['id'] for r in smoke]]),('full',[all_ids[i:i+10] for i in range(0,140,10)])):
            if phase=='smoke' and not smoke_required:continue
            for index,ids in enumerate(chunks):plan['cases'].append({'condition':c['id'],'model':c['model'],'thinking':c['thinking'],'phase':phase,'index':index,'group':f'{phase}-{c["id"]}-{index:02}','run_id':f'{campaign_id}-{phase}-{c["id"]}-{index:02}','task_ids':ids,'expected_count':len(ids),'gpus':gpu_count(c),'parameters':params})
    files.update(p for p in (root/'datasets/pilot_v3').glob('*') if p.is_file())
    for name in ('campaign.py','engine.py','run_job.sh','run_job.py'):
        p=root/'scripts/mercury'/name
        if p.exists():
            plan['orchestrator_sha256'][str(p.relative_to(root))]=digest(p);files.add(p)
    for name in ('run.py','schema.py','selection.py'):
        p=root/'llm_experiments'/name;plan['orchestrator_sha256'][str(p.relative_to(root))]=digest(p);files.add(p)
    for p in files:plan['source_sha256'][str(p.relative_to(root))]=digest(p)
    folder.mkdir(parents=True)
    for name,h in plan['source_sha256'].items():
        dest=folder/'source_snapshot'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(root/name,dest)
        if digest(dest)!=h:raise ValueError('Source changed during snapshot creation.')
    write(folder/'plan.json',plan)
    return folder/'plan.json'


def validate(plan,folder,root=ROOT):
    root=Path(root);folder=Path(folder)
    if plan.get('schema_version')!=2:raise ValueError('Historical campaigns are read-only. Prepare a fresh v2 plan for a new submission.')
    smoke_required=requires_smoke(plan)
    for name,h in plan['source_sha256'].items():
        if Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('Unsafe snapshot path.')
        if digest(folder/'source_snapshot'/name)!=h:raise ValueError('Frozen input changed: '+name)
        if name.startswith('datasets/') and digest(root/name)!=h:raise ValueError('Current dataset differs from the frozen input.')
    for name,h in plan['orchestrator_sha256'].items():
        if digest(root/name)!=h:raise ValueError('Orchestrator changed after preparation: '+name)
    from llm_experiments.selection import load_dataset,select
    rows=load_dataset(root/'datasets/pilot_v3')[0];expected_ids={r['id'] for r in rows};expected_smoke={r['id'] for r in select(rows,'smoke',42)[0]}
    if len({c['run_id'] for c in plan['cases']})!=len(plan['cases']):raise ValueError('Duplicate run IDs.')
    for condition in plan['conditions']:
        safe_id(condition['id']);cases=[c for c in plan['cases'] if c['condition']==condition['id']]
        for c in cases:
            if c['model']!=condition['model'] or c['thinking']!=condition['thinking'] or c['parameters']!=plan['parameters'] or c['gpus']!=gpu_count(condition) or c['expected_count']!=len(c['task_ids']):raise ValueError('Case differs from its declared condition.')
        smoke=[c for c in cases if c['phase']=='smoke'];full=[c for c in cases if c['phase']=='full'];ids=[t for c in full for t in c['task_ids']]
        valid_smoke=(len(smoke)==1 and set(smoke[0]['task_ids'])==expected_smoke and len(smoke[0]['task_ids'])==7) if smoke_required else not smoke
        if not valid_smoke or set(ids)!=expected_ids or len(full)!=14 or len(ids)!=140 or len(set(ids))!=140 or {c['index'] for c in full}!=set(range(14)):raise ValueError('Invalid smoke/full coverage.')


def smoke_gate(plan,condition_id,folder,root=ROOT,allow=False):
    from llm_experiments.run import configuration_digest,summarize
    from llm_experiments.schema import parse_response
    root=Path(root);case=next(c for c in plan['cases'] if c['phase']=='smoke' and c['condition']==condition_id);directory=run_directory(case['run_id'],root)
    config=json.loads((directory/'config.json').read_text());selected_file=directory/'selected_tasks.json';selected=json.loads(selected_file.read_text())['tasks'];file=directory/'responses.jsonl';rs=[json.loads(l) for l in file.read_text().splitlines()]
    state=json.loads((Path(folder)/'status'/case['group']/'state.json').read_text())
    if state['state']!='finished' or len(rs)!=7 or {r['task_id'] for r in rs}!=set(case['task_ids']):raise ValueError('Smoke test is incomplete.')
    if configuration_digest(config)!=config['request_configuration_sha256'] or digest(selected_file)!=config['selected_tasks_sha256']:raise ValueError('Smoke configuration changed.')
    if any(config['parameters'][k]!=v for k,v in {**plan['parameters'],'model':case['model'],'thinking':case['thinking']}.items()):raise ValueError('Smoke parameters changed.')
    condition=next(c for c in plan['conditions'] if c['id']==condition_id)
    source=Path(folder)/'source_snapshot'/condition['source_root']
    if any(digest(source/name)!=h for name,h in config['source_sha256'].items()):raise ValueError('Smoke source differs from the frozen source.')
    prompt_files={'1.0':'bioinformatics_explanation_v1.txt','2.0':'bioinformatics_explanation_v2.txt'}
    version=config['prompt']['version']
    if version not in prompt_files:raise ValueError('Unsupported smoke prompt version.')
    if digest(source/'llm_experiments/prompts'/prompt_files[version])!=config['prompt']['sha256']:raise ValueError('Smoke prompt differs.')
    for r in rs:
        api=r.get('api_response') or {};trunc=allow and r['status']=='output_truncated' and r['request_completed'] and api.get('done') is True and api.get('done_reason')=='length' and r['answer_correct'] is None
        complete=r['status']=='completed' and r['request_completed'] and r['response_schema_valid'] and parse_response(r['raw_response'],r['task_type'])['status']=='completed' and api.get('done_reason')!='length'
        if not (trunc or complete):raise ValueError('Inspect smoke failures/truncations first; the explicit length-stop acknowledgement does not waive other errors.')
        if r.get('thinking_control_warning'):raise ValueError('Contradictory Thinking output.')
    effective=config['effective_configuration']['thinking'];value={'true':True,'false':False}.get(case['thinking'],case['thinking'])
    if effective.get('verification')!='supported_api_control' or effective.get('value')!=value or type(effective.get('value')) is not type(value):raise ValueError('Explicit Thinking control is unverified.')
    summary=json.loads((directory/'summary.json').read_text())
    if summary['execution_status']!='finished' or summarize(selected,rs,'finished')['overall']!=summary['overall']:raise ValueError('Smoke summary mismatch.')
    model=config['model_metadata']['digest']
    if not model or any(r['model_digest']!=model for r in rs):raise ValueError('Smoke model identity mismatch.')
    return {'digest':model,'ollama_version':config['model_metadata']['backend_version'],'responses_sha256':digest(file),'overall':summary['overall'],'allow_smoke_truncation':bool(allow)}


def benchmark_command(case,endpoint,python,root=ROOT):
    p=case['parameters']
    return [python,'-m','llm_experiments.run','--backend','ollama','--endpoint',endpoint,'--dataset',str(Path(root)/'datasets/pilot_v3'),'--runs-dir',str(Path(root)/'results/archives/runs'),'--model',case['model'],'--selection','ids','--task-ids',*case['task_ids'],'--selection-seed','42','--thinking',case['thinking'],'--temperature',str(p['temperature']),'--seed',str(p['seed']),'--context-size',str(p['context_size']),'--max-tokens',str(p['max_tokens']),'--timeout',str(p['timeout']),'--structured-output',p['structured_output'],'--require-verified-thinking','--run-id',case['run_id']]


def run_case(plan_path,phase,condition_id,index=0):
    import signal,socket,subprocess,time,urllib.request
    PROJECT=ROOT
    HERE=Path(plan_path).resolve().parent
    plan=json.loads(Path(plan_path).read_text());validate(plan,HERE,PROJECT)
    if not os.environ.get('SLURM_JOB_ID') or not os.environ.get('CUDA_VISIBLE_DEVICES'):
        raise ValueError('A Slurm GPU allocation is required.')
    cases=[c for c in plan['cases'] if c['phase']==phase and c['condition']==condition_id and c['index']==index]
    if len(cases)!=1:raise ValueError('Unknown campaign task.')
    group=cases[0]['group']
    condition=next(c for c in plan['conditions'] if c['id']==condition_id)
    SOURCE=HERE/'source_snapshot'/condition['source_root']
    gate=None
    if phase=='full' and requires_smoke(plan):
        record=json.loads((HERE/'submissions'/('full-'+condition_id+'.json')).read_text())
        gate=smoke_gate(plan,condition_id,HERE,PROJECT,allow=record.get('allow_smoke_truncation') is True)
        if gate['responses_sha256']!=record['smoke_gate']['responses_sha256']:raise ValueError('Smoke evidence changed after submission.')
    for case in cases:
        if run_directory(case['run_id'],PROJECT).exists():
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
    if required_gpus>1:env['OLLAMA_SCHED_SPREAD']='1'
    ollama = os.environ.get('OLLAMA_BIN','/scratch/coolslars/software/ollama/bin/ollama')
    python = sys.executable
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
            validate(plan,HERE,PROJECT)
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
                raise RuntimeError('Model is not fully resident on the allocated GPUs: ' + case['model'])
            command = benchmark_command(case, endpoint, python, PROJECT)
            write(case_dir / 'command.json', {'command': command, 'submitted_at': now()})
            with (case_dir / 'runner.log').open('w') as runner_log:
                finished = subprocess.run(command, cwd=SOURCE, env=env, stdout=runner_log, stderr=subprocess.STDOUT)
            if finished.returncode:
                raise RuntimeError('Runner failed; recorded samples will not be retried: ' + case['run_id'])
            summary = json.loads((run_directory(case['run_id'],PROJECT) / 'summary.json').read_text())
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

