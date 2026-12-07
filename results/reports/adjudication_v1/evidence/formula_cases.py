from pathlib import Path
from tests.test_review_adjudication import cases
from llm_experiments import review_adjudication as adj,judge_review_runtime as rt
source={s:{} for s in ('Aufgaben & Antworten','Kriterienbewertung A','Kriterienbewertung B','Kriterienbewertung Human')};tests=[];locs=[];last={'judge_a':2,'judge_b':2,'human':2}
for i,case in enumerate(cases(),2):
 task='SYNTHETIC_'+str(i);states=case['states'];loc={}
 main=source['Aufgaben & Antworten'];main['B'+str(i)]=task;main['T'+str(i)]='ja' if case['eligible'] else 'nein'
 for slot,sheet,lab,status in [('judge_a','Kriterienbewertung A','G','H'),('judge_b','Kriterienbewertung B','J','K'),('human','Kriterienbewertung Human','Q','R')]:
  s=states[slot];main[lab+str(i)]=s['label'] or '';main[status+str(i)]='reviewed' if s['present'] and s['complete'] else 'in progress' if s['present'] else 'nicht ausgewählt' if slot=='human' else ''
  loc[slot]=[]
  if s['present']:
   n=last[slot];last[slot]+=2
   for off,dim in enumerate(('RE','VC')):
    row=n+off;cid=dim+'-SYNTHETIC'
    loc[slot].append({'row':row,'criterion_id':cid,'dimension':dim})
    for col,value in [('B',task),('C',cid),('D',dim),('G','Correct'),('J','ja')]:source[sheet][col+str(row)]=value
 locs.append((i,case,loc))
for i,case,loc in locs:
 tests.append({'cell':'N'+str(i),'formula':adj.final_formula(i,case['states'],loc,last),'expected':case['expected']['final_explanation_classification'] or ''})
record={'candidate_alias':'synthetic_policy_cases','source_cells':source,'final_formulas':tests}
rt.write_json('/tmp/adjudication_synthetic_projection.json',[record])
print('Prepared',len(tests),'synthetic policy combinations for independent formula-engine verification.')
