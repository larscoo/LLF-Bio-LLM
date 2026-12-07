from pathlib import Path
from collections import Counter
import hashlib
from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import judge_review_runtime as rt,review_consolidation as c,review_adjudication as adj,master_native
root=Path.cwd();out=root/'results/reports/adjudication_v1';analysis=root/'results/reviews/consolidated/v1/analysis'
baseline={r['response_key']:r for r in rt.jsonl(analysis/'responses.jsonl')}
rawreviews=rt.jsonl(analysis/'reviews.jsonl');rawcriteria=rt.jsonl(analysis/'criteria.jsonl')
if len({(r['response_key'],r['review_source']) for r in rawreviews})!=len(rawreviews):raise ValueError('Duplicate source review')
if len({(r['response_key'],r['review_source'],r['assessment']['criterion_id']) for r in rawcriteria})!=len(rawcriteria):raise ValueError('Duplicate source criterion')
counts=Counter(r['review_source'] for r in rawreviews);cc=Counter(r['review_source'] for r in rawcriteria)
assert counts=={'judge_a':352,'judge_b':352,'human':75};assert cc=={'judge_a':2290,'judge_b':2290,'human':542}
final=rt.jsonl(root/'results/reviews/consolidated/adjudicated_v2/responses.jsonl')
if len(final)!=420 or {r['response_key'] for r in final}!=set(baseline):raise ValueError('Final export population differs')
for row in final:
 old=baseline[row['response_key']]
 for key,value in old.items():
  if key not in ('adjudication_status','adjudicated') and row[key]!=value:raise ValueError('Independent export field changed: '+key)
 if row['pre_adjudication_response_sha256']!=rt.value_hash(old):raise ValueError('Baseline hash differs')
 d=adj.decide(row['eligible'],**row['adjudication']['independent_aggregation_inputs'])
 if any(row['adjudication'][k]!=v for k,v in d.items()):raise ValueError('Final policy decision mismatch')
 if row['final_explanation_classification']!=d['final_explanation_classification'] or row['final_binary_classification']!=rubric.binary_label(row['final_explanation_classification']):raise ValueError('Final ordinal/binary mapping differs')
bykey={r['response_key']:r for r in final};reviewmap={(r['candidate_alias'],r['task_id'],r['review_source']):r['review'] for r in rawreviews}
proofs=[];orders=[];manifest=rt.read_json(out/'workbooks.v1.json')
for item in manifest['workbooks']:
 path=root/item['staged_workbook'];sheets=rubric.workbook_source(path);main=sheets['Aufgaben & Antworten']['cells'];alias=item['candidate_alias'];criteria=Counter();tasks=set()
 for addr,tid in main.items():
  if not(addr.startswith('B') and addr[1:].isdigit()) or addr=='B1' or not tid:continue
  n=addr[1:];key=next(k for k,r in baseline.items() if r['candidate_alias']==alias and r['task_id']==tid);record=bykey[key];tasks.add(tid)
  if main.get('D'+n,'')!=record['question'] or main.get('E'+n,'')!=(record['explanation'] or ''):raise ValueError('Immutable question/explanation differs')
  if main.get('P'+n,'')!=c._text(record['answer']):raise ValueError('Original final answer differs')
  for slot,col in [('judge_a','G'),('judge_b','J'),('human','Q')]:
   expected=record['reviews'][slot]['label'] or ('no status' if slot!='human' or record['reviews'][slot]['state'] in ('reviewed_complete','reviewed_unresolved') else '')
   if main.get(col+n,'')!=expected:raise ValueError('Independent classification changed')
  if main.get('N'+n,'')!=(record['final_explanation_classification'] or ''):raise ValueError('Final classification differs')
 for slot,name in [('judge_a','Kriterienbewertung A'),('judge_b','Kriterienbewertung B'),('human',c.HUMAN_SHEET)]:
  cells=sheets[name]['cells']
  for addr,cid in cells.items():
   if not(addr.startswith('C') and addr[1:].isdigit()) or addr=='C1' or not cid:continue
   n=addr[1:];tid=cells['B'+n];review=reviewmap.get((alias,tid,slot))
   if review is None:
    if any(cells.get(col+n,'') for col in 'GHIJK'):raise ValueError('Fabricated criterion assessment')
    continue
   raw=next(r for r in review['criterion_evaluations'] if r['criterion_id']==cid)
   for col,field in zip('GHIJK',('status','justification','evidence_quote','checked','reviewer_note')):
    if cells.get(col+n,'')!=c._text(raw[field]):raise ValueError('Canonical independent criterion content differs')
   criteria[slot]+=1
 proofs.append({'candidate_alias':alias,'original_responses':len(tasks),'canonical_criterion_assessments':dict(criteria),'independent_ordinal_labels':'exact','new_final_ordinal_and_binary_labels':'exact','new_workbook_sha256':rt.digest(path)})
 orders.append({'candidate_alias':alias,'vba_sha256':hashlib.sha256(master_native.parts(path)['xl/vbaProject.bin']).hexdigest()})
rt.write_json(out/'reconciliation.json',{'status':'pass','original_responses':420,'eligible':352,'excluded':68,'source_review_counts':dict(counts),'source_criterion_counts':dict(cc),'missing_or_duplicate_records':0,'all_independent_baseline_fields_and_assessments_exact':True,'workbooks':proofs,'no_performance_metrics_computed':True})
old=rt.read_json(out/'worksheet_order.json')
for a,b in zip(old['workbooks'],orders):a['vba_sha256']=b['vba_sha256']
old['supersedes']='worksheet_order.json (the initial vba_sha256 field hashed a canonical hex string rather than raw VBA bytes; structural test outcomes unchanged)';rt.write_json(out/'worksheet_order.v2.json',old)
print('Reconciled all 420 responses, 704 judge reviews/4580 criteria, and 75 human reviews/542 criteria; no scientific changes.')
