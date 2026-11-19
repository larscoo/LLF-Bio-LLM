"""Offline evaluation adapter; never dispatches inference or edits historical files."""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
from llm_experiments.run import read_json,write_json,digest
from llm_experiments.schema import strict_json,parse_response
from dataset_pipeline.rubrics import new_assessment,load_catalog,validate_assessment,overall_classification
spec=importlib.util.spec_from_file_location('retrospective_error_analysis',ROOT/'experiments/error_analysis/analyze.py')
retro=importlib.util.module_from_spec(spec);spec.loader.exec_module(retro)
NAMES=('thinking_off','thinking_on_default')


def records(path):
    return [strict_json(s) for s in Path(path).read_text().splitlines()]


def balanced_object(text):
    """One leading complete object, respecting JSON strings; never executes text."""
    start=len(text)-len(text.lstrip())
    if start==len(text) or text[start]!='{':return None
    depth=0;quoted=False;escaped=False
    for i in range(start,len(text)):
        c=text[i]
        if quoted:
            if escaped:escaped=False
            elif c=='\\':escaped=True
            elif c=='"':quoted=False
        elif c=='"':quoted=True
        elif c=='{':depth+=1
        elif c=='}':
            depth-=1
            if depth==0:return text[start:i+1],text[i+1:],start,i+1
    return None


def recover_envelope(raw,kind):
    """Narrow, explicit final-answer recovery independent of required formatting.

    Accept a single complete JSON object, optionally in one code fence, possibly
    followed by public explanation prose. Multiple objects/blocks stay ambiguous.
    Flat task answer objects are recovered without inventing missing explanations.
    Returned virtual envelopes are in-memory validation representations only.
    """
    original=parse_response(raw,kind)
    if original['response_schema_valid']:return raw,None
    body=raw;fenced=False
    import re
    if raw.lstrip().startswith('```'):
        match=re.match(r'^\s*```(?:json)?\s*\n([\s\S]*?)\n```([\s\S]*)$',raw)
        if not match or '```' in match[1]+match[2]:return raw,None
        body=match[1]+match[2];fenced=True
    found=balanced_object(body)
    if not found:return raw,None
    object_text,tail,start,end=found
    # Another candidate object/code block is ambiguous; do not guess which is final.
    if any(x in tail for x in ('{','}','```')):return raw,None
    try:candidate=strict_json(object_text)
    except ValueError:
        # Reuse the existing safe distance-expression recovery for a flat object.
        synthetic='{"answer":'+object_text+',"explanation":'+json.dumps(tail.strip())+'}'
        answer,explanation,arithmetic=retro.recover_expression(synthetic,kind)
        if answer is None:return raw,None
        return json.dumps({'answer':answer,'explanation':explanation}),{
            'method':'explicit_flat_numeric_expression','expression':arithmetic['expression'],
            'value':arithmetic['value'],'original_output_modified':False,'public_explanation_source':'text_after_answer_object',
            'original_json_syntax_valid':original['json_valid'],'original_parse_errors':original['errors']}
    fields=set(retro.response_schema(kind)['properties']['answer']['properties'])
    if isinstance(candidate,dict) and set(candidate) in (fields,fields|{'explanation'}):
        answer={k:candidate[k] for k in fields}
        ex=candidate.get('explanation','')
        if not isinstance(ex,str):return raw,None
        if tail.strip():ex=(ex+'\n\n'+tail.strip()).strip()
        normalized={'answer':answer,'explanation':ex}
        method='flat_task_answer_with_public_prose' if tail.strip() else 'flat_task_answer_object'
    elif (kind in ('hamming','phylo_distanz') and isinstance(candidate,dict)
          and set(candidate)=={'answer','explanation'}
          and type(candidate['answer']) in (int,float) and isinstance(candidate['explanation'],str)):
        # A single numeric task answer is explicit; do not replace it with a
        # different number appearing in the explanation (e.g. answer 59 vs sum 26).
        normalized={'answer':{'distanz':candidate['answer']},'explanation':candidate['explanation']}
        if tail.strip():normalized['explanation']+='\n\n'+tail.strip()
        method='explicit_scalar_distance_answer'
    elif isinstance(candidate,dict) and set(candidate)=={'answer','explanation'} and isinstance(candidate['explanation'],str):
        normalized=deepcopy(candidate)
        if tail.strip():normalized['explanation']+='\n\n'+tail.strip()
        method='single_json_envelope_with_external_prose' if tail.strip() else 'single_json_code_fence'
        if not fenced and not tail.strip():return raw,None  # Existing classifier handles ordinary schema failures.
    else:return raw,None
    virtual=json.dumps(normalized,ensure_ascii=False)
    if not parse_response(virtual,kind)['answer_schema_valid']:return raw,None
    return virtual,{'method':method,'enclosing_code_fence':fenced,'original_output_modified':False,
        'original_json_syntax_valid':original['json_valid'],'original_parse_errors':original['errors'],
        'public_explanation_source':'explicit_field_and_or_text_after_answer_object' if normalized['explanation'] else 'absent',
        'explanation_invented':False,'answer_object_span_in_unfenced_message':[start,end]}


def classify_response(directory,row,old,configuration,line,observations=None):
    original=old.get('raw_response') or ''
    virtual,recovery=recover_envelope(original,row['task_type'])
    incomplete=old.get('status')=='output_truncated' or (old.get('backend_diagnostics') or {}).get('finish_reason')=='length' or not original.strip()
    if incomplete:virtual,recovery=original,None
    record=deepcopy(old);record['raw_response']=virtual
    run_id='qwen3_5_9b_pilot/'+directory.name
    attempt={'run':run_id,'row':row,'record':record,'attempt':1,'role':'original','active':True,
             'config':configuration,'source':retro.source(directory/'responses.jsonl',line),'aliases':[]}
    # The historical classifier hardcodes its old runs/ question location. This
    # narrow read-only adapter redirects that one lookup to the new run snapshot;
    # no historical module or scientific validation logic is modified.
    old_source=retro.source
    historical_lookup=ROOT/'experiments/runs'/run_id/'selected_tasks.json'
    def source_adapter(path,*args,**kwargs):
        return old_source(directory/'selected_tasks.json' if Path(path)==historical_lookup else path,*args,**kwargs)
    obs=observations or {}
    original_key=hashlib.sha256(original.encode()).hexdigest()
    mapped={hashlib.sha256(virtual.encode()).hexdigest():obs.get(original_key,[])}
    with patch.object(retro,'source',new=source_adapter):
        result=retro.classify(attempt,mapped)
    result['model_size']='9B'
    if recovery:
        result['raw_final_message']=original
        result['answer_recovery']=recovery
        result['json_syntax_valid']=recovery['original_json_syntax_valid']
        result['generic_response_schema_valid']=False
        result['format_validity']='Schema violation' if recovery['original_json_syntax_valid'] else 'Invalid JSON'
        result['completion_status']='Invalid format'
        retro.add(result,'OUTPUT_FORMAT_ERROR',result['format_validity'],
            'The original final message fails the outer response contract. Only the explicit unambiguous answer/public prose is recovered in memory; source output is unchanged.',
            'final_message',recovery)
    if not incomplete and not (result.get('user_facing_explanation') or '').strip():
        required=[c for c in load_catalog()['catalogs'][row['task_type']]['criteria'] if c['category']=='required_element']
        retro.add(result,'INCOMPLETE_EXPLANATION','No user-facing scientific explanation accompanies the explicit final answer.',
            'The entire public explanation is absent. This observation is independent of scientific answer correctness; sufficiency remains pending human annotation.',
            'final_message',{'required_element_ids':[c['id'] for c in required]},True,
            {'version':'1.1','criterion_ids':[c['id'] for c in required],
             'catalog':'dataset_pipeline/rubrics.v1.1.json','catalog_sha256':digest(ROOT/'dataset_pipeline/rubrics.v1.1.json')})
    retro.check_classification(result,read_json(ROOT/'experiments/error_analysis/classification_schema.json'))
    return result


def metrics(directory,old,r,index):
    usage=old.get('usage') or {};reported=usage.get('reasoning_tokens')
    if type(reported) is not int:reported=usage.get('reasoning_output_tokens')
    if type(reported) is not int:reported=None
    output=usage.get('output_tokens');diagnostics=old.get('backend_diagnostics') or {}
    truncated=old.get('status')=='output_truncated'
    timeout=any(e.get('category')=='timeout' for e in old.get('errors',[]))
    final=bool((old.get('raw_response') or '').strip()) and not truncated
    instance=(old.get('api_response') or {}).get('model_instance_id')
    post=HERE/'runtime_models_after.json'
    observed_context=None
    if post.exists():
        observed_context=next((i['config']['context_length'] for model in read_json(post)['models']
            if model['key']==old['model'] for i in model.get('loaded_instances',[]) if i['id']==instance),None)
    return {'experiment_id':'qwen3_5_9b_pilot','configuration_id':directory.name,'model_identifier':old['model'],
        'task_id':old['task_id'],'task_category':old['task_type'],'attempt_number':1,'timestamp':old['timestamp'],
        'generation_duration_seconds':old['response_seconds'],'time_to_first_token_seconds':usage.get('time_to_first_token_seconds'),
        'prompt_tokens':usage.get('input_tokens'),'total_output_tokens':output,
        'reported_reasoning_tokens':reported,'estimated_reasoning_tokens':None,
        'reasoning_token_count_source':'native stats.reasoning_output_tokens' if reported is not None else 'unavailable; no reliable count estimated',
        'final_answer_tokens':None,'final_answer_tokens_source':'not separately reported; total minus reasoning is not presented as a direct final count',
        'tokens_per_second':usage.get('tokens_per_second'),'tokens_per_second_source':'native API reported',
        'finish_reason':diagnostics.get('finish_reason'),'finish_reason_availability':'not returned' if diagnostics.get('finish_reason') is None else 'reported',
        'output_limit_reached':truncated,'truncation_evidence':diagnostics.get('truncation_basis'),
        'request_timed_out':timeout,'api_request_completed':old['request_completed'],
        'generation_completed':old['request_completed'] and not truncated and old['status']!='ambiguous_reasoning_output',
        'complete_final_message':final,'partial_public_message_present':truncated and bool((old.get('raw_response') or '').strip()),'complete_final_answer_present':final and r['observed_final_answer'] is not None,
        'format_validity':r['format_validity'],'answer_correctness':r['answer_correctness'],
        'scientifically_evaluable':r['answer_correctness'] in ('Correct','Incorrect'),
        'strict_success':r['answer_correctness']=='Correct' and r['format_validity']=='Valid',
        'completion_status':r['completion_status'],'requested_thinking':old['requested_thinking'],
        'effective_thinking':old.get('effective_thinking'),'thinking_verification':old.get('thinking_verification'),
        'reasoning_segment_present':bool((old.get('reasoning_content') or '').strip()),
        'reasoning_absence_verified':reported==0 and not (old.get('reasoning_content') or '').strip() and not diagnostics.get('reasoning_format_ambiguous',False),
        'requested_context_length':6144,'requested_max_output_tokens':4096,'timeout_seconds':300,
        'effective_context_length_echoed':None,'effective_output_limit_echoed':None,
        'model_instance_id':instance,'post_run_instance_context_length':observed_context,
        'post_run_context_source':{'path':str(post.relative_to(ROOT)),'sha256':digest(post)} if post.exists() else None,
        'model_artifact_manifest_sha256':digest(HERE/'model_artifact_manifest.json'),
        'original_response_source':{'path':str((directory/'responses.jsonl').relative_to(ROOT)),'line':index,'sha256':digest(directory/'responses.jsonl')}}


def rubric_record(full,r,directory):
    assessment=new_assessment(full)
    assessment['explanation']=r['user_facing_explanation'] or None
    assessment['material_uncertainty']=True
    assessment.update(overall_classification(assessment,full))
    assessment.update(experiment_id='qwen3_5_9b_pilot',configuration_id=directory.name,
        source_attempt_id=r['attempt_id'],source_response=r['source_record'],
        annotation_origin='unassessed human-review template; automated observations separate',
        human_validated=False,provisional_observations=r['evidence'],
        explanation_recovery=r['answer_recovery'],
        available_user_facing_explanation=bool((r['user_facing_explanation'] or '').strip()),
        available_partial_public_message_fragment=r['answer_correctness']=='Not complete' and bool(r['raw_final_message'].strip()),
        partial_public_message_fragment=r['raw_final_message'] if r['answer_correctness']=='Not complete' else None,
        fragment_policy='Incomplete public-channel text retained for human inspection; never substituted from private reasoning or treated as a completed explanation.')
    validate_assessment(assessment,full)
    return assessment


def write_jsonl(path,values):
    path.write_text(''.join(json.dumps(v,ensure_ascii=False,allow_nan=False)+'\n' for v in values))


def write_csv(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def summary(ms,assessments):
    n=len(ms)
    def measure(key,median=False):
        values=[m[key] for m in ms if type(m[key]) in (int,float)]
        return (statistics.median(values) if median else statistics.mean(values)) if values else None
    return {'total_tasks':n,'complete_final_answers':sum(m['complete_final_answer_present'] for m in ms),
        'completion_rate':sum(m['complete_final_answer_present'] for m in ms)/n if n else None,
        'complete_final_messages':sum(m['complete_final_message'] for m in ms),
        'scientifically_correct_answers':sum(m['answer_correctness']=='Correct' for m in ms),
        'scientific_accuracy':sum(m['answer_correctness']=='Correct' for m in ms)/n if n else None,
        'valid_format_responses':sum(m['format_validity']=='Valid' for m in ms),
        'strict_success_count':sum(m['strict_success'] for m in ms),'strict_success_rate':sum(m['strict_success'] for m in ms)/n if n else None,
        'mean_reasoning_tokens':measure('reported_reasoning_tokens'),'median_reasoning_tokens':measure('reported_reasoning_tokens',True),
        'reasoning_count_available_n':sum(m['reported_reasoning_tokens'] is not None for m in ms),
        'mean_generation_duration':measure('generation_duration_seconds'),'median_generation_duration':measure('generation_duration_seconds',True),
        'mean_output_tokens':measure('total_output_tokens'),
        'incorrect_explanations':None,'insufficient_explanations':None,'correct_explanations':None,
        'human_reviewed_explanations':0,'available_user_facing_explanations':sum(a['available_user_facing_explanation'] for a in assessments),
        'available_partial_public_message_fragments':sum(a['available_partial_public_message_fragment'] for a in assessments),
        'rubric_assessments_pending_review':len(assessments),'manual_review_required':len(assessments),
        'answer_status_counts':dict(Counter(m['answer_correctness'] for m in ms)),
        'format_status_counts':dict(Counter(m['format_validity'] for m in ms))}


def main():
    protected=read_json(HERE/'protected_source_hashes.json')
    assert all(digest(ROOT/p)==sha for p,sha in protected.items())
    full={r['id']:r for r in records(ROOT/'datasets/pilot_v3/dataset.jsonl')}
    catalog=load_catalog();counts=Counter(c['category'] for t in catalog['catalogs'].values() for c in t['criteria'])
    assert counts=={'required_element':21,'validity_constraint':25}
    obs=read_json(HERE/'explanation_observations.json') if (HERE/'explanation_observations.json').exists() else {}
    classifications=[];all_metrics=[];assessments=[];summaries={};review=[];criterion_materials=[]
    for name in NAMES:
        directory=HERE/name;cfg=read_json(directory/'config.json');rows=read_json(directory/'selected_tasks.json')['tasks']
        responses=records(directory/'responses.jsonl');byid={r['id']:r for r in rows};ms=[];local_assess=[]
        assert len(responses)==7 and len({r['task_id'] for r in responses})==7, 'Offline export requires the completed seven-attempt configuration.'
        for i,old in enumerate(responses,1):
            row=byid[old['task_id']];r=classify_response(directory,row,old,cfg,i,obs)
            classifications.append(r);m=metrics(directory,old,r,i);ms.append(m);all_metrics.append(m)
            assessment=rubric_record(full[row['id']],r,directory);assessments.append(assessment);local_assess.append(assessment)
            review.append({'configuration':name,'task_id':row['id'],'attempt_id':r['attempt_id'],'answer_correctness':r['answer_correctness'],
                'format_validity':r['format_validity'],'error_types':';'.join(r['error_types']),
                'rubric_review':'All applicable criteria await human decisions','diagnostic_review_required':r['manual_review_required'],
                'diagnostic_review_reasons':' | '.join(r['review_reasons']),
                'source_response':str((directory/'responses.jsonl').relative_to(ROOT))+':'+str(i),
                'public_explanation':assessment['explanation'] or '',
                'incomplete_public_message_fragment':assessment['partial_public_message_fragment'] or '',
                'evidence_observations':json.dumps(r['evidence'],ensure_ascii=False)})
            for c in catalog['catalogs'][row['task_type']]['criteria']:
                criterion_materials.append({'configuration':name,'task_id':row['id'],'criterion_id':c['id'],
                    'description':c['description'],'category':c['category'],
                    'applicable':full[row['id']]['rubric']['criteria_applicability'][c['id']],
                    'status':assessment['criterion_assessments'][c['id']]['status'],
                    'public_explanation':assessment['explanation'],
                    'reference_evidence':full[row['id']]['rubric']['reference_evidence'],
                    'input':row['input'],'evidence_paths':c['evidence_paths'],'human_validated':False})
        write_jsonl(directory/'metrics.jsonl',ms)
        summaries[name]=summary(ms,local_assess)
    assert len(classifications)==14 and len(criterion_materials)==92
    write_jsonl(HERE/'answer_evaluations.jsonl',[{'attempt_id':r['attempt_id'],'task_id':r['task_id'],'run_id':r['run_id'],
        'answer_correctness':r['answer_correctness'],'format_validity':r['format_validity'],
        'strict_success':r['answer_correctness']=='Correct' and r['format_validity']=='Valid',
        'reference_answer':r['reference_answer'],'observed_final_answer':r['observed_final_answer'],
        'answer_used_for_validation':r['answer_used_for_validation'],'answer_recovery':r['answer_recovery'],
        'deterministic_validation':r['scientific_validation'],'task_structure_issues':r['task_structure_issues']} for r in classifications])
    write_jsonl(HERE/'response_classifications.jsonl',classifications)
    write_jsonl(HERE/'rubric_v1_1_assessments.jsonl',assessments)
    write_jsonl(HERE/'rubric_review_materials.jsonl',criterion_materials)
    write_csv(HERE/'manual_review_queue.csv',review)
    comparison=[]
    for key in next(iter(summaries.values())):
        comparison.append({'metric':key,**{name:json.dumps(summaries[name][key],ensure_ascii=False) if isinstance(summaries[name][key],dict) else summaries[name][key] if summaries[name][key] is not None else 'Not available / pending human review' if 'explanation' in key else 'Not available' for name in NAMES}})
    write_csv(HERE/'configuration_comparison.csv',comparison)
    tasks=[]
    order=read_json(HERE/'thinking_off/selected_tasks.json')['tasks']
    for row in order:
        item={'task_id':row['id'],'task_category':row['task_type']}
        for name in NAMES:
            r=next(r for r in classifications if r['run_id'].endswith('/'+name) and r['task_id']==row['id'])
            m=next(m for m in all_metrics if m['configuration_id']==name and m['task_id']==row['id'])
            item.update({name+'_answer':r['answer_correctness'],name+'_format':r['format_validity'],
                name+'_explanation':'Unassessed: human review pending',name+'_errors':';'.join(r['error_types']),
                name+'_reported_reasoning_tokens':m['reported_reasoning_tokens'],name+'_seconds':m['generation_duration_seconds'],
                name+'_completion':m['completion_status']})
        tasks.append(item)
    write_csv(HERE/'task_comparison.csv',tasks)
    write_json(HERE/'evaluation_summary.json',summaries)
    write_json(HERE/'error_type_summary.json',{name:{code:sum(code in r['error_types'] for r in classifications if r['run_id'].endswith('/'+name)) for code in retro.CODES} for name in NAMES})
    print(json.dumps({'primary_records':len(classifications),'rubric_criterion_records':len(criterion_materials),'summaries':summaries},indent=2))


if __name__=='__main__':main()
