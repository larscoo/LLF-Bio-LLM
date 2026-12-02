"""Read-only resolution of explicitly recorded Windows filename renames.

Historical manifests and scientific bytes are immutable. Validators requiring
canonical full-hash basenames run against an exact temporary copy, not a repair
of the preserved archive. Unknown changes or extra scientific files fail.
"""
from pathlib import Path
import shutil

from . import judge_review_runtime as rt

BASE = Path('results/reports/smoke_final_acceptance/verification')


def resolve(root, slot):
    root = Path(root)
    if slot not in ('judge_a','judge_b'):
        raise ValueError('Unknown smoke judge slot')
    archive = BASE/'evidence/original_smoke_distribution'/slot/'smoke_test'
    prefix = slot+'/smoke_test/'
    snapshot = rt.read_json(root/BASE/'original_smoke_file_hashes.json')
    expected = {k[len(prefix):]:h for k,h in snapshot.items() if k.startswith(prefix)}
    renames = rt.read_json(root/'docs/windows_filename_renames.json')['renames']
    if len({r['old'] for r in renames})!=len(renames) or len({r['new'] for r in renames})!=len(renames):
        raise ValueError('Ambiguous documented rename map')
    aliases = {r['old']:r for r in renames}
    files = {}
    for name,sha in expected.items():
        if Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('Unsafe historical path')
        old = archive/name
        record = aliases.get(str(old))
        actual = Path(record['new']) if record else old
        if record and (record['sha256']!=sha or not actual.is_relative_to(archive)):
            raise ValueError('Rename is not bound to historical bytes/scope')
        if not (root/actual).is_file() or rt.digest(root/actual)!=sha:
            raise ValueError('Historical scientific bytes differ or are missing')
        if record and (root/old).exists():
            raise ValueError('Ambiguous canonical and renamed copies')
        files[name] = root/actual
    actual_files = {p for p in (root/archive).rglob('*') if p.is_file()}
    if len(set(files.values()))!=len(files):
        raise ValueError('Duplicate historical alias target')
    extras = actual_files-set(files.values())
    incidental = []
    for p in extras:
        if p != root/archive/'.DS_Store' or p.read_bytes()[:8]!=bytes.fromhex('0000000142756431'):
            raise ValueError('Unexpected archived evidence file')
        incidental.append({'path':str(p.relative_to(root)),'sha256':rt.digest(p),'kind':'explicitly reported Finder metadata; not a scientific record'})
    return files, {'slot':slot,'historical_records':len(files),'all_snapshot_bytes_match':True,
                   'rename_map_sha256':rt.digest(root/'docs/windows_filename_renames.json'),
                   'incidental_metadata':incidental,'source_modified':False}


def canonical_copy(root, slot, destination):
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError('Choose a fresh temporary evidence destination')
    files,report = resolve(root,slot)
    for name,source in files.items():
        if len(name)>150:
            raise ValueError('Temporary canonical path exceeds naming target')
        target = destination/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
        if rt.digest(target)!=rt.digest(source):
            raise ValueError('Temporary evidence bytes changed')
    return report
