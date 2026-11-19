"""Verify pre-cleanup scientific files and inventories through the relocation map."""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def resolve(path, moves):
    path=Path(path).as_posix();seen=set()
    while True:
        if path in seen:raise ValueError('Relocation cycle.')
        seen.add(path);updated=path
        for old,new in sorted(moves,key=lambda x:len(x[0]),reverse=True):
            if path==old or path.startswith(old+'/'):updated=new+path[len(old):];break
        if updated==path:return path
        path=updated


def verify(root=ROOT, all_checkpoint_files=False):
    root=Path(root);manifest=json.loads((root/'results/provenance/layout/repository-cleanup-manifest.json').read_text())
    deleted={x['old_path']:x for x in manifest['files'] if x['status']=='deleted_runtime_lock'}
    for item in manifest['files']:
        if item['status']=='deleted_runtime_lock':
            if item['before_sha256']!=hashlib.sha256(b'').hexdigest():raise ValueError('Deletion exception is not an empty runtime lock.')
            continue
        original=item['old_path']
        protected=original.startswith(('experiments/runs/','experiments/fabian/','mercury_artifacts/campaigns/','mercury_artifacts/reports/')) or original=='run3_truncated_traces.json'
        if not all_checkpoint_files and (not protected or item['status'] in ('documentation_updated','maintenance_code_updated')):
            continue
        path=root/item['new_path']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=item['after_sha256']:raise ValueError('Cleanup inventory mismatch: '+str(path))
        if item['status'] in ('preserved','moved') and item['before_sha256']!=item['after_sha256']:raise ValueError('Original bytes changed: '+str(path))
    removed_cache=set(manifest['removed_local_cache_files'])
    count=0
    for file in (root/'results/provenance/reviews').glob('*-import-manifest.json'):
        old=json.loads(file.read_text())
        for item in old['files']:
            name=item['path']
            if name in deleted:
                if item['sha256']!=deleted[name]['before_sha256']:raise ValueError('Deletion provenance mismatch: '+name)
                continue
            relocated=resolve(name,manifest['moves'])
            if relocated in removed_cache and (Path(relocated).suffix in ('.pyc','.pyo') or Path(relocated).name=='.DS_Store'):
                continue
            actual=root/relocated
            if not actual.is_file() or hashlib.sha256(actual.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Original import mismatch: '+str(actual))
            count+=1
    fabian=root/resolve('experiments/fabian/import_validation.json',manifest['moves'])
    for name,h in json.loads(fabian.read_text())['source_files_sha256'].items():
        old='experiments/fabian/'+name
        if old in deleted:
            if deleted[old]['before_sha256']!=h:raise ValueError('Fabian lock provenance mismatch.')
            continue
        path=root/resolve(old,manifest['moves'])
        if hashlib.sha256(path.read_bytes()).hexdigest()!=h:raise ValueError('Fabian original mismatch: '+str(path))
        count+=1
    legacy_checked=0
    for entry in json.loads((root/'results/provenance/legacy-summaries.json').read_text()):
        archive=root/resolve(entry['source_archive'],manifest['moves'])
        if not archive.exists():continue
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=entry['source_archive_sha256']:raise ValueError('Legacy source archive mismatch.')
        with tarfile.open(archive) as tar:
            raw=tar.extractfile(entry['source_member']).read()
        if hashlib.sha256(raw).hexdigest()!=entry['source_member_sha256'] or json.loads(raw)['overall']!=entry['overall']:raise ValueError('Legacy reviewed summary mismatch.')
        legacy_checked+=1
    print(f'Cleanup provenance and {count} original import entries verified; {legacy_checked} legacy summaries checked against available archives. Only documented empty locks/cache files were removed.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--all-checkpoint-files',action='store_true',help='Also verify the exact post-cleanup code/documentation snapshot; later intentional edits may differ.')
    verify(all_checkpoint_files=parser.parse_args().all_checkpoint_files)
