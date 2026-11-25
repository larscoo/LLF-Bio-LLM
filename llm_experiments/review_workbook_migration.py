"""Explicit, hash-approved migration of unreviewed template-based workbooks.

The ordinary generator still refuses changed template hashes. This separate
operation preserves a checksummed previous workbook/manifest, never migrates
reviewer decisions and never changes source runs or candidate-answer sidecars.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

from dataset_pipeline import rubric_v20
from . import review_workbooks as workbooks
from .run import write_json

ROOT=workbooks.ROOT


def workbook_paths(experiment,root):
    rid=re.sub(r'[^A-Za-z0-9_.-]+','_',experiment['experiment_id'])
    output=Path(root)/experiment['directory']/f'Review_{rid}_Rubric_v{rubric_v20.VERSION}.xlsm'
    return output,output.with_suffix('.manifest.json'),output.with_suffix('.candidates.jsonl')


def semantic_changes(previous_workbook,template):
    before=rubric_v20.workbook_source(previous_workbook)
    after=rubric_v20.workbook_source(template)
    def criteria(sheets):
        cells=sheets['_Kriterien_Vorlage']['cells']
        return {v:{column:cells.get(column+address[1:],'') for column in ('A','D','E','F')}
                for address,v in cells.items() if re.fullmatch(r'C[0-9]+',address) and address!='C1' and v}
    old,new=criteria(before),criteria(after)
    changes=[{'criterion_id':ident,'before':old.get(ident),'after':new.get(ident)}
             for ident in sorted(old.keys()|new.keys()) if old.get(ident)!=new.get(ident)]
    methods_before=before['Methodik']['cells'];methods_after=after['Methodik']['cells']
    methodology=[{'cell':'Methodik!'+cell,'before':methods_before.get(cell),'after':methods_after.get(cell)}
        for cell in sorted(methods_before.keys()|methods_after.keys()) if methods_before.get(cell)!=methods_after.get(cell)]
    return {'criteria':changes,'methodology':methodology,
        'changed_criterion_ids':[c['criterion_id'] for c in changes],
        'reassessment_policy':'Matching IDs alone do not validate old reviews. Changed definitions/conditions require new review; methodology changes require independent applicability/aggregation review. No ratings are transferred.'}


def verify_candidate_sidecar(path,pairs):
    saved=workbooks.records(path)
    if len(saved)!=len(pairs) or len({r['task_id'] for r in saved})!=len(saved):raise ValueError('Candidate sidecar incomplete/duplicated.')
    byid={r['task_id']:r for r in saved}
    for task,response in pairs:
        expected={'task_id':task['id'],'task_type':task['task_type'],'answer':response.get('answer'),
            'explanation':response.get('explanation'),'raw_response':response.get('raw_response'),
            'generation_status':response.get('status')}
        if byid.get(task['id'])!=expected:raise ValueError('Candidate sidecar differs from original run.')


def migrate(experiment, *, approved_template_sha256, backup_directory, root=ROOT, template=rubric_v20.TEMPLATE):
    root=Path(root);template=Path(template);catalog=rubric_v20.load_catalog()
    current_hash=workbooks.sha(template)
    if current_hash!=approved_template_sha256:raise ValueError('Approved template SHA does not match; no replacement authorized.')
    pairs,inputs=workbooks.source_pairs(experiment,root)
    output,metadata,companion=workbook_paths(experiment,root)
    if not all(p.is_file() for p in (output,metadata,companion)):raise ValueError('Migration requires an existing managed workbook, manifest and sidecar.')
    previous=workbooks.read(metadata);manifest_hash=workbooks.sha(metadata);workbook_hash=workbooks.sha(output)
    if previous['experiment_id']!=experiment['experiment_id'] or previous['path']!=str(output.relative_to(root)):
        raise ValueError('Workbook/run identity mismatch.')
    if previous['input_sha256']!=inputs:raise ValueError('Original source run metadata changed; no migration.')
    if previous['candidate_sidecar']!=str(companion.relative_to(root)) or workbooks.sha(companion)!=previous['candidate_sidecar_sha256']:
        raise ValueError('Candidate sidecar changed/mismatched; no migration.')
    verify_candidate_sidecar(companion,pairs)
    inspection=workbooks.inspect_existing(output,pairs)
    base={'experiment_id':experiment['experiment_id'],'path':str(output.relative_to(root)),
        'previous_template_sha256':previous['template_sha256'],'template_sha256':current_hash,
        'rubric_version':catalog['version'],'responses':len(pairs),
        'criteria_per_reviewer':sum(len(catalog['catalogs'][t['task_type']]['criteria']) for t,r in pairs),
        'inspection':inspection,'candidate_sidecar_sha256':workbooks.sha(companion),
        'semantic_changes':semantic_changes(output,template)}
    if previous['template_sha256']==current_hash:
        # Re-running the approval never replaces an already synchronized file.
        if workbook_hash!=previous['workbook_sha256'] or inspection['has_reviewer_work']:
            return {**base,'status':'existing_reviewer_work_preserved','existing_evaluations_preserved':True}
        checks=workbooks.validate_workbook(output,template,pairs)
        return {**base,'status':'verified_existing','workbook_sha256':workbook_hash,
                'validation':checks,'existing_evaluations_preserved':True}
    if inspection['has_reviewer_work']:
        return {**base,'status':'blocked_existing_evaluations','existing_evaluations_preserved':True,
            'approval_required':'Original workbook preserved. Changed criteria and methodology need independent reassessment; no automatic rating transfer.'}
    if workbook_hash!=previous['workbook_sha256']:
        return {**base,'status':'blocked_modified_workbook','existing_evaluations_preserved':True,
            'approval_required':'Workbook changed outside its generation manifest; preserve and inspect before migration.'}
    if inspection['missing_task_ids'] or inspection['unexpected_task_ids'] or inspection['duplicate_task_ids']:
        raise ValueError('Workbook task coverage mismatch.')
    actual=rubric_v20.workbook_source(output)['Aufgaben & Antworten']['cells']
    old_headers={k[:-1]:v for k,v in actual.items() if k.endswith('1') and k[:-1].isalpha()}
    for n,(task,response) in enumerate(pairs,2):
        expected=workbooks.task_inputs(task,response,defer=False)
        for col in ('F','O'):
            if 'erst nach Bewertung' in old_headers.get(col,''):expected[col]=''
        if any(actual.get(col+str(n),'')!=v for col,v in expected.items()):
            raise ValueError('Original workbook input content differs from source run.')
    parts,count=workbooks.prepare_parts(template,pairs)
    with tempfile.NamedTemporaryFile(dir=output.parent,suffix='.xlsm',delete=False) as f:stage=Path(f.name)
    try:
        with zipfile.ZipFile(template) as source,zipfile.ZipFile(stage,'w') as target:
            for info in source.infolist():target.writestr(info,parts[info.filename])
        validation=workbooks.validate_workbook(stage,template,pairs)
        # Explicit per-workbook backup; never reuse a backup directory for a
        # different original. Backups contain no newly inferred assessments.
        backup=Path(backup_directory)/output.stem
        backup.mkdir(parents=True,exist_ok=False)
        shutil.copyfile(output,backup/output.name);shutil.copyfile(metadata,backup/metadata.name)
        backup_hashes={output.name:workbooks.sha(backup/output.name),metadata.name:workbooks.sha(backup/metadata.name)}
        if backup_hashes[output.name]!=workbook_hash or backup_hashes[metadata.name]!=manifest_hash:raise ValueError('Backup did not preserve exact original bytes.')
        record={**base,'status':'migrated','migration_timestamp':datetime.now(timezone.utc).isoformat(),
            'workbook_sha256':workbooks.sha(stage),'previous_workbook_sha256':workbook_hash,
            'previous_manifest_sha256':manifest_hash,'backup_directory':str(backup.resolve()),
            'backup_sha256':backup_hashes,'validation':validation,'existing_evaluations_preserved':True,
            'input_sha256':inputs,'candidate_sidecar':str(companion.relative_to(root)),
            'deferred_review_metadata':[{'task_id':task['id'],'answer_correct':response.get('answer_correct'),
                'model':response.get('model')} for task,response in pairs],
            'remaining_steps':['Open the migrated copy in desktop Excel; use automatic calculation and Calculate Now.',
                'Optionally run KriterienAktualisieren and confirm task/criterion counts. No VBA execution or native Excel recalculation was performed here.']}
        new_manifest={**previous,**record,
            'template_migrations':[*previous.get('template_migrations',[]),{k:record[k] for k in (
                'migration_timestamp','previous_template_sha256','template_sha256','previous_workbook_sha256',
                'previous_manifest_sha256','backup_directory','backup_sha256','semantic_changes')} ]}
        # Guard against Excel or another process changing any approved input
        # while staging. Ordinary generation protections remain unchanged.
        if workbooks.sha(output)!=workbook_hash or workbooks.sha(metadata)!=manifest_hash or workbooks.sha(template)!=current_hash or workbooks.sha(companion)!=record['candidate_sidecar_sha256']:
            raise ValueError('Workbook/manifest/template/sidecar changed during migration; original preserved.')
        if any(workbooks.sha(root/p)!=h for p,h in inputs.items()):raise ValueError('Source run changed during migration.')
        try:
            os.replace(stage,output);write_json(metadata,new_manifest)
        except BaseException:
            shutil.copyfile(backup/output.name,output);shutil.copyfile(backup/metadata.name,metadata)
            raise
        return record
    finally:stage.unlink(missing_ok=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--approved-template-sha256',required=True)
    parser.add_argument('--backup-directory',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--experiment-id',action='append',help='Optional explicit subset; defaults to every complete full experiment.')
    args=parser.parse_args()
    if args.report.exists():raise ValueError('Report exists; choose a fresh path.')
    included,excluded=workbooks.discover()
    if args.experiment_id:
        unknown=set(args.experiment_id)-{e['experiment_id'] for e in included}
        if unknown:raise ValueError('Unknown full experiment subset: '+repr(unknown))
        included=[e for e in included if e['experiment_id'] in args.experiment_id]
    results=[migrate(e,approved_template_sha256=args.approved_template_sha256,
        backup_directory=args.backup_directory) for e in included]
    args.report.parent.mkdir(parents=True,exist_ok=True)
    write_json(args.report,{'template_sha256':args.approved_template_sha256,'rubric_version':rubric_v20.VERSION,
        'workbooks':results,'excluded':excluded,'inference_calls':0,'judge_calls':0})
    print(json.dumps({'workbooks':len(results),'statuses':{s:sum(r['status']==s for r in results) for s in {r['status'] for r in results}}}))


if __name__=='__main__':main()
