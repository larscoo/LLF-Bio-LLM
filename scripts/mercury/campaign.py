"""One local entry point for Mercury plans, progress, backups and explicit submission."""
import argparse,fcntl,json,subprocess,sys,tarfile
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).resolve().parent))
from llm_experiments.paths import run_directory
from engine import prepare,validate,smoke_gate,folders,write,digest,safe_id,gpu_count,requires_smoke


def load_campaign(campaign,root=ROOT):
    safe_id(campaign);folder=folders(root)/campaign
    return folder,json.loads((folder/'plan.json').read_text())


def command(action,campaign,phase=None,condition=None,allow_smoke_truncation=False,dry_run=False,root=ROOT):
    """Pure command constructor for external callers; does not execute anything."""
    safe_id(campaign)
    if action=='submit' and phase not in ('smoke','full'):raise ValueError('Choose smoke/full explicitly.')
    if allow_smoke_truncation and (action!='submit' or phase!='full'):raise ValueError('Length-stop acknowledgement applies only to full submission.')
    cmd=[sys.executable,str(Path(root)/'scripts/mercury/campaign.py'),action,'--campaign',campaign]
    if phase:cmd+=['--phase',phase]
    if condition:cmd+=['--condition',condition]
    if allow_smoke_truncation:cmd+=['--allow-smoke-truncation']
    if dry_run:cmd+=['--dry-run']
    return cmd


def progress(campaign,root=ROOT):
    root=Path(root);_,plan=load_campaign(campaign,root);out=[]
    for condition in plan['conditions']:
        if campaign=='20261118' and condition['id']=='deepseek70-on' and (folders(root)/'20261118-deepseekfix/plan.json').exists():continue
        for phase in ('smoke','full'):
            cases=[c for c in plan['cases'] if c.get('condition')==condition['id'] and c.get('phase')==phase];records=[]
            if not cases:continue
            for c in cases:
                p=run_directory(c['run_id'],root)/'responses.jsonl'
                if p.exists():
                    for line in p.read_text().splitlines():
                        try:records.append(json.loads(line))
                        except json.JSONDecodeError:pass
            out.append({'condition':condition['id'],'phase':phase,'selected':sum(c['expected_count'] for c in cases),'recorded':len(records),'correct':sum(r['answer_correct'] is True for r in records),'truncated':sum(r['status']=='output_truncated' for r in records),'format':sum(r['status'].startswith('invalid_') for r in records),'failed':sum(r['status']=='request_failed' for r in records)})
    return out


def submit(plan,folder,phase,conditions,allow=False,dry_run=False,root=ROOT):
    root=Path(root);folder=Path(folder);validate(plan,folder,root)
    if allow and phase!='full':raise ValueError('Length-stop acknowledgement is full-phase only.')
    if not requires_smoke(plan) and (phase!='full' or allow):raise ValueError('Full-only campaign: submit full without smoke acknowledgement.')
    gates={c['id']:smoke_gate(plan,c['id'],folder,root,allow) for c in conditions} if phase=='full' and requires_smoke(plan) else {}
    weights={}
    for c in conditions:
        if c['id'] in gates:
            pinned=gates[c['id']]['digest']
            if c['model'] in weights and weights[c['model']]!=pinned:raise ValueError('Different smoke weights for the same model tag.')
            weights[c['model']]=pinned
    for c in conditions:
        group=phase+'-'+c['id'];reservation=folder/'submissions'/(group+'.json')
        if reservation.exists():
            old=json.loads(reservation.read_text())
            if old['state']=='submitted':print('Already submitted',group,old['job_id']);continue
            raise ValueError('Inspect ambiguous submission before retrying: '+str(reservation))
        cases=[x for x in plan['cases'] if x['condition']==c['id'] and x['phase']==phase]
        if any(run_directory(x['run_id'],root).exists() or (folder/'status'/x['group']).exists() for x in cases):raise ValueError('Existing run artifacts will not be repeated.')
        log=str(folder/'logs'/(group+'-%A_%a.log'))
        args=['sbatch','--parsable','--partition=students','--gres=gpu:a100:'+str(gpu_count(c)),'--ntasks=1','--cpus-per-task=8','--mem=128G','--time=12:00:00','--job-name='+group,'--output='+log,'--error='+log]
        if phase=='full':args+=['--array=0-13%1']
        args+=[str(root/'scripts/mercury/run_job.sh'),str(folder/'plan.json'),phase,c['id']]
        print(group,sum(x['expected_count'] for x in cases),'requests')
        if dry_run:
            import shlex
            print(shlex.join(args));continue
        record={'state':'submitting','phase':phase,'condition':c['id'],'command':args,'allow_smoke_truncation':bool(allow),'smoke_gate':gates.get(c['id']),'created_at':datetime.now(timezone.utc).isoformat()}
        with reservation.open('x') as f:json.dump(record,f,indent=2)
        result=subprocess.run(args,capture_output=True,text=True,timeout=120);job=result.stdout.strip().split(';')[0]
        record.update(stdout=result.stdout,stderr=result.stderr,returncode=result.returncode)
        if result.returncode or not job.isdigit():
            record['state']='submission_unverified';write(reservation,record);raise ValueError('sbatch outcome unverified; inspect reservation and queue.')
        record.update(state='submitted',job_id=job);write(reservation,record);print('Submitted',job)


def backup(campaign,output=None,root=ROOT):
    root=Path(root);folder,plan=load_campaign(campaign,root)
    runs=[run_directory(c['run_id'],root) for c in plan['cases'] if run_directory(c['run_id'],root).exists()]
    if not runs:raise ValueError('No recorded runs to back up.')
    paths=[folder,*runs]
    for p in paths:
        if any(p.rglob('active_request.json')) or any(p.rglob('active_retry_request.json')):raise ValueError('Inspect active/interrupted markers before taking a backup.')
    output=Path(output) if output else root/'results/archives'/f'{campaign}-results-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}.tar.gz'
    output=output.resolve()
    if any(output==p.resolve() or p.resolve() in output.parents for p in paths):raise ValueError('Backup output must be outside its input directories.')
    output.parent.mkdir(parents=True,exist_ok=True)
    snapshots={p:digest(p) for parent in paths for p in parent.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='run.lock'}
    if any(p.is_symlink() for p in snapshots):raise ValueError('Backup symlinks are unsupported.')
    with tarfile.open(output,'x:gz') as tar:
        for p,h in snapshots.items():
            if digest(p)!=h:raise ValueError('Input changed during backup.')
            tar.add(p,arcname=str(p.relative_to(root)),recursive=False)
    output.with_name(output.name+'.sha256').write_text(digest(output)+'  '+output.name+'\n');print(output);return output


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('list','status','prepare','submit','backup'))
    p.add_argument('--campaign');p.add_argument('--config',type=Path);p.add_argument('--id');p.add_argument('--phase',choices=('smoke','full'));p.add_argument('--condition');p.add_argument('--allow-smoke-truncation',action='store_true');p.add_argument('--dry-run',action='store_true');p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.action=='list':
        for f in sorted(folders().glob('*/plan.json')):
            plan=json.loads(f.read_text());print(f.parent.name,'(new plan)' if plan.get('schema_version')==2 else '(historical, read-only)')
        return
    if a.action=='prepare':
        if not a.config or not a.id:p.error('prepare requires --config and a fresh --id.')
        print(prepare(json.loads(a.config.read_text()),a.id));return
    if a.action=='status':
        campaigns=[a.campaign] if a.campaign else [f.parent.name for f in sorted(folders().glob('*/plan.json')) if 'conditions' in json.loads(f.read_text())]
        for c in campaigns:
            print('\nCampaign',c)
            for row in progress(c):print(f"{row['condition']:20} {row['phase']:5} {row['recorded']:3}/{row['selected']:3} recorded; correct={row['correct']}; truncated={row['truncated']}; format={row['format']}; failed={row['failed']}")
        return
    if not a.campaign:p.error('Choose --campaign explicitly.')
    if a.action=='backup':backup(a.campaign,a.output);return
    if not a.phase:p.error('submit requires --phase.')
    folder,plan=load_campaign(a.campaign);validate(plan,folder)
    conditions=[c for c in plan['conditions'] if not a.condition or c['id']==a.condition]
    if not conditions:p.error('Unknown condition.')
    if a.dry_run:return submit(plan,folder,a.phase,conditions,a.allow_smoke_truncation,True)
    (folder/'submissions').mkdir(exist_ok=True);(folder/'logs').mkdir(exist_ok=True)
    with (folder/'submissions/.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);submit(plan,folder,a.phase,conditions,a.allow_smoke_truncation)

if __name__=='__main__':main()
