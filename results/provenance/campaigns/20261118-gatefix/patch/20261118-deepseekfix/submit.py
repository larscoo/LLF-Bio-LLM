"""Explicit smoke/full Slurm submission with persistent duplicate guards."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import shlex
import subprocess
import sys
HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(HERE / "runner_source"))
from run_campaign import validate, smoke_gate, write


def selected_conditions(plan, condition=None):
    return [c for c in plan['conditions'] if condition is None or c['id'] == condition]


def submit(plan, phase, conditions, dry_run=False, allow_smoke_truncation=False):
    if allow_smoke_truncation and phase != 'full':
        raise ValueError('--allow-smoke-truncation applies only to the full phase.')
    # Validate every selected smoke test before submitting any full array.
    gates = {c['id']: smoke_gate(plan, c['id'], allow_smoke_truncation=allow_smoke_truncation) for c in conditions} if phase == 'full' else {}
    by_model = {}
    for c in conditions:
        if c['id'] in gates:
            digest = gates[c['id']]['digest']
            if c['model'] in by_model and by_model[c['model']] != digest:
                raise ValueError('Smoke tests used different model digests: ' + c['model'])
            by_model[c['model']] = digest
    for c in conditions:
        group = phase + '-' + c['id']
        reservation = HERE / 'submissions' / (group + '.json')
        if reservation.exists():
            record = json.loads(reservation.read_text())
            if record['state'] == 'submitted':
                print('Already submitted:', group, record['job_id'], flush=True)
                continue
            raise ValueError('Ambiguous/failed submission: inspect squeue and ' + str(reservation))
        cases = [r for r in plan['cases'] if r['condition'] == c['id'] and r['phase'] == phase]
        if any((PROJECT/'experiments/runs'/r['run_id']).exists() or (HERE/'status'/r['group']).exists() for r in cases):
            raise ValueError('Existing case artifacts will not be repeated: ' + group)
        log = str(HERE/'logs'/(group+'-%A_%a.log'))
        command = ['sbatch','--parsable','--partition=students','--gres=gpu:a100:1','--ntasks=1',
                   '--cpus-per-task=8','--mem=128G','--time=12:00:00','--job-name=bio1118-'+c['id'],
                   '--output='+log,'--error='+log]
        if phase == 'full': command += ['--array=0-13%1']
        command += [str(HERE/'run_job.sh'),group]
        print(group, sum(r['expected_count'] for r in cases), 'requests', flush=True)
        if dry_run:
            print(shlex.join(command))
            continue
        record = {'state':'submitting','phase':phase,'condition':c['id'],'command':command,
                  'created_at':datetime.now(timezone.utc).isoformat(),'smoke_gate':gates.get(c['id']),
                  'allow_smoke_truncation':bool(allow_smoke_truncation)}
        with reservation.open('x') as stream:json.dump(record,stream,indent=2)
        # Never automatically repeat a submission with an unknown outcome.
        result = subprocess.run(command,capture_output=True,text=True,timeout=120)
        record.update(stdout=result.stdout,stderr=result.stderr,returncode=result.returncode)
        job_id = result.stdout.strip().split(';')[0]
        if result.returncode or not job_id.isdigit():
            record['state']='submission_unverified'
            write(reservation,record)
            raise RuntimeError('sbatch failed or returned an unknown result; inspect reservation and squeue.')
        record.update(state='submitted',job_id=job_id)
        write(reservation,record)
        print('Submitted',group,job_id,flush=True)


def main():
    plan=json.loads((HERE/'plan.json').read_text())
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase',choices=('smoke','full'),required=True)
    parser.add_argument('--condition',choices=[c['id'] for c in plan['conditions']])
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--allow-smoke-truncation',action='store_true',help='Explicitly accept recorded smoke length-stops; all other gates remain active.')
    args=parser.parse_args();validate(plan)
    conditions=selected_conditions(plan,args.condition)
    if args.dry_run:return submit(plan,args.phase,conditions,True,args.allow_smoke_truncation)
    (HERE/'submissions').mkdir(exist_ok=True);(HERE/'logs').mkdir(exist_ok=True)
    with (HERE/'submissions/.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        submit(plan,args.phase,conditions,allow_smoke_truncation=args.allow_smoke_truncation)


if __name__=='__main__':main()
