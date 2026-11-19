"""Back up this campaign, new runs and exact source/dataset inputs; no inference."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,tarfile
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
plan=json.loads((HERE/'plan.json').read_text())
paths=[PROJECT/'experiments/runs'/c['run_id'] for c in plan['cases'] if (PROJECT/'experiments/runs'/c['run_id']).exists()]
if not paths:raise SystemExit('No new run artifacts to back up yet.')
paths += [HERE]+[PROJECT/f for f in plan['source_sha256']]
archive=Path('/scratch/coolslars')/('LLF-Bio-LLM-campaign-20261118-results-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')+'.tar.gz')
with tarfile.open(archive,'x:gz') as tar:
    for p in paths:tar.add(p,arcname='project/'+str(p.relative_to(PROJECT)))
archive.with_name(archive.name+'.sha256').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n')
print(archive)
