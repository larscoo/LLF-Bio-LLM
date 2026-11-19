"""Install only the four known campaign scripts, preserving previous versions."""
from pathlib import Path
import hashlib,json,os
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def install(project=PROJECT,here=HERE):
    manifest=json.loads((here/'manifest.json').read_text())
    for name,v in manifest.items():
        if sha(project/name) not in (v['before'],v['after']):raise ValueError('Unexpected script version; no overwrite: '+name)
        if sha(here/v['payload'])!=v['after']:raise ValueError('Corrupt patch: '+name)
    for name,v in manifest.items():
        target=project/name
        if sha(target)==v['after']:continue
        backup=here/'original_scripts'/name;backup.parent.mkdir(parents=True,exist_ok=True)
        if backup.exists() and sha(backup)!=v['before']:raise ValueError('Unexpected backup: '+name)
        if not backup.exists():
            with backup.open('xb') as f:f.write(target.read_bytes())
        temporary=target.with_name(target.name+'.gatefix.tmp')
        with temporary.open('xb') as f:f.write((here/v['payload']).read_bytes());f.flush();os.fsync(f.fileno())
        temporary.replace(target)
    print('Campaign gate scripts installed/verified. Defaults remain strict; core source and all existing results are unchanged.')
if __name__=='__main__':install()
