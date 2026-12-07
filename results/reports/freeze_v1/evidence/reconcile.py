from pathlib import Path
from collections import Counter
from copy import deepcopy
from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import review_adjudication as adj,judge_review_runtime as rt
root=Path.cwd();out=root/'results/reports/freeze_v1'
# This revalidates the trusted six-import closure read-only, not a new import.
context,entries=adj.load_consolidated(root)
states={e['response_key']:adj.review_states(e,context) for e in entries}
decisions={e['response_key']:adj.decide(e['eligible'],**states[e['response_key']]) for e in entries}
if any(d['requires_manual_adjudication'] for d in decisions.values()):raise ValueError('Unexpected unresolved scientific source')
raw=rt.jsonl(root/'results/reviews/consolidated/v1/analysis/reviews.jsonl')
criteria=rt.jsonl(root/'results/reviews/consolidated/v1/analysis/criteria.jsonl')
if Counter(r['review_source'] for r in raw)!={'judge_a':352,'judge_b':352,'human':75}:raise ValueError('Review coverage mismatch')
if Counter(r['review_source'] for r in criteria)!={'judge_a':2290,'judge_b':2290,'human':542}:raise ValueError('Criterion coverage mismatch')
if len({(r['response_key'],r['review_source']) for r in raw})!=779 or len({(r['response_key'],r['review_source'],r['assessment']['criterion_id']) for r in criteria})!=5122:raise ValueError('Duplicate independent records')
exports={r['response_key']:r for r in rt.jsonl(root/'results/reviews/consolidated/adjudicated_v2/responses.jsonl')}
if len(exports)!=420:raise ValueError('Final export coverage mismatch')
for entry in entries:
 key=entry['response_key'];record=exports[key]
 if record['adjudication']['independent_aggregation_inputs']!=states[key]:raise ValueError('Export validity states differ from actual trusted sources')
 for field,value in decisions[key].items():
  if record['adjudication'][field]!=value:raise ValueError('Final export adjudication mismatch')
 if record['final_explanation_classification']!=decisions[key]['final_explanation_classification']:raise ValueError('Final export label mismatch')
registry=rt.read_json(root/'results/reports/adjudication_v1/workbooks.v1.json');proof=[];count=Counter()
for rec in registry['workbooks']:
 alias=rec['candidate_alias'];saved=root/rec['expected_native_saved_copy'];sheets=rubric.workbook_source(saved);main=sheets['Aufgaben & Antworten']['cells']
 group={e['task']['id']:e for e in entries if e['alias']==alias};seen=set();rc=Counter()
 for address,tid in main.items():
  if not(address.startswith('B') and address[1:].isdigit()) or address=='B1' or not tid:continue
  n=address[1:];entry=group[tid];key=entry['response_key'];seen.add(tid);final=decisions[key]
  if main.get('N'+n,'')!=(final['final_explanation_classification'] or ''):raise ValueError('Actual native Excel final classification differs from deterministic policy')
  if not entry['eligible'] and main.get('N'+n,''):raise ValueError('Excluded response classified')
  count[final['adjudication_source']]+=1
 for slot,name in [('judge_a','Kriterienbewertung A'),('judge_b','Kriterienbewertung B'),('human','Kriterienbewertung Human')]:
  cells=sheets[name]['cells']
  for address,cid in cells.items():
   if not(address.startswith('C') and address[1:].isdigit()) or address=='C1' or not cid:continue
   n=address[1:];entry=group[cells['B'+n]];review=entry['reviews'].get(slot)
   if review is None:
    if any(cells.get(col+n,'') for col in 'GHIJK'):raise ValueError('Fabricated criterion ratings')
    continue
   expected=next(c for c in review['criterion_evaluations'] if c['criterion_id']==cid)
   for col,field in zip('GHIJK',('status','justification','evidence_quote','checked','reviewer_note')):
    value=expected[field];value='' if value is None else value
    if cells.get(col+n,'')!=value:raise ValueError('Native scientific criterion content changed')
   rc[slot]+=1
 if seen!=set(group):raise ValueError('Native task population incomplete')
 proof.append({'candidate_alias':alias,'original_responses':len(seen),'eligible':sum(e['eligible'] for e in group.values()),'excluded':sum(not e['eligible'] for e in group.values()),'criterion_counts':dict(rc),'native_final_labels_match_deterministic_adjudication':True,'sha256':rt.digest(saved)})
# Verify the authorized corrections against the actual accepted human records,
# existing private reassociation, and each corresponding native master cell.
corrections=rt.read_json(root/'results/reports/review_consolidation_v1/corrections_v1/corrections.v1.json')['corrections']
human_records={r['review_id']:r for r in rt.jsonl(root/'results/reviews/consolidated/v1/human_unblinded/human_assessments.jsonl')}
if len(corrections)!=9 or len({(r['review_id'],r['criterion_id']) for r in corrections})!=9:raise ValueError('Correction population differs')
for change in corrections:
 h=human_records[change['review_id']];key=h['association']['response_key'];entry=next(e for e in entries if e['response_key']==key)
 item=next(c for c in entry['reviews']['human']['criterion_evaluations'] if c['criterion_id']==change['criterion_id'])
 if item['status']!=change['authorized_status']:raise ValueError('Authorized applicability correction not preserved')
if count!={'human_review':75,'judge_consensus':277,'ineligible_response':68}:raise ValueError('Final provenance coverage differs')
rt.write_json(out/'reconciliation.json',{'status':'pass','original_responses':420,'eligible':352,'excluded':68,'independent_judge_reviews':704,'judge_criteria':4580,'human_reviews':75,'human_criteria':542,'authorized_applicability_corrections_verified':9,'source_counts':dict(count),'final_classifications':352,'unresolved':0,'missing_invalid_duplicate_records':0,'all_independent_scientific_fields_preserved':True,'native_excel_final_caches_match_actual_programmatic_adjudication':True,'workbooks':proof,'new_import_or_unblinding_performed':False,'scientific_performance_metrics_computed':False})
print('Native reconciliation passed: 420 originals, 352 final labels, 68 exclusions; all 9 authorized corrections and independent records preserved.')
