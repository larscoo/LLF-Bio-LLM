"""Approved selection and blinded category-level workload planning only.

Reads authenticated aggregate results, never individual responses or mappings.
No scientific performance metrics or automatic reviewer decisions.
"""
from itertools import combinations
from pathlib import Path

from dataset_pipeline import rubric_v20 as rubric
from . import judge_review_runtime as rt

ROOT=Path(__file__).resolve().parents[1]
CONFIG=Path(__file__).with_name('human_study.v1.json')


def workload(config=CONFIG):
    config=rt.read_json(config)
    if config['initial_sample_percent']!=10 or config['disagreement_scope']!=['ordinal'] or not config['include_all_mandatory_manual_cases'] or config['secondary_overlap_enabled']:
        raise ValueError('Approved ordinal/mandatory/predefined-sample policy changed')
    source=config['workload_source']
    path=ROOT/source['path']
    if rt.digest(path)!=source['sha256']:
        raise ValueError('Authenticated aggregate workload changed')
    document=rt.read_json(path)
    scenario=next(r for r in document['scenarios'] if r['policy']==['ordinal'])
    rows={t:len(c['criteria']) for t,c in rubric.load_catalog()['catalogs'].items()}
    for key,expected in [('with_10_percent','initial'),('with_15_percent','extended'),('incremental_to_15','incremental')]:
        actual=scenario[key];count=config['expected_workload'][expected]
        if actual['responses']!=count['unique_responses'] or actual['criterion_rows']!=count['criterion_rows'] or sum(actual['by_task_category'][t]*rows[t] for t in rows)!=actual['criterion_rows']:
            raise ValueError('Approved workload counts differ')
    if document['groups']['sample_10']['responses']!=38 or document['groups']['sample_15']['responses']!=57:
        raise ValueError('Predefined validation population changed')
    def allocation(categories):
        one=set(categories);two=set(rows)-one
        result={'reviewer_1_categories':sorted(one),'reviewer_2_categories':sorted(two)}
        for label,key in [('initial','with_10_percent'),('extended','with_15_percent')]:
            counts=scenario[key]['by_task_category']
            result[label]={name:{'responses':sum(counts[t] for t in group),'criterion_rows':sum(counts[t]*rows[t] for t in group)} for name,group in [('Reviewer 1',one),('Reviewer 2',two)]}
            result[label+'_response_gap']=abs(result[label]['Reviewer 1']['responses']-result[label]['Reviewer 2']['responses'])
            result[label+'_criterion_gap']=abs(result[label]['Reviewer 1']['criterion_rows']-result[label]['Reviewer 2']['criterion_rows'])
        return result
    proposed=allocation(config['reviewers']['proposed_categories']['Reviewer 1'])
    categories=tuple(rows)
    options=[allocation((categories[0],*extra)) for n in range(len(categories)-1) for extra in combinations(categories[1:],n)]
    score=lambda a:(a['initial_criterion_gap']+a['extended_criterion_gap'],a['initial_response_gap']+a['extended_response_gap'])
    alternatives=[]
    for key in [score,lambda a:(a['initial_response_gap']+a['extended_response_gap'],*score(a)),lambda a:(max(a['initial_criterion_gap'],a['extended_criterion_gap']),*score(a))]:
        best=min(options,key=key)
        if best not in alternatives and best!=proposed:alternatives.append(best)
    return {'counts_only':True,'policy':['ordinal'],'mandatory_cases_included':True,'reviewer_allocation_finalized':False,
            'criterion_rows_by_task':rows,'approved_scenario':scenario,'provisional_allocation':proposed,
            'alternatives':alternatives,'whole_category_partitions_compared':len(options),
            'interpretation':'Response and criterion-row balance are workload proxies, not measured time; no allocation or identity is approved automatically.'}


def require_final_assignments(config=CONFIG):
    document=rt.read_json(config)
    if not document['reviewers']['final_assignments_approved'] or not document['reviewers']['final_names_by_category']:
        raise ValueError('Explicit researcher approval of final named category assignments is pending')
    names=document['reviewers']['final_names_by_category']
    if set(names)!=set(rubric.TASKS) or any(not isinstance(v,str) or not v.strip() for v in names.values()):
        raise ValueError('Exactly seven approved named category assignments required')
    return names
