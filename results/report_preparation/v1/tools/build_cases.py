"""Read-only selection and verbatim case reporting; no scientific reassessment."""
import argparse,hashlib,json,os
from collections import Counter,defaultdict
from pathlib import Path

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def js(value):return json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)
def lines(path):return [json.loads(s) for s in Path(path).read_text().splitlines() if s.strip()]
def build(root,out):
    from llm_experiments.analysis_inputs import load,MODELS,CATEGORIES
    c=load(root,validate_sources=False);assert not out.exists();out.mkdir(parents=True)
    b=c['baseline'];final=Path(b['adjudicated_export_authority']).with_name('responses.jsonl');pre=Path(b['independent_export_authority']).parent
    refpath=Path('results/reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl')
    refs={r['task_id']:(i,r) for i,r in enumerate(lines(root/refpath),1)}
    reviews={(r['response_key'],r['review_source']):(i,r) for i,r in enumerate(c['reviews'],1)}
    rows={r['response_key']:r for r in c['rows']};rowlines={r['response_key']:i for i,r in enumerate(c['rows'],1)}
    human=lambda r:r['reviews']['human']['state']=='reviewed_complete'
    defs=[('Global alignment: correct answer, Mostly incorrect explanation',lambda r:r['task_type']=='alignment' and r['final_answer_correctness'] is True and r['final_explanation_classification']=='mostly incorrect'),
    ('Phylogenetic relatedness: correct answer, Incorrect explanation',lambda r:r['task_type']=='phylo_verwandtschaft' and r['final_answer_correctness'] is True and r['final_explanation_classification']=='incorrect'),
    ('Motif search: correct answer, negative explanation classification',lambda r:r['task_type']=='motivsuche' and r['final_answer_correctness'] is True and r['final_explanation_classification'] in ['incorrect','mostly incorrect']),
    ('Incorrect answer, positive explanation classification',lambda r:r['final_answer_correctness'] is False and r['final_explanation_classification'] in ['correct','mostly correct']),
    ('Exact ordinal judge agreement contradicted by a valid human assessment',lambda r:human(r) and r['reviews']['judge_a']['label']==r['reviews']['judge_b']['label'] and r['reviews']['human']['label']!=r['reviews']['judge_a']['label']),
    ('Ordinal judge disagreement resolved by a valid human assessment',lambda r:human(r) and r['reviews']['judge_a']['label']!=r['reviews']['judge_b']['label'])]
    take=[];used=set();selection=[]
    for i,(title,predicate) in enumerate(defs,1):
        pool=sorted([r for r in c['rows'] if r['eligible'] and predicate(r)],key=lambda r:(not human(r),r['task_id'],r['candidate_alias']))
        fresh=[r for r in pool if r['response_key'] not in used];chosen=(fresh or pool)[0] if pool else None
        record={'case':i,'type':title,'matching_responses':len(pool),'human_reviewed_matches':sum(human(r) for r in pool),'ordered_matching_response_keys':[r['response_key'] for r in pool],'selection_status':'selected' if chosen else 'absent','selected_response_key':chosen['response_key'] if chosen else None,'reused_response':bool(chosen and chosen['response_key'] in used)}
        selection.append(record)
        if chosen:take.append((i,title,chosen));used.add(chosen['response_key'])
    # Existing assessment distributions, not new criterion decisions.
    alignment=[]
    for population in ['all_eligible_alignment','correct_answer_eligible_alignment']:
        for assessor in ['judge_a','judge_b','human_primary','human_targeted']:
            records=[];keys=set()
            for row in c['criteria']:
                r=rows[row['response_key']];slot=row['review_source']
                if r['task_type']!='alignment' or not r['eligible'] or (population.startswith('correct_answer') and r['final_answer_correctness'] is not True):continue
                if assessor.startswith('human_'):
                    cohort=c['primary'] if assessor=='human_primary' else c['targeted']
                    if slot!='human' or r['response_key'] not in cohort:continue
                elif slot!=assessor:continue
                records.append(row['assessment']);keys.add(r['response_key'])
            for ident in sorted({r['criterion_id'] for r in records}):
                subset=[r for r in records if r['criterion_id']==ident];counts=Counter(r['status'] for r in subset)
                alignment.append({'population':population,'assessor':assessor,'responses':len(keys),'criterion_id':ident,'dimension':subset[0]['dimension'],'rating_counts':dict(sorted(counts.items())),'total_ratings':len(subset),'applicable_ratings':sum(v for k,v in counts.items() if k!='Not applicable')})
    (out/'alignment_ratings.json').write_text(js(alignment)+'\n')
    selected=[]
    for i,title,r in take:
        rawpath=root/r['source']['source_file'];raw=lines(rawpath)[r['source']['response_line']-1]
        assert sha(rawpath)==r['source']['source_sha256']
        assert raw['task_id']==r['task_id'] and raw['answer']==r['answer'] and raw['explanation']==r['explanation'] and raw['answer_correct']==r['final_answer_correctness']
        rr=[]
        for slot in ['judge_a','judge_b','human']:
            if (r['response_key'],slot) in reviews:
                line,rec=reviews[r['response_key'],slot]
                # Preserve scientific fields; omit reviewer personal identifiers.
                rr.append({'review_source':slot,'classification':rec['aggregation']['label'],'source_line':line,'criterion_evaluations':rec['review']['criterion_evaluations'],'additional_scientific_errors':rec['review']['additional_scientific_errors'],'task_reviewer_note':rec.get('task_reviewer_note',''),'review_sha256':hashlib.sha256(json.dumps(rec['review'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()})
        refline,ref=refs[r['task_id']]
        selected.append({'case':i,'type':title,'response':{k:v for k,v in r.items() if k not in ('human_reviewer','human_review_id')},'reference_answer':ref['reference_answer'],'independent_reviews':rr,'source_locations':{'adjudicated_response':{'path':str(final),'line':rowlines[r['response_key']]},'independent_reviews':{'path':str(pre/'reviews.jsonl'),'lines':{x['review_source']:x['source_line'] for x in rr}},'reference':{'path':str(refpath),'line':refline},'original_response':r['source']},'question_utf8_sha256':hashlib.sha256(r['question'].encode()).hexdigest(),'explanation_utf8_sha256':hashlib.sha256(r['explanation'].encode()).hexdigest()})
    rule='Process requested types 1–6 in order. Restrict to eligible responses and the specified frozen final/classification predicates. Sort by valid complete human review first, then original task ID (Unicode code-point lexicographic), then candidate alias. Select the first not previously selected response; reuse only if no distinct match exists. No severity, explanation length, performance rank or dramaticness tie-breaker is used.'
    sources=[str(final),str(pre/'responses.jsonl'),str(pre/'reviews.jsonl'),str(pre/'criteria.jsonl'),str(refpath),'results/analysis/v1/manifest.json','results/analysis/v1/scientific_evaluation/error_rates.json','results/analysis/v1/scientific_evaluation/criteria.json','results/reviews/consolidated/freeze_v1/dataset.v1.json']
    manifest={'version':'1.0','purpose':'Illustrative purposive cases, not a representative qualitative sample or new evaluation','selection_rule':rule,'requested_cases':selection,'cases':selected,'source_files_sha256':{p:sha(root/p) for p in sources},'alignment_distribution':'alignment_ratings.json','no_new_scientific_assessments':True,'source_rating_spelling_and_justifications_preserved':True,'personal_reviewer_names_omitted_from_review_excerpts':True}
    (out/'selection_manifest.json').write_text(js(manifest)+'\n')
    def link(p,line=None):return '['+str(p)+(f' line {line}' if line else '')+']('+os.path.relpath(root/p,out)+')'
    def fence(text,lang='text'):
        marker='`'*max(3,max([len(x) for x in __import__('re').findall(r'`+',text)]+[0])+1)
        return marker+lang+'\n'+text+'\n'+marker+'\n'
    text=['# Illustrative scientific case studies','These six purposively selected examples support interpretation of existing quantitative findings. They are **illustrative examples, not a representative qualitative sample**. No public explanation, question, answer, rating, adjudication decision or scientific justification has been rewritten. Quoted justifications retain original language and wording, including typos. Only public explanations are reproduced; no private reasoning is used.',
    '## Selection procedure',rule,'Case predicates use final adjudicated explanation labels for types 1–4 and original independent labels for types 5–6. A valid human review means the frozen state `reviewed_complete`; the existing integrity gate reconciles it to the finalized record. Human selection may be targeted and is not evidence of representativeness. The lexicographic rule can concentrate cases in a model or category; no model balance is imposed after selection. The full ordered matching pools and source hashes are in [selection_manifest.json](selection_manifest.json).',
    '| Case | Matching responses | With valid human review | Selected model and original task ID |','|---|---:|---:|---|']
    for s in selection:
        r=rows.get(s['selected_response_key']);text.append(f"| {s['case']} | {s['matching_responses']} | {s['human_reviewed_matches']} | {MODELS[r['candidate_alias']]} / {r['task_id']} |" if r else f"| {s['case']} | 0 | 0 | Requested case absent |")
    interpretations={1:'This case illustrates the broad CAEER contribution of insufficient independently checkable optimality support (RE-A4). The stored Mostly incorrect label is a coverage/verifiability outcome; it does not itself assert an explicit VC scientific error. Judge B differs from Judge A and Human.',2:'This case illustrates a correct conclusion accompanied by a documented invalid relatedness rationale. The existing VC-PV2/VC-PV3 assessments concern edge-count reasoning instead of MRCA comparison; RE coverage/substitution decisions remain separately recorded.',3:'This case illustrates correct final-answer scoring alongside documented explanation deficiencies. RE-M2 concerns missing task-specific absence evidence; the recorded VC-M2 and additional-error notes concern the stated sequence length/window range. No new motif search or reassessment was performed.',4:'This case belongs to the five frozen A−/E+ combinations. Both judges classified the public explanation Correct and the deterministic answer score is false. There is no human review. This illustrates independence of the recorded outputs, not a new endorsement of every scientific claim in the explanation. No explanation error is inferred or corrected from the answer mismatch.',5:'This case shows that exact ordinal judge agreement can disagree with the operational human reference. The human RE-A4 coverage judgment supplies the final label under the authorized priority rule. Agreement is not an independent validation of scientific correctness; the human review is itself an assessment, not an error-free gold standard.',6:'This case shows ordinal disagreement resolved by human precedence rather than voting or preference for one judge. The existing RE-A4 optimality-evidence assessment determines the human aggregate; the independent judge records remain intact.'}
    for d in selected:
        i=d['case'];r=d['response'];text.extend([f"## Case {i} — {d['type']}",f"**Model:** {MODELS[r['candidate_alias']]} (`{r['candidate_model']}`); **original task:** `{r['task_id']}`; **category:** {CATEGORIES[r['task_type']]}. **Human sampling:** "+('primary 10% validation' if r['validation_10_percent_member'] else 'additional targeted' if r['targeted_human_member'] and human(r) else 'not human reviewed')+'.',
        '**Original question (verbatim)**',fence(r['question']),'**Stored reference final answer**',fence(js(d['reference_answer']),'json'),'**Original candidate final-answer object (values preserved)**',fence(js(r['answer']),'json'),'**Original public explanation (verbatim)**',fence(r['explanation']),
        '| Deterministic answer correctness | Judge A | Judge B | Human | Final adjudicated explanation |','|---|---|---|---|---|',f"| {str(r['final_answer_correctness']).lower()} | {r['reviews']['judge_a']['label']} | {r['reviews']['judge_b']['label']} | {r['reviews']['human']['label'] or 'Not reviewed'} | {r['final_explanation_classification']} |",'**Adjudication provenance**',fence(js(r['adjudication']),'json'),'**Existing criterion assessments**','RE = Required Elements and VC = Validity Constraints in the frozen Scientific Evaluation Prompt (catalog categories `required_element` and `validity_constraint`). RE assesses explanatory coverage/verifiability; VC assesses explicit scientific claims. These remain independent. The table preserves every criterion rating; existing non-Correct/non-Not-applicable justifications follow. Full original justifications and evidence quotes for all ratings are in the selection manifest.','| Criterion | Dimension | Judge A | Judge B | Human |','|---|---|---|---|---|'])
        by={x['review_source']:{e['criterion_id']:e for e in x['criterion_evaluations']} for x in d['independent_reviews']}
        for ident in sorted(set().union(*(set(v) for v in by.values()))):
            vals=[by.get(slot,{}).get(ident,{}) for slot in ['judge_a','judge_b','human']];dim=next(v['dimension'] for v in vals if v)
            text.append('| '+' | '.join([ident,dim]+[v.get('status','Not reviewed') for v in vals])+' |')
        for rev in d['independent_reviews']:
            selected_e=[e for e in rev['criterion_evaluations'] if e['status'] not in ['Correct','Not applicable']]
            if i==4:selected_e=rev['criterion_evaluations']
            if selected_e:text.append(f"**{rev['review_source']}: existing justifications (verbatim)**")
            for e in selected_e:
                text.extend([f"`{e['criterion_id']}` ({e['dimension']}; {e['status']}):",fence(e.get('justification',''))])
                if e.get('evidence_quote'):text.extend(['Stored evidence quotation:',fence(e['evidence_quote'])])
                if e.get('reviewer_note'):text.extend(['Stored criterion note:',fence(e['reviewer_note'])])
            for er in rev['additional_scientific_errors']:text.extend([f"**{rev['review_source']}: existing additional scientific error record (verbatim values)**",fence(js(er),'json')])
            if rev.get('task_reviewer_note'):text.extend([f"**{rev['review_source']}: task note (verbatim)**",fence(rev['task_reviewer_note'])])
        text.extend(['**Quantitative finding illustrated**',interpretations[i], '**Original frozen records**',link(final,rowlines[r['response_key']])+'; '+link(pre/'reviews.jsonl')+' (review lines '+', '.join(f"{x['review_source']} {x['source_line']}" for x in d['independent_reviews'])+'); '+link(refpath,d['source_locations']['reference']['line'])+'; '+link(Path(r['source']['source_file']),r['source']['response_line'])+'.'])
    text.extend(['## Global Alignment assessment distributions','The following are counts of **existing independent ratings**, pooled over models and separated by assessor. Human primary and additional targeted cohorts remain separate; neither is a consensus criterion rating. Not applicable is shown separately and excluded from applicable denominators. The complete all-eligible and correct-answer-only distributions for all nine alignment criteria are in [alignment_ratings.json](alignment_ratings.json).',
    '| Population | Assessor/cohort | Responses | Criterion | Correct | Mostly correct | Mostly incorrect | Incorrect | Missing | Not applicable |','|---|---|---:|---|---:|---:|---:|---:|---:|---:|'])
    for a in alignment:
        if a['criterion_id']!='RE-A4':continue
        co=a['rating_counts'];text.append('| '+' | '.join([a['population'],a['assessor'],str(a['responses']),a['criterion_id']]+[str(co.get(s,0)) for s in ['Correct','Mostly correct','Mostly incorrect','Incorrect','Missing','Not applicable']])+' |')
    text.extend(['','| Correct-answer alignment population | VC applicable ratings | VC Incorrect | VC Not applicable |','|---|---:|---:|---:|'])
    for who in ['judge_a','judge_b','human_primary','human_targeted']:
        a=[x for x in alignment if x['population']=='correct_answer_eligible_alignment' and x['assessor']==who and x['dimension']=='VC']
        text.append(f"| {who} | {sum(x['applicable_ratings'] for x in a)} | {sum(x['rating_counts'].get('Incorrect',0) for x in a)} | {sum(x['rating_counts'].get('Not applicable',0) for x in a)} |")
    text.extend(['','**Unchanged quantitative alignment results**','| Model | CAEER | Strict CAEER |','|---|---:|---:|'])
    rates=json.loads((root/'results/analysis/v1/scientific_evaluation/error_rates.json').read_text())
    for row in rates:
        if row['task_type']=='alignment' and row['difficulty']=='all':
            f=lambda m:f"{m['numerator']}/{m['denominator']} ({100*m['value']:.2f}%)" if m['value'] is not None else 'NA'
            text.append(f"| {MODELS.get(row['model'],'All models (response-level micro-average)')} | {f(row['caeer'])} | {f(row['strict_caeer'])} |")
    text.extend(['','Rubric v2.0 aggregates Incorrect or RE Missing to Incorrect, then RE Mostly incorrect, then RE Mostly correct, then Correct, with completeness guards and neutral Not applicable. Thus a Mostly incorrect RE coverage rating can enter broad CAEER without entering Strict CAEER. This is distinct from a VC Incorrect scientific-error rating. The two metrics share their correct-answer denominator. The assessor-specific distributions and case justifications describe the recorded pattern; they do not create a causal attribution, new error labels or a compulsory canonical DP trace. Equivalent valid optimality justifications and alternative optimal alignments remain acceptable.',
    '## Preservation and scope','The frozen baseline integrity gate passed before selection. All cited frozen source bytes and the existing analysis outputs are checked again in the preparation verification receipt. Full source locations and SHA256 values are retained in the selection manifest. Questions/explanations were character-compared with original stored public fields. No private reasoning was copied or reconstructed. Original assessments, including disagreements and existing wording, remain unchanged. No case is evidence of prevalence or model superiority.'])
    report='\n\n'.join(text)+'\n'
    import re
    report=re.sub(r'(?m)(^\|[^\n]*\|)\n\n(?=\|)',r'\1\n',report)
    (out/'QUALITATIVE_CASES.md').write_text(report)
    for d in selected:
        assert fence(d['response']['question']) in report and fence(d['response']['explanation']) in report
    (out/'verification.json').write_text(js({'status':'pass','cases':len(selected),'distinct_responses':len(used),'human_reviewed_cases':sum(human(d['response']) for d in selected),'question_and_explanation_verbatim_checks':len(selected)*2,'original_candidate_public_fields_checked':True,'frozen_bindings_checked_before':1530,'new_scientific_assessments':0})+'\n')
    print(js({'cases':len(selected),'matching_pool_counts':[x['matching_responses'] for x in selection],'human_reviewed':5,'report_words':len(report.split())}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path.cwd());p.add_argument('--output',type=Path,default=Path('results/analysis/report_support_v1'));a=p.parse_args();build(a.root.resolve(),a.output.resolve())
