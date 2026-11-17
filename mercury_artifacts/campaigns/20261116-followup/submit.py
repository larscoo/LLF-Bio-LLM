"""Submit explicit follow-up batches; never submit the same group twice."""
import argparse
import fcntl
import json
from pathlib import Path
import shlex
import subprocess
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(PROJECT))
from run_campaign import validate, write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=('format', 'tokens'), required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    plan = json.loads((HERE / 'plan.json').read_text())
    validate(plan)
    groups = list(dict.fromkeys(c['group'] for c in plan['cases'] if c['profile'] == args.phase))
    if args.dry_run:
        submit_groups(plan, groups, dry_run=True)
        return
    (HERE / 'submissions').mkdir(exist_ok=True)
    (HERE / 'logs').mkdir(exist_ok=True)
    with (HERE / 'submissions/.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        submit_groups(plan, groups, dry_run=False)


def submit_groups(plan, groups, dry_run):
    for group in groups:
        reservation = HERE / 'submissions' / (group + '.json')
        if reservation.exists():
            saved = json.loads(reservation.read_text())
            if saved['state'] == 'submitted':
                print('Already submitted:', group, saved['job_id'], flush=True)
                continue
            raise RuntimeError('Submission has an unresolved outcome; inspect squeue and ' + str(reservation))
        cases = [c for c in plan['cases'] if c['group'] == group]
        if any((PROJECT / 'experiments/runs' / c['run_id']).exists() for c in cases) or (HERE / 'status' / group).exists():
            raise RuntimeError('Existing follow-up artifacts will not be repeated: ' + group)
        gpus = max(c['gpus'] for c in cases)
        command = ['sbatch', '--parsable', '--partition=students', f'--gres=gpu:a100:{gpus}',
                   '--ntasks=1', f'--cpus-per-task={16 if gpus == 2 else 8}',
                   f'--mem={320 if gpus == 2 else 128}G', '--time=12:00:00',
                   '--job-name=bio1116-' + group,
                   '--output=' + str(HERE / 'logs' / (group + '-%j.log')),
                   '--error=' + str(HERE / 'logs' / (group + '-%j.log')),
                   str(HERE / 'run_job.sh'), group]
        print(f"{group}: {sum(c['expected_count'] for c in cases)} requests, {gpus} GPU(s)", flush=True)
        if dry_run:
            print(shlex.join(command))
            continue
        record = {'state': 'submitting', 'group': group, 'command': command,
                  'created_at': datetime.now(timezone.utc).isoformat()}
        with reservation.open('x') as stream:
            json.dump(record, stream, indent=2)
        # Keep the reservation on failure/interruption: an ambiguous submission is not retried.
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
        record.update(stdout=result.stdout, stderr=result.stderr, returncode=result.returncode)
        if result.returncode:
            record['state'] = 'submission_failed'
            write(reservation, record)
            raise RuntimeError('sbatch failed: ' + result.stderr)
        job_id = result.stdout.strip().split(';')[0]
        if not job_id.isdigit():
            record['state'] = 'submission_unverified'
            write(reservation, record)
            raise RuntimeError('Unexpected sbatch response; inspect the submission record.')
        record.update(state='submitted', job_id=job_id)
        write(reservation, record)
        print('Submitted:', group, job_id, flush=True)


if __name__ == '__main__':
    main()
