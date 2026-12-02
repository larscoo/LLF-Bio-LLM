"""Disposable three-reviewer collaboration fixtures; never a study import tool."""
import argparse
import json
from copy import deepcopy
from pathlib import Path
import shutil
import tempfile

from . import human_synthetic as synthetic, human_issue as issue
from . import human_review as human, human_native as native, human_ooxml as xml
from . import human_workbook as workbook, judge_review_runtime as rt


def prepare(output, assignments):
    output=Path(output)
    if output.exists():raise FileExistsError('Choose a fresh collaboration test directory')
    if set(assignments)!=set(workbook.rubric.TASKS) or set(assignments.values())!={'Luisa','Fabian','Lars'}:
        raise ValueError('Exactly seven categories and the three named reviewers required')
    with tempfile.TemporaryDirectory(prefix='collab_draft_') as tmp:
        root=Path(tmp);draft=root/'v6';synthetic.prepare(draft)
        dp=draft/'synthetic_private'
        # Work only on a new unpublished synthetic draft, before its final pin.
        (dp/'native_contract.v1.json').unlink()
        manifest=rt.read_json(dp/'human_review_manifest.json')
        mapping=rt.read_json(dp/'human_review_mapping.json')
        snapshots=rt.read_json(dp/'scientific_inputs.json')
        edits={};main={};targets=[]
        chosen={'Luisa':'transkription','Fabian':'hamming','Lars':'alignment'}
        original_plan=rt.read_json(draft/'manual_plan.json')
        for rid,pub in snapshots['primary'].items():
            name=assignments[pub['candidate']['task_type']]
            pub['reviewer']=name;mapping['entries'][rid]['reviewer']=name
            loc=manifest['assignments']['primary']['locations'][rid]
            main['H'+str(loc['task_row'])]=name
        for name,kind in chosen.items():
            target=deepcopy(next(t for t in original_plan['manual_criterion_targets'] if t['task_type']==kind))
            if assignments[kind]!=name:raise ValueError('Collaboration target differs from category allocation')
            target['reviewer']=name
            target['criterion_note']='Synthetic collaboration check: '+name
            target['task_note']='Synthetic shared editing note: '+name
            targets.append(target)
            for col in 'GHIJK':edits[col+str(target['criterion_row'])]=''
            main['G'+str(target['task_row'])]='open'
            main['I'+str(target['task_row'])]=''
        intermediate=root/'named.xlsm'
        xml.edit_cells(draft/'programmatic_complete.xlsm',intermediate,
                       {'xl/worksheets/sheet2.xml':edits,'xl/worksheets/sheet4.xml':main})
        clean=root/'Human_Collaboration.xlsm';issue.finalize_draft(intermediate,clean)
        manifest['reviewer_assignments']=assignments
        reference=draft/'Human_Review_Synthetic_References.html'
        meta=manifest['assignments']['primary']
        meta['scientific_reference']['file']='Human_Collaboration_References.html'
        for name,value in [('human_review_mapping.json',mapping),('scientific_inputs.json',snapshots)]:
            (dp/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
            manifest['files_sha256'][name]=rt.digest(dp/name)
        # Retain original per-response reference ordering for an exact companion.
        reference=root/'Human_Collaboration_References.html'
        workbook.build_references(reference,list(snapshots['primary'].values()))
        shutil.copyfile(reference,dp/meta['issued_reference_file'])
        meta['scientific_reference'].update(sha256=rt.digest(reference),review_ids=list(snapshots['primary']))
        manifest['files_sha256'][meta['issued_reference_file']]=rt.digest(reference)
        (dp/'human_review_manifest.json').write_text(rt.canonical(manifest)+'\n')
        issue.rebind_fresh_draft(dp,clean)
        native.register(dp)
        audit=issue.audit_public(clean,reference,dp,expected_responses=14,expected_criteria=92,blank=False)
        plan={'synthetic_only':True,'actual_scientific_inputs_used':False,'responses':14,
              'criterion_rows':92,'programmatic_criteria':89,'manual_targets':targets,
              'simultaneous_editing_verified':False,'native_coauthoring_verified':False,
              'reviewer_assignments':assignments}
        rt.write_json(dp/'collaboration_plan.v1.json',plan)
        rt.write_json(dp/'collaboration_contract.v1.json',{
            'private_manifest_sha256':rt.digest(dp/'human_review_manifest.json'),
            'plan_sha256':rt.digest(dp/'collaboration_plan.v1.json'),
            'implementation_sha256':rt.digest(Path(__file__))})
        output.mkdir(parents=True)
        shutil.copytree(dp,output/'synthetic_private')
        shutil.copyfile(clean,output/'Human_Collaboration.xlsm')
        shutil.copyfile(reference,output/'Human_Collaboration_References.html')
        rt.write_json(output/'manual_plan.json',plan)
        # Synthetic positive-control verification only; never native/cloud proof.
        complete_control(output,root/'complete_control.xlsm')
        verified=verify_download(output,root/'complete_control.xlsm')
        with tempfile.TemporaryDirectory(prefix='collab_import_') as test:
            private=Path(test)/'private';shutil.copytree(output/'synthetic_private',private)
            result=native.import_workbook(private,root/'complete_control.xlsm',Path(test)/'import',finalized=True)
            if result['complete_reviews']!=14 or result['invalid_reviews']:
                raise ValueError('Synthetic collaboration positive control failed')
        rt.write_json(output/'programmatic_verification.json',{'public_audit':audit,'download_control':verified,
            'temporary_programmatic_import':result,'actual_native_or_cloud_test_performed':False,
            'production_release_authorized':False})
    return plan


def complete_control(package, output):
    package=Path(package);plan=rt.read_json(package/'manual_plan.json');cells={};main={}
    for t in plan['manual_targets']:
        for col,key in [('G','status'),('H','justification'),('I','evidence_quote'),('J','checked'),('K','criterion_note')]:
            cells[col+str(t['criterion_row'])]=t[key]
        main['G'+str(t['task_row'])]='reviewed';main['I'+str(t['task_row'])]=t['task_note']
    xml.edit_cells(package/'Human_Collaboration.xlsm',output,
                   {'xl/worksheets/sheet2.xml':cells,'xl/worksheets/sheet4.xml':main})


def verify_download(package, submitted):
    package=Path(package);private=package/'synthetic_private'
    contract=rt.read_json(private/'collaboration_contract.v1.json')
    if (rt.digest(private/'collaboration_plan.v1.json')!=contract['plan_sha256'] or
        rt.digest(private/'human_review_manifest.json')!=contract['private_manifest_sha256'] or
        rt.digest(Path(__file__))!=contract['implementation_sha256']):
        raise ValueError('Collaboration fixture contract changed')
    _,_,_,snapshots=human._private(private)
    if len(snapshots['primary'])!=14 or any(not p['candidate']['question'].startswith('SYNTHETIC TECHNICAL ACCEPTANCE ONLY') for p in snapshots['primary'].values()):
        raise ValueError('This verifier accepts the disposable synthetic fixture only')
    plan=rt.read_json(private/'collaboration_plan.v1.json')
    _,manifest,records,errors,report,proof=native.assess(private,submitted)
    if report['complete_reviews']!=14 or errors:raise ValueError('All three collaboration edits must yield 14 complete synthetic reviews')
    old=workbook.worksheet_cells(package/'Human_Collaboration.xlsm')
    new=workbook.worksheet_cells(submitted)
    targets={t['criterion_row']:t for t in plan['manual_targets']}
    programmatic=0
    for loc in manifest['assignments']['primary']['locations'].values():
        for n in range(loc['criterion_first'],loc['criterion_last']+1):
            if n in targets:
                t=targets[n]
                for col,key in [('G','status'),('H','justification'),('I','evidence_quote'),('J','checked'),('K','criterion_note')]:
                    if new['Kriterienbewertung A']['cells'].get(col+str(n),'')!=t[key]:
                        raise ValueError('Named collaboration criterion entry or note missing')
                if new['Aufgaben & Antworten']['cells'].get('I'+str(t['task_row']))!=t['task_note']:
                    raise ValueError('Named collaboration task note missing')
                if new['Aufgaben & Antworten']['cells'].get('G'+str(t['task_row']))!='reviewed':
                    raise ValueError('Named collaboration workflow incomplete')
            else:
                for col in 'GHIJK':
                    if old['Kriterienbewertung A']['cells'].get(col+str(n),'')!=new['Kriterienbewertung A']['cells'].get(col+str(n),''):
                        raise ValueError('Programmatic collaboration baseline changed')
                programmatic+=1
    return {'synthetic_only':True,'complete_reviews':14,'criterion_assessments':92,
            'distinct_named_manual_entries':3,'unchanged_programmatic_criteria':programmatic,
            'all_three_notes_preserved':True,'native_integrity':proof,
            'artifact_checks_passed':True,'simultaneous_editing_independently_verified':False,
            'production_release_authorized':False,
            'researcher_collaboration_attestation_and_finalized_synthetic_import_still_required':True}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package',type=Path,required=True);p.add_argument('--workbook',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();result=verify_download(a.package,a.workbook);rt.write_json(a.output,result)
    print(rt.canonical({k:v for k,v in result.items() if k!='native_integrity'}))
