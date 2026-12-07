"""Deterministic SAP-defined analysis populations and result records."""
from collections import Counter
from itertools import combinations
import numpy as np
from .analysis_inputs import MODELS,CATEGORIES
from .analysis_stats import ORDINAL,ClusterBootstrap,proportion,fraction,caeer,paired_metrics,common_tasks
from dataset_pipeline import rubric_v20 as rubric


def prepared(context):
    rows=[]
    for source in context['rows']:
        row=dict(source)
        for slot in ('judge_a','judge_b','human'):row[slot+'_label']=row['reviews'][slot]['label']
        row['difficulty_level']=row['difficulty']['level'] if isinstance(row['difficulty'],dict) else row['difficulty']
        rows.append(row)
    return rows


def scope_groups(rows):
    yield {'scope':'overall','model':'all','task_type':'all','difficulty':'all'},rows
    for model in MODELS:yield {'scope':'model','model':model,'task_type':'all','difficulty':'all'},[r for r in rows if r['candidate_alias']==model]
    for task in CATEGORIES:
        yield {'scope':'category','model':'all','task_type':task,'difficulty':'all'},[r for r in rows if r['task_type']==task]
        for model in MODELS:yield {'scope':'model_category','model':model,'task_type':task,'difficulty':'all'},[r for r in rows if r['candidate_alias']==model and r['task_type']==task]
    for level in sorted({r['difficulty_level'] for r in rows}):
        yield {'scope':'difficulty','model':'all','task_type':'all','difficulty':level},[r for r in rows if r['difficulty_level']==level]
        for model in MODELS:yield {'scope':'model_difficulty','model':model,'task_type':'all','difficulty':level},[r for r in rows if r['candidate_alias']==model and r['difficulty_level']==level]


def metrics(rows,*,bootstrap,model_specific=False,label='final_explanation_classification'):
    method='wilson' if model_specific else 'bootstrap';eligible=[r for r in rows if r['eligible'] and r.get(label) in ORDINAL]
    def prop(group,num,den):return proportion(group,num,den,bootstrap=bootstrap,method=method)
    answer=[r['final_answer_correctness'] is True for r in rows]
    result={'attempted':len(rows),'eligible':len(eligible),'excluded':len(rows)-sum(r['eligible'] for r in rows),
      'answer_correctness_available':sum(type(r['final_answer_correctness']) is bool for r in rows),
      'answer_correctness_unavailable':sum(r['final_answer_correctness'] is None for r in rows),
      'answer_accuracy':prop(rows,answer,[True]*len(rows)),
      'review_coverage_rate':prop(rows,[r['eligible'] for r in rows],[True]*len(rows)),
      'answer_accuracy_eligible':prop(eligible,[r['final_answer_correctness'] is True for r in eligible],[True]*len(eligible)),
      'explanation_accuracy':prop(eligible,[rubric.binary_label(r[label])=='correct' for r in eligible],[True]*len(eligible)),
      'caeer':caeer(rows,label,bootstrap=bootstrap,method=method),'strict_caeer':caeer(rows,label,strict=True,bootstrap=bootstrap,method=method),
      'ordinal_distribution':{v:prop(eligible,[r[label]==v for r in eligible],[True]*len(eligible)) for v in ORDINAL},
      'denominator_note':'Answer Accuracy is stored correct/attempted, without recoding unavailable labels. Explanation outcomes condition on eligibility and a valid four-way classification.'}
    a,b=result['caeer'],result['strict_caeer'];mostly=sum(r['final_answer_correctness'] is True and r[label]=='mostly incorrect' for r in eligible)
    if a['denominator']!=b['denominator'] or b['numerator']>a['numerator'] or a['numerator']-b['numerator']!=mostly:raise AssertionError('CAEER invariants failed')
    return result


def contingency(rows):
    rows=[r for r in rows if r['eligible']];n=len(rows);binary=[];ordinal=[]
    for answer in (True,False):
        subset=[r for r in rows if r['final_answer_correctness'] is answer]
        for e in ('correct','incorrect'):
            x=sum(r['final_binary_classification']==e for r in subset)
            binary.append({'answer_correct':answer,'explanation_binary':e,'count':x,'eligible_population_proportion':fraction(x,n),'conditional_on_answer':fraction(x,len(subset))})
        for e in ORDINAL:
            x=sum(r['final_explanation_classification']==e for r in subset)
            ordinal.append({'answer_correct':answer,'explanation_ordinal':e,'count':x,'eligible_population_proportion':fraction(x,n),'conditional_on_answer':fraction(x,len(subset))})
    return {'eligible':n,'binary_2_by_2':binary,'ordinal_2_by_4':ordinal}


def paired_scope(rows,left,right,boot,model_specific):
    pairs=[(r[left],r[right]) for r in rows]
    return paired_metrics(rows,pairs,bootstrap=boot,model_specific=model_specific)


def signed_bias(rows,judge,boot):
    matched=[r for r in rows if r['final_answer_correctness'] is True];n=len(matched);result={}
    for strict,name in ((False,'caeer'),(True,'strict_caeer')):
        h=[r['human_label']=='incorrect' if strict else rubric.binary_label(r['human_label'])=='incorrect' for r in matched]
        j=[r[judge+'_label']=='incorrect' if strict else rubric.binary_label(r[judge+'_label'])=='incorrect' for r in matched]
        hb=boot.ratio(matched,h,[True]*n);jb=boot.ratio(matched,j,[True]*n)
        result[name]={'judge':fraction(sum(j),n),'human':fraction(sum(h),n),'matched_correct_answer_denominator':n,
          'difference_percentage_points':100*(sum(j)-sum(h))/n if n else None,'small_denominator':n<10,
          'difference_direction':'judge minus human; positive means more explanation errors identified by judge',
          **boot.interval((jb-hb)*100)}
    return result


def difference(rows,left,right,boot,metric,label=None):
    def indicator(model):
        den=[];num=[]
        for r in rows:
            selected=r['candidate_alias']==model
            if metric=='answer_accuracy':d=selected;x=d and r['final_answer_correctness'] is True
            elif metric=='review_coverage_rate':d=selected;x=d and r['eligible']
            elif metric=='explanation_accuracy':d=selected and r['eligible'];x=d and r['final_binary_classification']=='correct'
            elif metric.startswith('ordinal_'):d=selected and r['eligible'];x=d and r['final_explanation_classification']==label
            else:
                d=selected and r['eligible'] and r['final_answer_correctness'] is True
                x=d and (r['final_explanation_classification']=='incorrect' if metric=='strict_caeer' else r['final_binary_classification']=='incorrect')
            num.append(x);den.append(d)
        return num,den
    lx,ld=indicator(left);rx,rd=indicator(right);a=fraction(sum(lx),sum(ld));b=fraction(sum(rx),sum(rd))
    bootdiff=100*(boot.ratio(rows,lx,ld)-boot.ratio(rows,rx,rd))
    return {'left':left,'right':right,'metric':metric,'left_estimate':a,'right_estimate':b,
       'difference_percentage_points':100*(a['value']-b['value']) if a['value'] is not None and b['value'] is not None else None,
       'small_denominator':a['denominator']<10 or b['denominator']<10,**boot.interval(bootdiff)}


def criterion_summary(counts,dimension):
    total=sum(counts.values());applicable=total-counts.get('Not applicable',0)
    statuses=rubric.load_catalog()['statuses'][dimension]
    return {'total_assessments':total,'applicable':applicable,
        'not_applicable':fraction(counts.get('Not applicable',0),total),
        'applicable_rating_distribution':{status:fraction(counts.get(status,0),applicable) for status in statuses if status!='Not applicable'},
        'incorrect_among_applicable':fraction(counts.get('Incorrect',0),applicable),
        'missing_among_applicable':fraction(counts.get('Missing',0),applicable) if dimension=='RE' else None}


def calculate(context,replicates=10000,seed=42):
    rows=prepared(context);design=lambda selected:ClusterBootstrap(selected,replicates,seed)
    grouped=[];contingencies=[];exclusions=[]
    for meta,group in scope_groups(rows):
        boot=design(group);grouped.append({**meta,'pooling':'response_level_micro_average' if meta['model']=='all' else 'single_model','statistics':metrics(group,bootstrap=boot,model_specific=meta['model']!='all'),
             'task_clusters':boot.clusters,'stratum_cluster_counts':boot.strata})
        contingencies.append({**meta,**contingency(group)})
        excluded=[r for r in group if not r['eligible']]
        reason_counts=Counter(reason for r in excluded for reason in r['exclusion_reasons'])
        exclusions.append({**meta,'attempted':len(group),'excluded':len(excluded),'excluded_proportion':fraction(len(excluded),len(group)),
            'reason_counts':[{'reason':reason,'count':n,'proportion_of_excluded':fraction(n,len(excluded))} for reason,n in sorted(reason_counts.items())],
            'reason_note':'Frozen reasons can overlap; their proportions need not sum to one.',
            'answer_accuracy_excluded':fraction(sum(r['final_answer_correctness'] is True for r in excluded),len(excluded)),
            'unavailable_answer_labels_excluded':sum(r['final_answer_correctness'] is None for r in excluded)})
    eligible=[r for r in rows if r['eligible']];judge_judge=[]
    for model in ('all',*MODELS):
        group=[r for r in eligible if model=='all' or r['candidate_alias']==model];boot=design(group)
        agreement=paired_scope(group,'judge_a_label','judge_b_label',boot,model!='all')
        for key in ('precision','recall','f1','binary_accuracy'):agreement.pop(key)
        judge_judge.append({'model':model,'reference_description':'Original Judge A as comparison reference, not scientific ground truth',**agreement})
    # Category summaries are descriptive, as specified by the SAP.
    category_agreement=[]
    for task in CATEGORIES:
        group=[r for r in eligible if r['task_type']==task];pairs=[(r['judge_a_label'],r['judge_b_label']) for r in group]
        from .human_metrics import agreement
        a=agreement(pairs);b=agreement(pairs,binary=True)
        category_agreement.append({'task_type':task,'n':len(group),'ordinal_agreement':fraction(round(a['agreement']*len(group)),len(group)),
          'binary_agreement':fraction(round(b['agreement']*len(group)),len(group))})
    primary=[r for r in rows if r['response_key'] in context['primary']];targeted=[r for r in rows if r['response_key'] in context['targeted']]
    human_metrics=[];bias=[]
    for model in ('all',*MODELS):
        group=[r for r in primary if model=='all' or r['candidate_alias']==model];boot=design(group)
        for judge in ('judge_a','judge_b'):
            human_metrics.append({'model':model,'judge':judge,'population':'primary_10_percent_only','interpretation':'overall primary; model-specific supplementary; bootstrap exploratory',
               **paired_scope(group,'human_label',judge+'_label',boot,model!='all')})
            bias.append({'model':model,'judge':judge,'population':'primary_10_percent_correct_answers_only','task_clusters':boot.clusters,'bootstrap_exploratory':True,
                         **signed_bias(group,judge,boot)})
    review_by_key={(r['response_key'],r['review_source']):r['review'] for r in context['reviews']}
    targeted_summary=[];directions=[];additional_errors=[];manual_flags=[]
    for model in ('all',*MODELS):
        group=[r for r in targeted if model=='all' or r['candidate_alias']==model];n=len(group)
        events={'ordinal_judge_disagreement':lambda r:r['judge_a_label']!=r['judge_b_label'],
                'human_agrees_judge_a':lambda r:r['human_label']==r['judge_a_label'],
                'human_agrees_judge_b':lambda r:r['human_label']==r['judge_b_label'],
                'human_disagrees_both':lambda r:r['human_label'] not in (r['judge_a_label'],r['judge_b_label']),
                'human_agrees_both':lambda r:r['human_label']==r['judge_a_label']==r['judge_b_label']}
        events['mandatory_manual_review_case']=lambda r:any(any(c['manual_review'] for c in review_by_key[(r['response_key'],slot)]['criterion_evaluations']) or bool(review_by_key[(r['response_key'],slot)]['additional_scientific_errors']) for slot in ('judge_a','judge_b','human'))
        events['additional_scientific_error_case']=lambda r:any(review_by_key[(r['response_key'],slot)]['additional_scientific_errors'] for slot in ('judge_a','judge_b','human'))
        targeted_summary.append({'model':model,'n':n,'events':{key:fraction(sum(f(r) for r in group),n) for key,f in events.items()},
             'interpretation':'Selectively sampled additional targeted cases; not representative validity estimates.'})
        for judge in ('judge_a','judge_b'):
            for delta in range(-3,4):
                count=sum(ORDINAL.index(r['human_label'])-ORDINAL.index(r[judge+'_label'])==delta for r in group)
                directions.append({'model':model,'judge':judge,'human_minus_judge_ordinal_steps':delta,'absolute_magnitude':abs(delta),'proportion':fraction(count,n)})
    for rec in context['reviews']:
        key=rec['response_key'];population='primary_10_percent' if key in context['primary'] else 'additional_targeted' if key in context['targeted'] else 'not_human_selected'
        raw=rec['review'];flagged=any(c['manual_review'] for c in raw['criterion_evaluations']) or bool(raw['additional_scientific_errors'])
        manual_flags.append({'response_key':key,'task_id':rec['task_id'],'model':rec['candidate_alias'],'task_type':rec['task_type'],
           'review_source':rec['review_source'],'human_population':population,'manual_review_flag':flagged,
           'criterion_manual_flags':sum(c['manual_review'] for c in raw['criterion_evaluations']),'additional_scientific_errors':len(raw['additional_scientific_errors'])})
        for error in raw['additional_scientific_errors']:
            additional_errors.append({'task_id':rec['task_id'],'model':rec['candidate_alias'],'task_type':rec['task_type'],'review_source':rec['review_source'],
                  'human_population':population,'description':error['description'],'independent_verification':error['independent_verification'],'original_manual_flag':error['manual_review']})
    criterion_groups={}
    for rec in context['criteria']:
        slot=rec['review_source'];population='all_eligible' if slot!='human' else 'primary_10_percent' if rec['response_key'] in context['primary'] else 'additional_targeted'
        item=rec['assessment'];dimension=item['dimension']
        keys={(slot,population,m,t,cid,dimension) for m in ('all',rec['candidate_alias']) for t in ('all',rec['task_type']) for cid in ('all',item['criterion_id'])}
        for key in keys:criterion_groups.setdefault(key,Counter())[item['status']]+=1
    criterion_stats=[]
    for key,counts in sorted(criterion_groups.items()):
        slot,population,model,task,cid,dim=key
        criterion_stats.append({'review_source':slot,'population':population,'model':model,'task_type':task,'criterion_id':cid,'dimension':dim,
          **criterion_summary(counts,dim)})
    memberships=[];common=common_tasks(rows);common_correct=common_tasks(rows,all_correct=True)
    tasks={r['task_id']:r['task_type'] for r in rows}
    for task in sorted(tasks):memberships.append({'task_id':task,'task_type':tasks[task],'common_eligible':task in common,'common_eligible_all_correct':task in common_correct,'primary_human_task':task in context['primary_task_ids']})
    matched=[];comparisons=[]
    for population,ids in [('own_eligible_populations',set(tasks)),('common_eligible',common),('common_eligible_all_correct',common_correct)]:
        cohort=[r for r in rows if r['task_id'] in ids];boot=design(cohort)
        matched.append({'population':population,'task_ids':sorted(ids),'task_clusters':len(ids),'category_composition':dict(Counter(tasks[k] for k in ids)),
          'model_metrics':{m:metrics([r for r in cohort if r['candidate_alias']==m],bootstrap=boot,model_specific=True) for m in MODELS}})
        for a,b in combinations(MODELS,2):
            for name in ('answer_accuracy','review_coverage_rate','explanation_accuracy','caeer','strict_caeer'):
                comparisons.append({'population':population,**difference(cohort,a,b,boot,name)})
            for label in ORDINAL:comparisons.append({'population':population,**difference(cohort,a,b,boot,'ordinal_'+label.replace(' ','_'),label=label)})
    judge_sensitivity=[]
    for meta,group in scope_groups(rows):
        if meta['scope'] in ('difficulty','model_difficulty'):continue
        boot=design(group)
        for judge in ('judge_a','judge_b'):judge_sensitivity.append({**meta,'judge':judge,'statistics':metrics(group,bootstrap=boot,model_specific=meta['model']!='all',label=judge+'_label')})
    reviewer_categories=Counter((r['reviewer'],r['task_type'],'primary_10_percent' if r['response_key'] in context['primary'] else 'additional_targeted') for r in context['reviews'] if r['review_source']=='human')
    return {'descriptive':grouped,'contingencies':contingencies,'exclusions':exclusions,
        'judge_judge':judge_judge,'judge_judge_category':category_agreement,'judge_human_primary':human_metrics,'caeer_bias':bias,
        'targeted_summary':targeted_summary,'targeted_directions':directions,'manual_review_flags':manual_flags,'additional_errors':additional_errors,
        'criteria':criterion_stats,'matched_populations':matched,'matched_membership':memberships,'model_differences':comparisons,'judge_sensitivity':judge_sensitivity,
        'human_reviewer_category_counts':[{'reviewer':k[0],'task_type':k[1],'population':k[2],'count':v} for k,v in sorted(reviewer_categories.items())],
        'bootstrap_configuration':{'replicates':replicates,'seed':seed,'unit':'original_task_id','stratification':'bioinformatics_task_category','percentile_method':'linear','valid_replicate_threshold':.95,'independent_response_bootstrap':False,'population_fixed_before_resampling':True,
        'seed_policy':'Each analysis-cohort design resets default_rng to seed 42; statistics within the design reuse the same paired cluster weights.'}}
