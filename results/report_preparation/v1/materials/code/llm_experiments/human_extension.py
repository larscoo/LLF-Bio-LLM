"""Blinded append-only 10%-to-15% supplements; no existing workbook is rewritten.

Reuses the pinned layout-2 generator, validator/importer and opaque ID scheme.
The CLI retains the existing six-import gate. Only synthetic fixtures are used
by tests. Extension provenance is separate so existing pinned code stays intact.
"""
import argparse
from copy import deepcopy
from pathlib import Path
import secrets
import shutil
import sys
import tempfile

from dataset_pipeline import rubric_v20 as rubric
from . import human_review as human, human_workbook as workbook
from . import judge_review_runtime as rt


def _chain_record(root, child):
    _,cm,_,_=human._private(child)
    record=rt.read_json(Path(child)/'incremental_provenance.json')
    if record['extension_schema_version']!='1.0' or record['root_manifest_sha256']!=rt.digest(Path(root)/'human_review_manifest.json'):
        raise ValueError('Incremental package belongs to another initial population')
    if record['implementation_sha256']!=rt.digest(Path(__file__)):raise ValueError('Incremental implementation changed; explicit version handling required')
    receipt=Path(root)/'incremental_history'/(record['extension_snapshot_sha256'][:16]+'.done.json')
    if not receipt.is_file() or rt.read_json(receipt)['child_manifest_sha256']!=rt.digest(Path(child)/'human_review_manifest.json'):
        raise ValueError('Incomplete or unregistered extension')
    if cm['sample_percent']!=15:raise ValueError('Expected nested 15% extension')
    return record


def extend_context(context, root_private, previous, path, private, *, approved=False, extension_reason=None):
    """Synthetic-test seam; production CLI authenticates the full context first."""
    if not approved or not isinstance(extension_reason,str) or not extension_reason.strip():
        raise ValueError('Explicit conditional extension approval and rationale required')
    root,base,root_map,root_inputs=human._private(root_private)
    path,private=Path(path).resolve(),Path(private).resolve()
    if path.exists() or private.exists() or path.with_name(path.stem+'_References.html').exists():raise FileExistsError('Choose fresh supplemental destinations')
    if path.is_relative_to(private) or path.parent==private:raise ValueError('Keep shared/private outputs separate')
    if base['sample_percent']!=10:raise ValueError('Initial package must be the predefined 10% population')
    if context['manifest']['dataset']!=base['dataset'] or context['source_provenance']!=base['source_provenance'] or context['experiment_manifest_sha256']!=base['experiment_manifest_sha256']:
        raise ValueError('Frozen dataset or judge provenance changed')
    sample_hash=context['manifest'].get('sampling_manifest_sha256',rt.value_hash(context['sample']))
    if sample_hash!=base['sampling_manifest_sha256']:raise ValueError('Predefined sample changed; redraw forbidden')
    mappings=[root_map];snapshots=[root_inputs]
    parents=[root]
    for old in previous:
        child,cm,mp,sp=human._private(old);_chain_record(root,child)
        if cm['reviewer_assignments']!=base['reviewer_assignments'] or cm['disagreement_scope']!=base['disagreement_scope']:
            raise ValueError('Assignment/selection policy differs')
        mappings.append(mp);snapshots.append(sp);parents.append(child)
    seen=set();ids=set()
    for mp,sp in zip(mappings,snapshots):
        for rid,m in mp.items():
            if m['assignment']!='primary':continue  # Existing isolated overlap is preserved, never redistributed.
            if rid in ids or m['response_key'] in seen:raise ValueError('Duplicate prior primary response association')
            ids.add(rid);seen.add(m['response_key'])
            if m['response_key'] not in context['responses']:raise ValueError('Previous response missing from unchanged context')
            current=context['responses'][m['response_key']]
            if rt.value_hash(current['candidate'])!=m['candidate_input_sha256'] or workbook.reference_projection(current['reference'])!=sp[m['assignment']][rid]['reference']:
                raise ValueError('Previous scientific inputs changed')
            if any(current['identity'][k]!=m[k] for k in current['identity']):raise ValueError('Previous response identity reassigned')
    selected,reasons,report=human.select_responses(context['responses'],context['sample'],15,base['disagreement_scope'])
    if not seen.issubset(selected):raise ValueError('Incremental extension cannot remove prior assignments')
    delta=selected-seen
    if not delta:return {'new_responses':0,'previous_responses':len(seen),'existing_workbooks_changed':False}
    stamp={'root':rt.digest(root/'human_review_manifest.json'),'target_percent':15,'selected_response_keys':sorted(selected)}
    snapshot=rt.value_hash(stamp)
    ledger=root/'incremental_history';ledger.mkdir(exist_ok=True)
    receipt=ledger/(snapshot[:16]+'.json')
    if receipt.exists():raise ValueError('Duplicate extension issuance; preserve prior receipt and include its package')
    # Reserve without overwriting; interrupted issuance stays visible for investigation.
    with receipt.open('x',encoding='utf-8') as f:f.write(rt.canonical({'extension_snapshot_sha256':snapshot,'output_private':str(private),'state':'reserved'}))
    key=bytes.fromhex(base['randomization']['private_key_hex'])
    public,secondary,mapping=human.pseudonymize(context,delta,reasons,base['reviewer_assignments'],key)
    if secondary or ids.intersection(mapping):raise ValueError('Supplemental ID collision')
    catalog=rubric.load_catalog();prompt=(human.ROOT/'llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt').read_text()
    info=workbook.build_workbook(path,public,catalog,prompt)
    reference=workbook.build_references(path.with_name(path.stem+'_References.html'),public)
    private.mkdir(parents=True)
    shutil.copyfile(path,private/'primary.xlsm')
    shutil.copyfile(path.with_name(reference['file']),private/'primary_references.html')
    for rid,loc in info['locations'].items():mapping[rid]['assessment_location']={'sheet':'Kriterienbewertung A',**loc}
    rt.write_json(private/'human_review_mapping.json',{'schema_version':human.VERSION,'entries':mapping})
    rt.write_json(private/'scientific_inputs.json',{'primary':{p['review_id']:p for p in public}})
    rt.write_json(private/'judge_assessments.json',{k:{slot:{'review':r,**human._aggregate(r)} for slot,r in context['responses'][k]['judges'].items()} for k in sorted(delta)})
    provenance={'extension_schema_version':'1.0','root_manifest_sha256':rt.digest(root/'human_review_manifest.json'),
                'parent_manifest_sha256':[rt.digest(p/'human_review_manifest.json') for p in parents],
                'extension_snapshot_sha256':snapshot,'implementation_sha256':rt.digest(Path(__file__)),
                'approved':True,'conditional_extension_reason':extension_reason,'initial_validation_percent':10,'extended_validation_percent':15,
                'existing_responses_excluded_from_supplement':len(seen),'supplemental_responses':len(public),
                'initial_population_preserved':True,'targeted_selection_policy_changed':False,'new_overlap_activated':False}
    rt.write_json(private/'incremental_provenance.json',provenance)
    manifest=deepcopy(base)
    manifest.update(sample_percent=15,selection_summary={**report,'selected_responses':len(public),'incremental_supplement':True},
                    randomization={**base['randomization'],'python_version':sys.version},
                    files_sha256={name:rt.digest(private/name) for name in ('human_review_mapping.json','scientific_inputs.json','judge_assessments.json','primary.xlsm','primary_references.html','incremental_provenance.json')},
                    assignments={'primary':{'workbook_sha256':rt.digest(path),'issued_file':'primary.xlsm','locations':info['locations'],'criterion_rows':info['criterion_rows'],
                                            'scientific_reference':reference,'issued_reference_file':'primary_references.html'}})
    human.validate_private_schema('mapping',rt.read_json(private/'human_review_mapping.json'));human.validate_private_schema('manifest',manifest)
    rt.write_json(private/'human_review_manifest.json',manifest);human._private(private)
    rt.write_json(ledger/(snapshot[:16]+'.done.json'),{'extension_snapshot_sha256':snapshot,'child_manifest_sha256':rt.digest(private/'human_review_manifest.json')})
    return {'new_responses':len(public),'previous_responses':len(seen),'criterion_rows':info['criterion_rows'],'existing_workbooks_changed':False}


def extend(experiment, imported, root_private, previous, path, private, *, approved=False, extension_reason=None):
    if not approved:raise ValueError('Researcher approval required')
    return extend_context(human.load_main(experiment,imported),root_private,previous,path,private,approved=approved,extension_reason=extension_reason)


def unblind_chain(root_private, root_import, supplements, output, *, authorized=False):
    """Authenticate each unchanged import, then combine unique completed records.

    supplements is a list of (private_directory, trusted_import_directory).
    Writes separate 10%, 15% and targeted populations; calculates no metrics.
    """
    if not authorized:raise ValueError('Explicit researcher authorization required for unblinding')
    root,base,_,_=human._private(root_private)
    if base['sample_percent']!=10:raise ValueError('Initial 10% population required')
    output=Path(output)
    if output.exists():raise FileExistsError('Unblinding destination exists')
    for child,_ in supplements:_chain_record(root,child)
    if any(rt.read_json(Path(p)/'import_manifest.json')['assignment']!='primary' for p in [root_import,*[p for _,p in supplements]]):
        raise ValueError('Incremental primary population requires primary imports; isolated overlap stays separate')
    rows=[];seen=set()
    with tempfile.TemporaryDirectory(prefix='human_chain_') as tmp:
        for i,(private,imported) in enumerate([(root,root_import),*supplements]):
            target=Path(tmp)/str(i)
            human.unblind(private,imported,target,authorized=True)
            for row in rt.jsonl(target/'matched_assessments.jsonl'):
                key=(row['analysis_join_key'],row['human_role'],row['reviewer'])
                if key in seen:raise ValueError('Duplicate human assessment across extension packages')
                seen.add(key)
                membership=row['association']['sample_membership']
                row['initial_10_percent_member']=membership['10_percent']
                row['nested_15_percent_member']=membership['15_percent']
                rows.append(row)
    output.mkdir(parents=True)
    populations={'matched_assessments.jsonl':rows,
                 'validation_10_percent.jsonl':[r for r in rows if r['initial_10_percent_member']],
                 'validation_15_percent.jsonl':[r for r in rows if r['nested_15_percent_member']],
                 'targeted_population.jsonl':[r for r in rows if r['targeted_member']]}
    for name,data in populations.items():rt.write_jsonl(output/name,data)
    rt.write_json(output/'population_manifest.json',{'authorized':True,'initial_population_preserved':True,'scientific_metrics_calculated':False,
        'root_manifest_sha256':rt.digest(root/'human_review_manifest.json'),
        'input_import_manifest_sha256':[rt.digest(Path(p)/'import_manifest.json') for p in [root_import,*[p for _,p in supplements]]],
        'rows':{n:len(v) for n,v in populations.items()},'files_sha256':{n:rt.digest(output/n) for n in populations}})
    return {n:len(v) for n,v in populations.items()}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    e=sub.add_parser('extend');e.add_argument('--experiment',type=Path,required=True);e.add_argument('--imported',nargs='+',type=Path,required=True)
    e.add_argument('--root-private',type=Path,required=True);e.add_argument('--previous-private',nargs='*',type=Path,default=[])
    e.add_argument('--workbook',type=Path,required=True);e.add_argument('--private',type=Path,required=True)
    e.add_argument('--extension-approved',action='store_true');e.add_argument('--extension-reason',required=True)
    u=sub.add_parser('unblind-chain');u.add_argument('--root-private',type=Path,required=True);u.add_argument('--root-import',type=Path,required=True)
    u.add_argument('--supplement',nargs=2,action='append',type=Path,default=[]);u.add_argument('--output',type=Path,required=True);u.add_argument('--authorized',action='store_true')
    a=p.parse_args(argv)
    if a.command=='extend':r=extend(a.experiment,a.imported,a.root_private,a.previous_private,a.workbook,a.private,approved=a.extension_approved,extension_reason=a.extension_reason)
    else:r=unblind_chain(a.root_private,a.root_import,a.supplement,a.output,authorized=a.authorized)
    print(rt.canonical(r))


if __name__=='__main__':main()
