from copy import deepcopy
from pathlib import Path
from llm_experiments import judge_review_runtime as rt,human_review_v3 as loader,human_review as human
from llm_experiments import review_consolidation as c
from dataset_pipeline import rubric_v20 as rubric
root=Path.cwd();out=root/'results/reports/review_consolidation_v1/layout_v1'
previous=root/'results/reports/review_consolidation_v1/native_recovery_v1'
pilot=out/'Pilot_Qwen35_122B_AU.xlsm';source=previous/'evidence/orig_02.xlsm'
if pilot.exists():raise FileExistsError('Preserve previous pilot; use a new recovery revision')
closure=rt.read_json(root/'results/reviews/consolidated/v1/dataset.v1.json');verification=[]
for ref in closure['bindings']:
    path=root/ref['path'];actual=rt.digest(path)
    if actual==ref['sha256']:verification.append({'path':ref['path'],'status':'unchanged','sha256':actual});continue
    if ref['path']=='llm_experiments/review_consolidation.py' and rt.digest(previous/'evidence/consolidation_before.py')==ref['sha256']:
        verification.append({'path':ref['path'],'status':'authorized numeric-order serialization and A:U presentation corrections; exact historical code archived',
            'old_sha256':ref['sha256'],'archived_previous':str((previous/'evidence/consolidation_before.py').relative_to(root)),'current_sha256':actual})
    else:raise ValueError('Authoritative consolidated data/provenance changed: '+ref['path'])
context=loader.load_main(root/'results/reviews/rubric_v2_standalone_v1_1',
    [root/('results/reviews/imports/'+key) for key in ('ja_01','ja_02','ja_03','jb_01','jb_02','jb_03')],execution_index=root/'results/reports/main_exec_v2/execution.v2.json')
alias='candidate_02';meta=context['manifest']['candidates'][alias]
if rt.digest(source)!=meta['master_workbook_sha256']:raise ValueError('Pilot original differs from frozen master')
analysis=root/'results/reviews/consolidated/v1/analysis'
for filename,sha in rt.read_json(analysis/'manifest.json')['files_sha256'].items():
    if rt.digest(analysis/filename)!=sha:raise ValueError('Authoritative analysis export changed')
responses={r['response_key']:r for r in rt.jsonl(analysis/'responses.jsonl') if r['candidate_alias']==alias}
review_rows=[r for r in rt.jsonl(analysis/'reviews.jsonl') if r['candidate_alias']==alias]
reviews={}
for row in review_rows:reviews.setdefault(row['response_key'],{})[row['review_source']]=row
human_records={r['association']['response_key']:r for r in rt.jsonl(root/'results/reviews/consolidated/v1/human_unblinded/human_assessments.jsonl')}
private=root/'results/reviews/private/human';private_context=human._private(private);mapping=private_context[2]
imported=root/'results/reviews/imports/human_01';provenance=rt.read_json(imported/'import_manifest.json')
for filename,sha in provenance['files_sha256'].items():
    if rt.digest(imported/filename)!=sha:raise ValueError('Trusted human import changed')
blinded={r['review_id']:r for r in rt.jsonl(imported/'human_reviews.jsonl')}
eligibility={(r['candidate_alias'],r['task_id']):r for r in rt.jsonl(root/'results/reviews/rubric_v2_standalone_v1_1/private/response_eligibility.jsonl')}
entries=[]
for run in meta['source_run_metadata']:
    folder=root/run['source_directory'];tasks=rt.read_json(folder/'selected_tasks.json')['tasks'];raw={r['task_id']:r for r in rt.jsonl(folder/'responses.jsonl')}
    for task in tasks:
        tid=task['id'];key=human._key(alias,tid);export=responses[key];stored=raw[tid]
        if rt.value_hash(stored)!=export['source']['response_sha256']:raise ValueError('Original response differs from authoritative export')
        source_reviews={s:r['review'] for s,r in reviews.get(key,{}).items()}
        if export['eligible']:
            for slot in ('judge_a','judge_b'):
                if source_reviews[slot]!=context['responses'][key]['judges'][slot]:raise ValueError('Canonical judge assessment mismatch')
        h=human_records.get(key)
        if h:
            private_identity=mapping[h['review_id']]
            if (private_identity['candidate_alias'],private_identity['original_task_id'])!=(alias,tid):raise ValueError('Human identity association differs')
            expected=deepcopy(blinded[h['review_id']]['review']);expected['task_id']=tid
            if expected!=source_reviews['human'] or expected!=h['review']:raise ValueError('Canonical human assessment mismatch')
        entry={'alias':alias,'model':meta['model'],'response_key':key,'task':task,'response':stored,'eligible':export['eligible'],
            'eligibility':eligibility[(alias,tid)],'reviews':source_reviews,'human':h,'source':export['source'],
            'review_sources':{s:r['source_provenance'] for s,r in reviews.get(key,{}).items()}}
        if c.response_record(entry)!=export:raise ValueError('Original response/aggregation/selection projection differs')
        entries.append(entry)
if len(entries)!=140 or sum(e['eligible'] for e in entries)!=133:raise ValueError('Pilot response coverage differs')
proof=c.build_workbook(source,pilot,entries)
expected_counts={'judge_a':870,'judge_b':870,'human':169}
if proof['criterion_counts']!=expected_counts:raise ValueError('Pilot criterion coverage differs')
if sum('human' in e['reviews'] for e in entries)!=24:raise ValueError('Pilot human response count differs')
from zipfile import ZipFile
import xml.etree.ElementTree as ET
old_pilot=previous/'Pilot_Qwen35_122B.xlsm'
if rt.digest(old_pilot)!=rt.read_json(out/'sources.v1.json')['previous_pilot']['sha256']:raise ValueError('Previous pilot changed')
with ZipFile(old_pilot) as old,ZipFile(pilot) as new:
    if set(old.namelist())!=set(new.namelist()):raise ValueError('Package inventory changed')
    changed=[name for name in old.namelist() if old.read(name)!=new.read(name)]
    if set(changed)!={'xl/worksheets/sheet4.xml','xl/drawings/drawing1.xml'}:raise ValueError('Unrelated workbook parts changed: '+str(changed))
    old_main=ET.fromstring(old.read('xl/worksheets/sheet4.xml'));new_main=ET.fromstring(new.read('xl/worksheets/sheet4.xml'))
    def retained(root):return {cell.get('r'):ET.tostring(cell) for cell in root.findall('./{*}sheetData/{*}row/{*}c') if c._cell_position(cell.get('r'))[1]<=21}
    if retained(old_main)!=retained(new_main):raise ValueError('Retained A:U cell data, formulas, cached values or formatting changed')
    def columns(root):
        return {n:{**col.attrib,'min':str(n),'max':str(n)} for col in root.findall('./{*}cols/{*}col') for n in range(int(col.get('min')),min(int(col.get('max')),21)+1)}
    if columns(old_main)!=columns(new_main):raise ValueError('Retained column formatting changed')
    for kind in ('sheetViews','sheetFormatPr','conditionalFormatting','dataValidations','sheetProtection','pageMargins','pageSetup','drawing','extLst'):
        if [ET.tostring(n) for n in old_main.findall('./{*}'+kind)]!=[ET.tostring(n) for n in new_main.findall('./{*}'+kind)]:raise ValueError('Retained worksheet controls/layout changed: '+kind)
    if [r.attrib for r in old_main.findall('./{*}sheetData/{*}row')]!=[r.attrib for r in new_main.findall('./{*}sheetData/{*}row')]:raise ValueError('Row formatting changed')
rt.write_json(out/'pilot_validation.json',{'candidate_alias':alias,'original_responses':140,'eligible':133,'excluded':7,
    'judge_reviews':266,'judge_criteria':1740,'human_reviews':24,'human_criteria':169,
    'canonical_analysis_export_match':True,'main_retained_cells_and_styles_exact':True,
    'other_eight_worksheets_byte_identical':True,'changed_parts':changed,
    'scientific_assessment_changes':0,'confirmed_explanation_classifications_blank':True,
    'existing_retained_formulas_preserved':True,'no_formula_static_value_substitution':True,
    'validation':proof,'original_sha256':rt.digest(source),'previous_pilot_sha256':rt.digest(old_pilot),'pilot_sha256':rt.digest(pilot),
    'native_excel_acceptance':'pending researcher check and actual saved-copy revalidation',
    'remaining_two_masters_regenerated':False,'scientific_metrics_calculated':False})
rt.write_json(out/'authoritative_sources.json',{'bindings_verified':verification,'scientific_exports_and_source_imports_unchanged':True,
    'historical_dataset_seal_not_rewritten':True,'repaired_diagnostic_used_as_scientific_input':False})
rt.write_json(out/'implementation.v1.json',{'main_layout_version':c.MAIN_LAYOUT_VERSION,'authority_file':'evidence/researcher_request.txt',
    'authority_sha256':rt.digest(out/'evidence/researcher_request.txt'),
    'changed_implementation':'llm_experiments/review_consolidation.py','current_sha256':rt.digest(root/'llm_experiments/review_consolidation.py'),
    'previous_implementation_archive':'evidence/consolidation_before.py','previous_sha256':rt.digest(out/'evidence/consolidation_before.py'),
    'correction':'A:U presentation only; preserve numeric cell-order serializer; relocate existing disarmed drawing below data',
    'scientific_rules_changed':False,'existing_manifest_hashes_rewritten':False,
    'historical_v1_seal':'Preserved with its historical code binding. Exact old code remains archived; this sidecar binds the authorized presentation upgrade.'})
print(rt.canonical({'pilot':str(pilot.relative_to(root)),'responses':140,'eligible':133,'judge_reviews':266,'judge_criteria':1740,
    'human_reviews':24,'human_criteria':169,'retained_A_U_cells_and_other_eight_sheets_unchanged':True,'native_acceptance':'pending'}))
