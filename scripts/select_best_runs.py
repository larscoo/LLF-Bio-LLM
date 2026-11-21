"""Select one best complete benchmark per model and question count; archive other raw runs without deletion."""
import argparse,hashlib,json,re,shutil
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.build_results import catalogue


def model_key(model):
    if model.lower()=='qwen3.5:9b-q4_k_m':model='qwen3.5:9b'
    return re.sub('[^a-z0-9._-]+','-',model.split('/')[-1].lower().replace(':','-'))

def winners(index):
    chosen={}
    for x in index['experiments']:
        if not x['complete'] or x['scope'] not in ('full','smoke') or not x['runs']:continue
        key=model_key(x['parameters']['model'])+'/'+x['scope'];s=x['stats']
        rank=(s['success_rate'],-sum(s[k] for k in ('truncated','format_errors','failed_requests')),-x['parameters']['max_tokens'],x['id'])
        if key not in chosen or rank>chosen[key][0]:chosen[key]=(rank,x)
    return {k:x for k,(_,x) in chosen.items()}


def select(root=ROOT,apply=False):
    root=Path(root);index=catalogue(root);chosen=winners(index);file=root/'results/provenance/selections/best-runs.json'
    expected={k:x['id'] for k,x in chosen.items()}
    if file.exists():
        old=json.loads(file.read_text());stored={x['model_key']+'/'+x['scope']:x['experiment_id'] for x in old['models']}
        if stored==expected:
            print('Best-run selection is current.');return old
    if not apply:
        for k,x in sorted(chosen.items()):print(k,f"{x['stats']['correct']}/{x['stats']['selected']}")
        return None
    manifest_path=root/'results/provenance/layout/repository-cleanup-manifest.json';manifest=json.loads(manifest_path.read_text());moves=[]
    active=root/'results/runs';archive=root/'results/archives/runs';archive.mkdir(parents=True,exist_ok=True)
    raw_before={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for parent in (active,archive) for p in parent.rglob('*') if p.is_file() and p.suffix!='.md'}
    # Preserve original IDs when moving the previously curated selection back.
    previous=json.loads(file.read_text()) if file.exists() else {'models':[]}
    archived={}
    for entry in previous['models']:
        for old,rid in zip(entry['run_paths'],entry['source_run_ids']):
            src=root/old;dest=archive/rid
            if dest.exists():raise ValueError('Archive collision: '+str(dest))
            dest.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(src),str(dest));moves.append([old,str(dest.relative_to(root))]);archived[old]=str(dest.relative_to(root))
    for folder in sorted(active.iterdir()):
        if not folder.is_dir():continue
        # Empty generated model containers only; never discard original data.
        if previous['models']:
            if any(p.is_file() and p.name!='README.md' for p in folder.rglob('*')):raise ValueError('Unexpected active files: '+str(folder))
            shutil.rmtree(folder);continue
        dest=archive/folder.name
        if dest.exists():raise ValueError('Archive target already exists: '+str(dest))
        old=str(folder.relative_to(root));new=str(dest.relative_to(root));shutil.move(str(folder),str(dest));moves.append([old,new]);archived[old]=new
    def once(path,mapping):
        for old,new in sorted(mapping,key=lambda x:len(x[0]),reverse=True):
            if path==old or path.startswith(old+'/'):return new+path[len(old):]
        return path
    selection={'policy':'one_per_model_and_question_count_highest_overall_success','tie_break':'Fewer non-evaluable outcomes, then smaller output budget, then stable experiment ID.','models':[]}
    for key,x in sorted(chosen.items()):
        model,scope=key.rsplit('/',1);target=active/model/scope;paths=[]
        if target.exists():raise ValueError('Active model folder already exists: '+key)
        sources=sorted(x['runs'])
        for i,old in enumerate(sources):
            src=root/once(old,list(archived.items()))
            if len(sources)==1:dest=target
            else:dest=target/'blocks'/f'{i:02}'
            dest.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(src),str(dest));moves.append([str(src.relative_to(root)),str(dest.relative_to(root))]);paths.append(str(dest.relative_to(root)))
        entry={'model_key':model,'model':x['parameters']['model'],'experiment_id':x['id'],'scope':x['scope'],'parameters':x['parameters'],'stats':x['stats'],'run_paths':paths,'source_run_ids':[r['id'] for r in index['runs'] if r['path'] in sources]};selection['models'].append(entry)
        text=f"# {model} — best {scope} run\n\n{x['stats']['correct']}/{x['stats']['selected']} correct; {x['scope']}; requested Thinking `{x['parameters']['thinking']}`; output limit {x['parameters']['max_tokens']:,}.\n\nSelection chooses the highest overall success separately for seven and 140 questions. Targeted retries and repaired views are excluded. This is an observed experiment result, not a normalized cross-setting ranking.\n\n"
        text+='This one experiment consists of fourteen original ten-question blocks under `blocks/`. All original block configurations, responses and summaries remain unchanged.\n\n' if len(sources)>1 else 'The original configuration, model answers and summary in this folder remain unchanged.\n\n'
        text+='Other runs remain in [the versioned archive](../../../archives/runs/). See [all comparisons](../../../comparisons.md) and [all original-answer links](../../../runs.md).\n'
        (target/'README.md').write_text(text)
    from scripts.verify_artifacts import resolve as old_resolve
    original_moves=manifest['moves']
    archive_moves=list(archived.items())
    promotions=moves[len(archive_moves):]
    def final(path):return once(once(old_resolve(path,original_moves),archive_moves),promotions)
    # Flatten historical aliases; avoid self-descending directory aliases.
    keys={old for old,new in original_moves}|{old for old,new in moves}
    flattened=[]
    for old in sorted(keys):
        new=final(old)
        if new!=old and not new.startswith(old+'/'):flattened.append([old,new])
    manifest['moves']=flattened
    def resolve(path):return final(path)
    for path,h in raw_before.items():assert hashlib.sha256((root/resolve(path)).read_bytes()).hexdigest()==h,path
    for group in ('files','phase2_files'):
        for item in manifest.get(group,[]):item['new_path']=resolve(item['new_path'])
    manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
    file.parent.mkdir(parents=True,exist_ok=True);file.write_text(json.dumps(selection,indent=2)+'\n')
    print('Selected',len(chosen),'model experiments. All other runs were archived; no scientific files were deleted.')
    return selection

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');a=p.parse_args();select(apply=a.apply)
