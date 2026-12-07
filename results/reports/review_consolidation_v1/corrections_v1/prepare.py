"""One-time, explicitly authorized applicability corrections; no import."""
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile
import hashlib, json, os, re, shutil
from llm_experiments import judge_review_runtime as rt
from llm_experiments import human_amendment as amended, human_review as human
from llm_experiments import human_workbook as wb, human_normalize as normalization
from llm_experiments import human_ooxml, human_native
from dataset_pipeline import rubric_v20 as rubric

root=Path.cwd()
base=root/'results/reports/review_consolidation_v1'
source=base/'amendment_v1/Human_Review_Normalized.xlsm'
target=base/'amendment_v1/Human_Review_Corrected.xlsm'
out=base/'corrections_v1'
authority=Path('/Users/luisaplasczymonka/.codex/attachments/995f84f9-9215-464f-b8ae-fd15ddd823ab/Pasted text.txt')
private=root/'results/reviews/private/human'
expected=[
 ('HR-22a591e6d8dbbcda580eb6b9aa5d62e8','RE-M3','G126'),
 ('HR-22a591e6d8dbbcda580eb6b9aa5d62e8','VC-M3','G129'),
 ('HR-4cd1087fef5bd42e918f61ee0d7b1a07','RE-M3','G175'),
 ('HR-4cd1087fef5bd42e918f61ee0d7b1a07','VC-M3','G178'),
 ('HR-6193ceb7babc145ae2739ddc3b894312','RE-M3','G133'),
 ('HR-6193ceb7babc145ae2739ddc3b894312','VC-M3','G136'),
 ('HR-a8a9ff1f835d4802ec9a040b50601254','RE-TR3','G91'),
 ('HR-c2068912c6c60687366241d2e9fd5028','RE-TR3','G98'),
 ('HR-c6656331af396aa6f92c3755e8b303bf','RE-TR3','G112')]
if target.exists() or out.exists():raise FileExistsError('Preserve existing corrected output; fresh version required')
baseline={str(p.relative_to(root)):rt.digest(p) for folder in ('results','llm_experiments','dataset_pipeline','docs','tests') for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p) and not p.name.startswith('~$')}
Path('/tmp/human_correction_before.json').write_text(json.dumps(baseline))
# Authenticate all previously reported amendment evidence before mutation.
old=rt.read_json(base/'amendment_v1/artifact_manifest.json')
for path,sha in old['files_sha256'].items():
    if rt.digest(base/'amendment_v1'/path)!=sha:raise ValueError('Previous amendment evidence changed: '+path)
if rt.digest(source)!='ff13fba1498b48be801812f521df5fdad1c4d52ccf5c684f5fe938157d516501':
    raise ValueError('Normalized baseline changed')
_,manifest,_,snapshots=amended.contract(private)
locations=manifest['assignments']['primary']['locations']
action_path=base/'amendment_v1/applicability_actions.json'
actions=rt.read_json(action_path)['actions']
by_key={(a['review_id'],a['criterion_id'],a['cell']):a for a in actions}
if len(actions)!=9 or set(by_key)!=set(expected):raise ValueError('Authorization/action-list mismatch')
before=wb.worksheet_cells(source)
cells=before['Kriterienbewertung A']['cells']
corrections=[]
for rid,cid,address in expected:
    action=by_key[(rid,cid,address)];row=address[1:];loc=locations[rid]
    if (cells.get('B'+row),cells.get('C'+row),cells.get(address))!=(rid,cid,'Correct'):
        raise ValueError('Previous rating/stable association mismatch')
    if not loc['criterion_first']<=int(row)<=loc['criterion_last']:
        raise ValueError('Criterion outside authenticated response range')
    reference=snapshots['primary'][rid]['reference']
    if (action['worksheet']!='Kriterienbewertung A' or action['existing_human_rating']!='Correct'
        or action['expected_status']!='Not applicable' or action['expected_applicability'] is not False
        or reference['task_applicability'][cid] is not False
        or rt.value_hash(reference)!=action['frozen_reference_sha256']):
        raise ValueError('Frozen applicability or action changed')
    corrections.append({'review_id':rid,'criterion_id':cid,'worksheet':'Kriterienbewertung A','cell':address,
        'previous_status':'Correct','authorized_status':'Not applicable','condition':action['condition'],
        'scientific_rationale':action['explanation'],'frozen_reference_sha256':action['frozen_reference_sha256'],
        'frozen_criterion_sha256':action['frozen_criterion_sha256'],'researcher_explicitly_authorized':True})
out.mkdir(mode=0o700)
shutil.copyfile(authority,out/'authorization.txt')
shutil.copyfile(Path(__file__),out/'prepare.py')
human_ooxml.edit_cells(source,target,{'xl/worksheets/sheet2.xml':{address:'Not applicable' for _,_,address in expected}})
after=wb.worksheet_cells(target)
values_a=normalization.entered_values(before,locations)
values_b=normalization.entered_values(after,locations)
diffs=[]
for key in values_a:
    a,b=values_a[key],values_b[key]
    if a!=b:
        rid,cid=key
        if cid=='task' or a[1:]!=b[1:] or (a[0],b[0])!=('Correct','Not applicable'):
            raise ValueError('Unauthorized supporting field change')
        diffs.append((rid,cid))
if set(diffs)!={(rid,cid) for rid,cid,_ in expected} or len(diffs)!=9:
    raise ValueError('Not exactly nine authorized rating changes')
all_cell_diffs=[]
for name in wb.SHEETS:
    if before[name]['formulas']!=after[name]['formulas']:raise ValueError('Formula changed')
    for addr in before[name]['cells'].keys()|after[name]['cells'].keys():
        if before[name]['cells'].get(addr,'')!=after[name]['cells'].get(addr,''):
            all_cell_diffs.append((name,addr))
if set(all_cell_diffs)!={('Kriterienbewertung A',addr) for _,_,addr in expected}:
    raise ValueError('Unexpected changed cell')
with ZipFile(source) as z1,ZipFile(target) as z2:
    if z1.namelist()!=z2.namelist():raise ValueError('Package inventory changed')
    changed_parts=[n for n in z1.namelist() if z1.read(n)!=z2.read(n)]
    if changed_parts!=['xl/worksheets/sheet2.xml']:raise ValueError('Unexpected changed OOXML part')
    # Compare the surrounding bytes of the modified sheet, masking only the
    # exact nine cells. No sheet-wide namespace reserialization is allowed.
    def masked(raw):
        for _,_,addr in expected:
            raw,n=re.subn(rb'<c\b[^>]*\br="'+addr.encode()+rb'"[^>]*(?:/>|>.*?</c>)',b'<AUTHORIZED_CELL/>',raw,flags=re.S)
            if n!=1:raise ValueError('Missing/duplicate lexical cell')
        return raw
    if masked(z1.read(changed_parts[0]))!=masked(z2.read(changed_parts[0])):
        raise ValueError('Surrounding XML bytes changed')
report=amended.stage(private,target,out/'staging')
if (report['valid_reviews'],report['complete_reviews'],report['present_criterion_rows'],report['invalid_reviews'],report['incomplete_reviews'])!=(75,75,542,0,0):
    raise ValueError('Corrected staging did not meet required coverage')
records=rt.jsonl(out/'staging/staged_reviews.jsonl')
if len({r['review_id'] for r in records})!=75 or sum(len(r['review']['criterion_evaluations']) for r in records)!=542:
    raise ValueError('Missing/duplicate response coverage')
comparison=[]
binary_groups=rubric.load_catalog()['annotation_contract']['binary_groups']
def independent_status_label(values):
    if not values or any(v is None for v in values):return 'no status'
    if any(v in ('Incorrect','Missing') for v in values):return 'incorrect'
    if 'Mostly incorrect' in values:return 'mostly incorrect'
    if 'Mostly correct' in values:return 'mostly correct'
    if 'Correct' in values:return 'correct'
    return 'no status'
for r in records:
    rid=r['review_id'];kind=r['review']['task_type'];loc=locations[rid]
    statuses_a={cells['C'+str(n)]:cells.get('G'+str(n)) for n in range(loc['criterion_first'],loc['criterion_last']+1)}
    statuses_b={c['criterion_id']:c['status'] for c in r['review']['criterion_evaluations']}
    # The original vector is rating-only diagnostic evidence, not an accepted
    # applicability-valid review. The corrected vector enforces frozen apps.
    agg_a=rubric.aggregate(statuses_a,kind)
    agg_b=rubric.aggregate(statuses_b,kind,snapshots['primary'][rid]['reference']['task_applicability'])
    if agg_a['label']!=independent_status_label(list(statuses_a.values())) or agg_b['label']!=independent_status_label(list(statuses_b.values())):
        raise ValueError('Independent aggregation mismatch')
    if r['label']!=agg_b['label'] or r['binary_label']!=agg_b['binary_label']:
        raise ValueError('Staged aggregation mismatch')
    comparison.append({'review_id':rid,'ordinal_changed':agg_a['label']!=agg_b['label'],
        'binary_changed':agg_a['binary_label']!=agg_b['binary_label'],
        'before_classification_sha256':rt.value_hash(agg_a),'after_classification_sha256':rt.value_hash(agg_b),
        'independent_precedence_check':'pass'})
if any(c['ordinal_changed'] or c['binary_changed'] for c in comparison):
    raise ValueError('Unexpected explanation classification change; preserve evidence and investigate')
rt.write_json(out/'aggregation.json',{'responses_compared':75,'ordinal_classifications_changed':0,'binary_classifications_changed':0,
    'classification_values_and_distributions_disclosed':False,'before_basis':'rating-only; original nine applicability conflicts not waived',
    'after_basis':'validated corrected frozen-applicability vector','independent_precedence_cross_check':'pass','comparisons':comparison,
    'native_excel_recalculation_verified':False})
rt.write_json(out/'corrections.v1.json',{'correction_manifest_version':'1.0','date':'2026-12-06',
    'authorization':{'file':'authorization.txt','sha256':rt.digest(out/'authorization.txt'),'researcher_explicit':True,
        'native_acceptance_required_before_import':True,'further_scientific_approval_after_native_acceptance_required':False},
    'authoritative_action_list':{'path':str(action_path.relative_to(root)),'sha256':rt.digest(action_path)},
    'source':{'path':str(source.relative_to(root)),'sha256':rt.digest(source)},
    'corrected':{'path':str(target.relative_to(root)),'sha256':rt.digest(target)},
    'original_completed':{'path':'results/reviews/Human_Review.xlsm','sha256':rt.digest(root/'results/reviews/Human_Review.xlsm')},
    'corrections':corrections,'changed_ratings':9,'unchanged_ratings':533,'supporting_values_preserved_verbatim':True,
    'changed_ooxml_parts':changed_parts,'surrounding_sheet_xml_bytes_preserved':True,
    'formulas_vba_and_workbook_controls_preserved':True,'rubric_and_aggregation_rules_changed':False,
    'implementation_sha256':{p:rt.digest(root/p) for p in ('llm_experiments/human_ooxml.py','llm_experiments/human_amendment.py','llm_experiments/human_contract.py','dataset_pipeline/rubric_v20.py')},
    'preparation_script_sha256':rt.digest(out/'prepare.py')})
rt.write_json(out/'readiness.v3.json',{'date':'2026-12-06','status':'PAUSED — CORRECTED WORKBOOK NATIVE EXCEL ACCEPTANCE REQUIRED',
    'human_documentation_contract_version':'1.1','complete_valid_responses':75,'valid_criterion_assessments':542,
    'applicability_conflicts':0,'missing_required_ratings':0,'invalid_statuses':0,'duplicate_assessments':0,
    'authorized_rating_changes':9,'all_other_ratings_unchanged':533,'explanation_classifications_changed':0,
    'programmatic_validation':'passed','native_excel_acceptance':'pending researcher confirmation and saved-copy revalidation',
    'expected_native_saved_copy':'results/reports/review_consolidation_v1/amendment_v1/Human_Review_Corrected_Native.xlsm',
    'finalized_import':'not performed','controlled_unblinding':'not performed','master_workbooks_modified':False,
    'scientific_metrics_calculated':False,'additional_scientific_approval_required_after_native_acceptance':False})
for p in out.rglob('*'):
    os.chmod(p,0o700 if p.is_dir() else 0o600)
os.chmod(target,0o600)
print(rt.canonical({'responses_valid':75,'criteria_valid':542,'changes':9,'other_ratings_unchanged':533,'classification_changes':0,
    'corrected_sha256':rt.digest(target),'native_acceptance':'pending','actual_import':'not performed'}))
