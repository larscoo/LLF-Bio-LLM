"""Install the Thinking extension only over the exact recorded project sources."""
from pathlib import Path
import hashlib
import json
import os
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def install(project=PROJECT,here=HERE):
    manifest=json.loads((here/'patch_manifest.json').read_text())
    plan=json.loads((here/'plan.json').read_text())
    # Check all source/dataset inputs before the first change; preserve existing results.
    for name,expected in plan['source_sha256'].items():
        allowed={expected}
        if name in manifest:allowed.add(manifest[name]['before'])
        if sha(project/name) not in allowed:raise ValueError('Unexpected local source/dataset; no installation: '+name)
    for name,v in manifest.items():
        if sha(here/'patch'/Path(name).name)!=v['after']:raise ValueError('Corrupt patch: '+name)
    for name,v in manifest.items():
        target=project/name
        if sha(target)==v['after']:continue
        backup=here/'source_backup'/name;backup.parent.mkdir(parents=True,exist_ok=True)
        if backup.exists() and sha(backup)!=v['before']:raise ValueError('Unexpected backup: '+name)
        if not backup.exists():
            with backup.open('xb') as stream:stream.write(target.read_bytes())
        temporary=target.with_name(target.name+'.mercury1118.tmp')
        with temporary.open('xb') as stream:
            stream.write((here/'patch'/Path(name).name).read_bytes());stream.flush();os.fsync(stream.fileno())
        temporary.replace(target)
    print('Thinking extension installed/verified; original source files preserved in source_backup/.')

if __name__=='__main__':install()
