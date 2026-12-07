from pathlib import Path
from collections import Counter
from llm_experiments import review_adjudication as adj,review_consolidation as c,master_native as native,judge_review_runtime as rt
root=Path.cwd();out=root/'results/reports/adjudication_v1'
if (out/'population.json').exists():raise FileExistsError('Preserve prior build; fresh version required')
# The actual native-saved candidate_02 pilot must pass before other generation.
accepted=out/'evidence/pilot_native.xlsm'
proof=native.verify(accepted,root/'results/reports/review_consolidation_v1/layout_v1/Pilot_Qwen35_122B_AU.xlsm')
rt.write_json(out/'native_pilot_gate.json',{'status':'passed','native_researcher_statement':'evidence/request.txt','programmatic':proof})
context,entries=adj.load_consolidated(root)
states={e['response_key']:adj.review_states(e,context) for e in entries}
decisions={e['response_key']:adj.decide(e['eligible'],**states[e['response_key']]) for e in entries}
issues=[{'response_key':key,'reason':d['reason']} for key,d in decisions.items() if d['requires_manual_adjudication']]
invalid=[{'response_key':key,'slot':slot,'state':v} for key,s in states.items() for slot,v in s.items() if v['present'] and not adj.usable(v)]
counts=Counter(d['adjudication_source'] for d in decisions.values())
if issues or invalid or dict(counts)!={'human_review':75,'judge_consensus':277,'ineligible_response':68}:
 rt.write_json(out/'blocker.json',{'stage':'authorized policy source validation','issues':issues,'invalid':invalid,'actual_source_counts':dict(counts),'no_scientific_assessments_changed':True});raise ValueError('Unexpected source completeness or policy coverage; stopped')
models={};expected={'candidate_01':(140,140,0),'candidate_02':(140,133,7),'candidate_03':(140,79,61)}
for alias in expected:
 group=[e for e in entries if e['alias']==alias];actual=(len(group),sum(e['eligible'] for e in group),sum(not e['eligible'] for e in group))
 if actual!=expected[alias]:raise ValueError('Candidate eligibility population differs')
 models[alias]={'model':group[0]['model'],'original':actual[0],'eligible':actual[1],'excluded':actual[2],
  'source_counts':dict(Counter(decisions[e['response_key']]['adjudication_source'] for e in group))}
rt.write_json(out/'population.json',{'original_responses':420,'eligible':352,'excluded':68,'source_counts':dict(counts),'unresolved':len(issues),'models':models,'independent_assessments_changed':0,'no_metrics_calculated':True})
(out/'bases').mkdir();(out/'workbooks').mkdir();records=[]
names={'candidate_01':'Master_GPT_OSS_120B.xlsm','candidate_02':'Master_Qwen35_122B.xlsm','candidate_03':'Master_Qwen35_9B.xlsm'}
for alias in expected:
 group=[e for e in entries if e['alias']==alias]
 if alias=='candidate_02':base=accepted
 else:
  meta=context['manifest']['candidates'][alias];original=c.original_master(root,meta);base=out/'bases'/f'{alias}.xlsm'
  build=c.build_workbook(original,base,group);rt.write_json(out/'bases'/f'{alias}.json',build)
 local_states={e['task']['id']:states[e['response_key']] for e in group};local_decisions={e['task']['id']:decisions[e['response_key']] for e in group}
 dest=out/'workbooks'/names[alias]
 validation=adj.apply_workbook(base,dest,group,local_states,local_decisions,applied_date='2026-12-07')
 records.append({'candidate_alias':alias,'model':group[0]['model'],'staged_workbook':str(dest.relative_to(root)),'staged_sha256':rt.digest(dest),
  'basis':str(base.relative_to(root)),'basis_sha256':rt.digest(base),'validation':validation,
  'intended_authoritative_path':context['manifest']['candidates'][alias]['master_workbook'],
  'expected_native_saved_copy':str(dest.with_name(dest.stem+'_Native.xlsm').relative_to(root)),
  'native_final_acceptance':'pending','authoritative_publication':'deferred until all three actual native copies pass revalidation'})
rt.write_json(out/'workbooks.v1.json',{'policy_version':adj.VERSION,'workbooks':records,'all_native_gates_passed':False,'existing_authoritative_workbooks_overwritten':False})
authority={'request_path':str((out/'evidence/request.txt').relative_to(root)),'request_sha256':rt.digest(out/'evidence/request.txt'),'policy_version':adj.VERSION,'authorized_after_independent_reviews_before_performance_analysis':True}
rows=adj.export_analysis(entries,states,decisions,root/'results/reviews/consolidated/adjudicated_v1',authority=authority)
# Excel-engine check projection: ONLY the new final N formulas and fixed source
# inputs. The overview and all scientific metric formulas are deliberately absent.
from dataset_pipeline import rubric_v20 as rubric
checks=[]
for record in records:
 sheets=rubric.workbook_source(root/record['staged_workbook']);cells=sheets['Aufgaben & Antworten']['cells'];groups={e['task']['id']:e for e in entries if e['alias']==record['candidate_alias']}
 source={}
 for sheet in ('Aufgaben & Antworten','Kriterienbewertung A','Kriterienbewertung B',c.HUMAN_SHEET):
  if sheet=='Aufgaben & Antworten':source[sheet]={addr:v for addr,v in sheets[sheet]['cells'].items() if ''.join(x for x in addr if x.isalpha()) in ('B','G','H','J','K','Q','R','T')}
  else:source[sheet]={addr:v for addr,v in sheets[sheet]['cells'].items() if ''.join(x for x in addr if x.isalpha()) in ('B','C','D','G','J')}
 formulas=[]
 for addr,tid in cells.items():
  if addr.startswith('B') and addr[1:].isdigit() and addr!='B1' and tid:
   key=groups[tid]['response_key'];n=addr[1:];formulas.append({'cell':'N'+n,'formula':sheets['Aufgaben & Antworten']['formulas']['N'+n]['text'],'expected':decisions[key]['final_explanation_classification'] or ''})
 checks.append({'candidate_alias':record['candidate_alias'],'source_cells':source,'final_formulas':formulas})
rt.write_json('/tmp/adjudication_excel_projection.json',checks)
print(rt.canonical({'workbooks_staged':len(records),'original':420,'human_review':counts['human_review'],'judge_consensus':counts['judge_consensus'],'excluded':counts['ineligible_response'],'unresolved':0,'authoritative_publication':'pending native acceptance'}))
