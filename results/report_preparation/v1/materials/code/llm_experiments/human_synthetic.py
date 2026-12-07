"""Small, synthetic-only native Excel acceptance package; no study inputs."""
import argparse
from copy import deepcopy
import hashlib
from pathlib import Path
import shutil
import tempfile
from zipfile import ZipFile,ZIP_DEFLATED
import xml.etree.ElementTree as ET

from dataset_pipeline import rubric_v20 as rubric
from . import human_review as human,human_workbook as workbook,human_native as native
from . import judge_review_runtime as rt
from tests.test_human_review import fixture
from .human_ooxml import edit_cells, validate_package_xml

CLAIM='Synthetic explicit claim'


def prepare(output):
    output=Path(output)
    if output.exists():raise FileExistsError('Choose a fresh synthetic test directory')
    context=fixture();context['responses']={k:v for k,v in context['responses'].items() if v['candidate']['input']['number']==0 and v['identity']['candidate_alias'] in ('candidate_01','candidate_02')}
    ids=[v['candidate']['task_id'] for v in context['responses'].values()]
    context['sample']={'subsets':{'10_percent':list(dict.fromkeys(ids)),'15_percent':list(dict.fromkeys(ids))}}
    catalog=rubric.load_catalog()
    for key,data in context['responses'].items():
        kind=data['candidate']['task_type']
        data['candidate']['question']='SYNTHETIC TECHNICAL ACCEPTANCE ONLY\nCategory: '+kind+'. Two fictional responses share this task. No biological or study result is represented.'
        data['candidate']['explanation']='Synthetic explicit claim. This fictional text is used only to exercise native review entry, validation and aggregation.'
        # Task applicability is identical for all responses to an original task.
        # Conditional false cases exercise both RE and VC Not applicable without
        # making reference evidence depend on the fictional candidate identity.
        conditions={'always':True,'stop_or_incomplete':False,'incomplete_codon_relevant':False,'template_strand':True,'overlap':False}
        app={c['id']:conditions[c['applicability']] for c in catalog['catalogs'][kind]['criteria']}
        data['reference']['task_applicability']=app
        data['reference']['reference_evidence']={'synthetic_only':True,'notice':'Artificial applicability fixture, no biological reference answer.'}
        data['identity']['candidate_model']='SYNTHETIC_IDENTITY_'+data['identity']['candidate_alias'][-2:]
        data['identity']['original_run']='SYNTHETIC_NATIVE_V3_ONLY'
        for review in data['judges'].values():
            for c in review['criterion_evaluations']:
                c.update(task_level_applicable=app[c['criterion_id']],status='Correct' if app[c['criterion_id']] else 'Not applicable',
                         vc_claim_applicability=None if c['dimension']=='RE' else 'present' if app[c['criterion_id']] else 'not_task_applicable')
            rt.validate_review(review,data['candidate'],data['reference'],catalog)
    output.mkdir(parents=True)
    private=output/'synthetic_private';blank=output/'base.xlsm'
    assignments={t:'Synthetic reviewer 1' if t in ('transkription','alignment') else 'Synthetic reviewer 2' for t in rubric.TASKS}
    human._generate(context,blank,private,10,['none'],assignments,key=hashlib.sha256(b'SYNTHETIC ONLY native v3').digest(),main=False)
    manifest=rt.read_json(private/'human_review_manifest.json');snapshots=rt.read_json(private/'scientific_inputs.json')['primary'];mapping=rt.read_json(private/'human_review_mapping.json')['entries']
    edits={};main={};manual=[]
    targets={'transkription':('RE','Correct'),'hamming':('RE','Mostly correct'),'translation':('RE','Mostly incorrect'),
             'motivsuche':('VC','Incorrect'),'alignment':('RE','Missing'),'phylo_distanz':('RE','Correct'),'phylo_verwandtschaft':('RE','Correct')}
    for rid,loc in manifest['assignments']['primary']['locations'].items():
        pub=snapshots[rid];kind=pub['candidate']['task_type'];criteria=catalog['catalogs'][kind]['criteria']
        for row,c in zip(range(loc['criterion_first'],loc['criterion_last']+1),criteria):
            applies=pub['reference']['task_applicability'][c['id']]
            for col,value in {'G':'Correct' if applies else 'Not applicable','H':'Programmatic synthetic control; applicability checked against the artificial fixture.','I':CLAIM,'J':'ja','K':''}.items():edits[col+str(row)]=value
        is_manual=mapping[rid]['candidate_alias']=='candidate_01'
        main['G'+str(loc['task_row'])]='open' if is_manual else 'reviewed'
        if is_manual:
            dimension,status=targets[kind];target=next(c for c in criteria if c['dimension']==dimension and pub['reference']['task_applicability'][c['id']])
            row=loc['criterion_first']+next(i for i,c in enumerate(criteria) if c['id']==target['id'])
            for col in 'GHIJ':edits[col+str(row)]=''
            justification='Synthetic acceptance rating '+status+'; this fictional case deliberately tests this rubric branch.'
            statuses={c['id']:'Correct' if pub['reference']['task_applicability'][c['id']] else 'Not applicable' for c in criteria};statuses[target['id']]=status
            manual.append({'task_type':kind,'review_id':rid,'task_row':loc['task_row'],'criterion_id':target['id'],'criterion_row':row,
                           'status':status,'justification':justification,'evidence_quote':CLAIM,'checked':'ja','task_workflow':'reviewed',
                           'expected_final_label':rubric.aggregate(statuses,kind)['label']})
    workbook_path=output/'Human_Review_Synthetic.xlsm'
    edit_cells(blank,workbook_path,{'xl/worksheets/sheet2.xml':edits,'xl/worksheets/sheet4.xml':main})
    # Issuance includes explicitly labelled programmatic synthetic baseline
    # ratings, with seven manual-entry criterion targets. No prior file changes.
    shutil.copyfile(workbook_path,private/'primary.xlsm')
    manifest['assignments']['primary']['workbook_sha256']=rt.digest(workbook_path)
    manifest['assignments']['primary']['scientific_reference']['file']='Human_Review_Synthetic_References.html'
    manifest['files_sha256']['primary.xlsm']=rt.digest(workbook_path)
    (private/'human_review_manifest.json').write_text(__import__('json').dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    shutil.copyfile(output/'base_References.html',output/'Human_Review_Synthetic_References.html')
    native.register(private)
    native.verify_submission(workbook_path,private/'primary.xlsm',manifest['assignments']['primary']['locations'])
    plan={'synthetic_only':True,'actual_candidate_or_judge_records_used':False,'responses':14,'original_tasks':7,'synthetic_identities':2,
          'criterion_rows':sum(len(catalog['catalogs'][p['candidate']['task_type']]['criteria']) for p in snapshots.values()),
          'manual_criterion_targets':sorted(manual,key=lambda p:rubric.TASKS.index(p['task_type'])),
          'programmatic_baseline_criterion_rows':sum(len(catalog['catalogs'][p['candidate']['task_type']]['criteria']) for p in snapshots.values())-7,
          'native_excel_acceptance_passed':False,'previous_issued_artifacts_modified':False}
    rt.write_json(output/'manual_plan.json',plan)
    write_checklist(output,plan)
    # Complete programmatic controls are separate and explicitly synthetic.
    complete(output,output/'programmatic_complete.xlsm')
    with tempfile.TemporaryDirectory(prefix='hn3_') as tmp:
        temp=Path(tmp);shutil.copytree(private,temp/'private')
        result=native.import_workbook(temp/'private',output/'programmatic_complete.xlsm',temp/'import',finalized=True)
        if result['complete_reviews']!=14 or result['invalid_reviews']:
            raise ValueError('Synthetic positive control failed')
    rt.write_json(output/'verification.json',{'synthetic_only':True,'programmatic_positive_control':result,
                  'native_excel_acceptance_passed':False,'issued_workbook_sha256':rt.digest(workbook_path),
                  'reference_sha256':rt.digest(output/'Human_Review_Synthetic_References.html'),
                  'dropdowns':native.validation_audit(workbook_path),'ooxml':validate_package_xml(workbook_path),
                  'manual_targets':7,'production_mapping_generated':False})
    return plan


def complete(package,destination,*,unresolved=False):
    package=Path(package);plan=rt.read_json(package/'manual_plan.json');criteria={};main={}
    for target in plan['manual_criterion_targets']:
        row=target['criterion_row']
        for col,key in [('G','status'),('H','justification'),('I','evidence_quote'),('J','checked')]:criteria[col+str(row)]=target[key]
        main['G'+str(target['task_row'])]='reviewed'
        if target['task_type']=='phylo_verwandtschaft':
            main['I'+str(target['task_row'])]='Additional error: Synthetic additional-error control only\nEvidence: '+CLAIM+'\nIndependent verification: This is a deliberately declared fictional test error, not a study finding.\n\nCalculation: Synthetic verification control\nTool: manual synthetic fixture\nInput: 1 + 1\nResult: 2'
            criteria['K'+str(row)]='Optional synthetic reviewer note.'
        if unresolved and target['task_type']=='phylo_distanz':
            criteria['G'+str(row)]='';criteria['J'+str(row)]='in progress';criteria['K'+str(row)]='Manual review: unresolved assessment'
            main['G'+str(target['task_row'])]='in progress'
    edit_cells(package/'Human_Review_Synthetic.xlsm',Path(destination),{'xl/worksheets/sheet2.xml':criteria,'xl/worksheets/sheet4.xml':main})


def write_checklist(output,plan):
    rows=['# Native Excel acceptance — synthetic only','',
          'Use `Human_Review_Synthetic.xlsm`; save copies, preserve issuance. It has 14 fictional responses, two per original task, all seven categories and 92 criterion rows. Seven companion responses and 85 criterion rows have **programmatic synthetic** baseline ratings. Seven target criteria are deliberately blank for manual entry. `programmatic_complete.xlsm` is a separate automated control, never evidence of manual native acceptance.',
          '', '## Open and inspect','',
          '1. Open in native Microsoft Excel. Confirm no repair/recovery warning. Do not invoke KriterienAktualisieren; the button is disabled. Use filters and Review-ID links, not sorting or row regeneration.',
          '2. Confirm all six original sheet names, A:K criterion columns, fixed synthetic reviewer fields, notes, overview/progress and matching HTML reference resource. Filter each of the seven categories. Select both an RE and VC status cell: RE offers six statuses; VC offers only Correct, Incorrect, Not applicable. In particular check the first transcription VC rows.',
          '3. Do not paste whole rows or formats. Enter dropdown values or Paste Special → Values into the specified editable fields only. The importer independently checks every populated dropdown and all criterion statuses.',
          '', '## Seven manual entries for the successful finalization control','',
          'Locate each complete Review-ID below. In Kriterienbewertung A set G=Status, H=justification, I=literal quotation, J=Geprüft?. Use the exact text in the table and `ja`. In Aufgaben & Antworten set the indicated row’s G to `reviewed`. Supporting fields are required even for Correct and Not applicable. Existing programmatic Not applicable rows remain unchanged. They exercise artificial task applicability, not a biological judgment.',
          '', '| Category | Review-ID | Main row | Criterion / row | G status | H justification | I quotation | J | Expected F label |',
          '|---|---|---:|---|---|---|---|---|---|']
    for t in plan['manual_criterion_targets']:
        rows.append('| '+' | '.join(map(str,[t['task_type'],t['review_id'],t['task_row'],t['criterion_id']+' / '+str(t['criterion_row']),t['status'],t['justification'],t['evidence_quote'],'ja',t['expected_final_label']]))+' |')
    rows += ['', '## Notes and additional-error control','',
             'For the phylo_verwandtschaft target, optionally enter `Optional synthetic reviewer note.` in criterion K. In that response’s task-level Reviewer-Notiz (main I), paste the following plain text. It is an expressly artificial test error. It stays separate from the unchanged criterion-only aggregate, which remains correct:', '',
             '```text','Additional error: Synthetic additional-error control only','Evidence: Synthetic explicit claim','Independent verification: This is a deliberately declared fictional test error, not a study finding.','','Calculation: Synthetic verification control','Tool: manual synthetic fixture','Input: 1 + 1','Result: 2','```','',
             '## Optional partial/unresolved test — use a separate copy','',
             'Before completing everything, save a separate Partial.xlsm. Leaving an untouched target blank is unassessed/invalid because its required supporting fields are missing. To test a **valid unresolved** phylo_distanz assessment, fill H and I from the table, leave G blank, select J=`in progress`, enter K=`Manual review: unresolved assessment`, and set that task’s workflow G=`in progress`. Its aggregate is no status. Other completed responses retain their labels. Stage this copy without finalization. Do not call it the complete positive control.', '',
             '```sh','python3 -B -m llm_experiments.human_native stage \\',f'  --private {output}/synthetic_private \\',f'  --workbook {output}/Partial.xlsm \\',f'  --output {output}/native_partial_stage','```','',
             'For successful finalization, return to a separate completed copy, fill all seven targets exactly as above, set all workflows to reviewed, and remove the unresolved K marker if used. Check all four ordinal classifications and the existing Not applicable cells and colors. Blank or unresolved ratings must not silently become Correct.', '',
             '## Native save/reopen and trusted import','',
             'Save As `Human_Review_Synthetic_Completed.xlsm` in this test directory, retaining macros. Close Excel, reopen that saved file, confirm no warning and unchanged dropdowns, links, notes, colors, statuses, formulas and progress. All 14 responses must then be structurally complete; the seven fully programmatic companions remain clearly programmatic. Native save/reopen and VBA validation must pass before claiming native acceptance. Shared editing is a separate test: use a disposable shared copy, have two synthetic reviewers enter distinct editable cells, synchronize, reopen and verify neither entry was lost. Do not claim coauthoring compatibility without performing it.', '',
             '```sh','python3 -B -m llm_experiments.human_native import \\',f'  --private {output}/synthetic_private \\',f'  --workbook {output}/Human_Review_Synthetic_Completed.xlsm \\',f'  --output {output}/native_complete_import --finalized','```','',
             'Use fresh output destinations. Expected complete-control import: 14 valid/complete, 92 criteria, zero invalid/missing/duplicate. Native VBA differences are accepted only under the pinned narrow stream/security equivalence policy; a source or compiled-cache change fails. This command preserves the exact submitted bytes. Do not bypass a failure.', '',
             'A repeated semantic snapshot must be rejected even after saving under another filename; do not remove ledger receipts. Unblinding is a distinct explicit authorization. Do not unblind actual study records. For this synthetic package only, after reviewing a clean import and explicitly authorizing the test:', '',
             '```sh','python3 -B -m llm_experiments.human_review unblind \\',f'  --private {output}/synthetic_private \\',f'  --imported {output}/native_complete_import \\',f'  --output {output}/native_synthetic_unblinded --authorized','```','',
             'The initial package’s private ledger is empty. Automated control imports used temporary synthetic private copies. No manually entered values were fabricated or copied from prior workbooks. No native Excel acceptance, final production generation or real reviewer assignment is declared by generating this package.']
    (output/'MANUAL_ACCEPTANCE.md').write_text('\n'.join(rows)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=prepare(args.output)
    print(rt.canonical({k:v for k,v in result.items() if k!='manual_criterion_targets'}))
