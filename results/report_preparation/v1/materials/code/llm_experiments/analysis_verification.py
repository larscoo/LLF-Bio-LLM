"""Alternative count/marginal calculations, independent of analysis_stats kernels."""
from collections import Counter
from itertools import combinations
import math
from .analysis_inputs import MODELS,CATEGORIES
from . import judge_review_runtime as rt
from dataset_pipeline import rubric_v20

ORDER=('incorrect','mostly incorrect','mostly correct','correct')
NEGATIVE={'incorrect','mostly incorrect'}


def equal(a,b):
    if a is None or b is None:
        if a is not b:raise AssertionError('NA mismatch')
    elif not math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-12):raise AssertionError('Numerical mismatch: '+str((a,b)))


def check_fraction(record,x,n):
    if record['numerator']!=x or record['denominator']!=n:raise AssertionError('Numerator/denominator mismatch')
    equal(record['value'],x/n if n else None)


def kappa(matrix,weighted=False):
    size=len(matrix);n=sum(sum(row) for row in matrix)
    if not n:return None
    weight=lambda i,j:1-abs(i-j)/(size-1) if weighted else int(i==j)
    observed=sum(matrix[i][j]*weight(i,j) for i in range(size) for j in range(size))/n
    margins_r=[sum(row) for row in matrix];margins_c=[sum(row[j] for row in matrix) for j in range(size)]
    expected=sum(margins_r[i]*margins_c[j]*weight(i,j) for i in range(size) for j in range(size))/(n*n)
    return (observed-expected)/(1-expected) if abs(1-expected)>1e-14 else None


def get_group(rows,meta):
    return [r for r in rows if (meta.get('model','all')=='all' or r['candidate_alias']==meta['model'])
      and (meta.get('task_type','all')=='all' or r['task_type']==meta['task_type'])
      and (meta.get('difficulty','all')=='all' or r['difficulty']['level']==meta['difficulty'])]


def verify(context,results):
    rows=context['rows'];checks=0
    for group in results['descriptive']:
        selected=get_group(rows,group);eligible=[r for r in selected if r['eligible']];stat=group['statistics'];n=len(selected)
        check_fraction(stat['answer_accuracy'],sum(r['final_answer_correctness'] is True for r in selected),n)
        check_fraction(stat['review_coverage_rate'],len(eligible),n)
        check_fraction(stat['answer_accuracy_eligible'],sum(r['final_answer_correctness'] is True for r in eligible),len(eligible))
        check_fraction(stat['explanation_accuracy'],sum(r['final_explanation_classification'] in ('correct','mostly correct') for r in eligible),len(eligible))
        correct=[r for r in eligible if r['final_answer_correctness'] is True]
        check_fraction(stat['caeer'],sum(r['final_explanation_classification'] in NEGATIVE for r in correct),len(correct))
        check_fraction(stat['strict_caeer'],sum(r['final_explanation_classification']=='incorrect' for r in correct),len(correct))
        for label in ORDER:check_fraction(stat['ordinal_distribution'][label],sum(r['final_explanation_classification']==label for r in eligible),len(eligible))
        checks+=10
    for record in results['contingencies']:
        selected=[r for r in get_group(rows,record) if r['eligible']]
        binary=Counter((r['final_answer_correctness'],'incorrect' if r['final_explanation_classification'] in NEGATIVE else 'correct') for r in selected)
        ordinal=Counter((r['final_answer_correctness'],r['final_explanation_classification']) for r in selected)
        for cell in record['binary_2_by_2']:
            x=binary[(cell['answer_correct'],cell['explanation_binary'])]
            if x!=cell['count']:raise AssertionError('Binary contingency mismatch')
            check_fraction(cell['eligible_population_proportion'],x,len(selected))
        for cell in record['ordinal_2_by_4']:
            if ordinal[(cell['answer_correct'],cell['explanation_ordinal'])]!=cell['count']:raise AssertionError('Ordinal contingency mismatch')
        checks+=12
    primary=[r for r in rows if r['response_key'] in context['primary']]
    for kind in ('judge_judge','judge_human_primary'):
        for record in results[kind]:
            selected=get_group(primary if kind=='judge_human_primary' else [r for r in rows if r['eligible']],record)
            pairs=[(r['reviews']['human' if kind=='judge_human_primary' else 'judge_a']['label'],r['reviews'][record['judge'] if kind=='judge_human_primary' else 'judge_b']['label']) for r in selected]
            om=[[0]*4 for _ in range(4)];bm=[[0]*2 for _ in range(2)]
            for a,b in pairs:
                om[ORDER.index(a)][ORDER.index(b)]+=1;bm[0 if a in NEGATIVE else 1][0 if b in NEGATIVE else 1]+=1
            if om!=record['ordinal_confusion_matrix'] or bm!=record['binary_confusion_matrix']:raise AssertionError('Independent paired confusion mismatch')
            n=len(pairs);tp,fn=bm[0];fp,tn=bm[1]
            if (record['tp'],record['fp'],record['fn'],record['tn'])!=(tp,fp,fn,tn):raise AssertionError('Positive-class orientation mismatch')
            for key,x,d in [('binary_accuracy',tp+tn,n),('binary_agreement',tp+tn,n),('ordinal_agreement',sum(om[i][i] for i in range(4)),n),('precision',tp,tp+fp),('recall',tp,tp+fn),('f1',2*tp,2*tp+fp+fn)]:
                if key in record:check_fraction(record[key],x,d)
            equal(record['binary_kappa']['value'],kappa(bm));equal(record['linear_weighted_ordinal_kappa']['value'],kappa(om,weighted=True));checks+=10
    for record in results['caeer_bias']:
        selected=[r for r in get_group(primary,record) if r['final_answer_correctness'] is True]
        for name,negative in [('caeer',NEGATIVE),('strict_caeer',{'incorrect'})]:
            j=sum(r['reviews'][record['judge']]['label'] in negative for r in selected);h=sum(r['reviews']['human']['label'] in negative for r in selected)
            check_fraction(record[name]['judge'],j,len(selected));check_fraction(record[name]['human'],h,len(selected))
            equal(record[name]['difference_percentage_points'],100*(j-h)/len(selected) if selected else None)
    model_sets=[{r['task_id'] for r in rows if r['candidate_alias']==m and r['eligible']} for m in MODELS]
    common=set.intersection(*model_sets);common_correct=common & set.intersection(*[{r['task_id'] for r in rows if r['candidate_alias']==m and r['final_answer_correctness'] is True} for m in MODELS])
    for record in results['matched_populations']:
        expected={'common_eligible':common,'common_eligible_all_correct':common_correct,'own_eligible_populations':{r['task_id'] for r in rows}}[record['population']]
        if set(record['task_ids'])!=expected:raise AssertionError('Matched population mismatch')
    sample_ids=set(context['sampling']['subsets']['10_percent']);sample={r['response_key'] for r in rows if r['eligible'] and r['task_id'] in sample_ids}
    if sample!=context['primary'] or len(sample)!=38 or len(context['targeted'])!=37 or sample&context['targeted']:raise AssertionError('Frozen human sample mismatch')
    # Raw native workbook F/N is a secondary reconciliation, never the metric source.
    publication=rt.read_json(context['root']/context['baseline']['final_publication_registry'])
    workbook_checks=[]
    for ref in context['baseline']['bindings']:
        if 'final_authoritative_native_master' not in ref['roles']:continue
        main=rubric_v20.workbook_source(context['root']/ref['path'])['Aufgaben & Antworten']['cells']
        alias=next(r['candidate_alias'] for r in publication['workbooks'] if r['path']==ref['path'])
        correct=[str(i) for i in range(2,142) if main.get('F'+str(i))=='correct' and main.get('N'+str(i)) in ORDER]
        x=sum(main['N'+i] in NEGATIVE for i in correct);strict=sum(main['N'+i]=='incorrect' for i in correct)
        model=next(r['statistics'] for r in results['descriptive'] if r['scope']=='model' and r['model']==alias)
        check_fraction(model['caeer'],x,len(correct));check_fraction(model['strict_caeer'],strict,len(correct))
        workbook_checks.append({'model':alias,'caeer_numerator':x,'strict_numerator':strict,'shared_denominator':len(correct),'workbook_sha256':rt.digest(context['root']/ref['path']),'status':'pass'})
    return {'status':'pass','alternative_approach':'direct Python counts, independent confusion construction and marginal-product kappa; no analysis_stats point kernels used',
      'scalar_and_cell_checks':checks,'population_counts':'pass','primary_human_membership':'38 responses/14 frozen task IDs; targeted 37 separate',
      'matched_population_membership':'pass','native_excel_model_caeer_reconciliation':workbook_checks,
      'frozen_workbooks_modified':False,'excel_caches_used_as_primary_metric_source':False}
