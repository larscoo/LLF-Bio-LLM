"""Read-only, manifest-resolved input gate for approved SAP v1.0 analysis."""
from collections import Counter
from pathlib import Path
from . import judge_review_runtime as rt,review_consolidation as consolidation,review_adjudication as adjudication

BASELINE='results/reviews/consolidated/freeze_v1/dataset.v1.json'
SAP='docs/Statistical_Analysis_Plan.md'
APPROVED_SAP_SHA256='25d75305096076ecbe20838b491e05d996816835ad2e98dbb8dd6a528175b056'
MODELS={'candidate_01':'GPT-OSS-120B','candidate_02':'Qwen3.5-122B','candidate_03':'Qwen3.5-9B'}
CATEGORIES={'transkription':'Transcription','hamming':'Hamming distance','translation':'Translation','motivsuche':'Motif search',
            'alignment':'Global alignment','phylo_distanz':'Phylogenetic distance','phylo_verwandtschaft':'Phylogenetic relatedness'}


def verify_bindings(root,document):
    root=Path(root)
    for ref in document['bindings']:
        path=root/ref['path']
        if not path.resolve().is_relative_to(root.resolve()) or not path.is_file() or rt.digest(path)!=ref['sha256']:
            raise ValueError('Frozen input checksum mismatch: '+ref['path'])
    return len(document['bindings'])


def human_cohorts(rows,primary_task_ids,reviewed_keys):
    primary={r['response_key'] for r in rows if r['eligible'] and r['task_id'] in primary_task_ids}
    if not primary.issubset(reviewed_keys):raise ValueError('Frozen primary sample lacks human assessments')
    targeted=set(reviewed_keys)-primary
    if any(not r['targeted_human_member'] for r in rows if r['response_key'] in targeted):raise ValueError('Additional human assessment lacks targeted selection')
    return primary,targeted


def load(root,*,validate_sources=True):
    root=Path(root)
    if rt.digest(root/SAP)!=APPROVED_SAP_SHA256:raise ValueError('SAP differs from the approved v1.0 specification; an amended plan requires a new analysis version')
    baseline=rt.read_json(root/BASELINE)
    sha=rt.digest(root/BASELINE)
    if (root/BASELINE).with_suffix('.sha256').read_text().split()[0]!=sha:raise ValueError('Frozen baseline detached checksum mismatch')
    checked=verify_bindings(root,baseline);bound={r['path']:r for r in baseline['bindings']}
    resolved={}
    def path(name):
        if name not in bound:raise ValueError('Input not authorized by frozen manifest: '+name)
        resolved[name]=bound[name]['sha256'];return root/name
    pre=path(baseline['independent_export_authority']).parent
    final=path(baseline['adjudicated_export_authority']).parent
    rows=rt.jsonl(path(str((final/'responses.jsonl').relative_to(root))))
    independent=rt.jsonl(path(str((pre/'responses.jsonl').relative_to(root))))
    reviews=rt.jsonl(path(str((pre/'reviews.jsonl').relative_to(root))))
    criteria=rt.jsonl(path(str((pre/'criteria.jsonl').relative_to(root))))
    sampling=rt.read_json(path('results/reviews/rubric_v2_standalone_v1_1/private/human_validation_sampling.json'))
    human=rt.read_json(path('results/reviews/private/human/human_review_manifest.json'))
    primary_task_ids=set(sampling['subsets']['10_percent']);optional=set(sampling['subsets']['15_percent'])
    if len(primary_task_ids)!=14 or not primary_task_ids<optional or len(optional)!=21 or human['sample_percent']!=10:raise ValueError('Frozen human sampling configuration mismatch')
    if len(rows)!=420 or len({r['response_key'] for r in rows})!=420 or len({(r['candidate_alias'],r['task_id']) for r in rows})!=420:raise ValueError('Original response identity coverage mismatch')
    if {r['candidate_alias'] for r in rows}!=set(MODELS) or {r['task_type'] for r in rows}!=set(CATEGORIES):raise ValueError('Model/category population mismatch')
    tasks={}
    for r in rows:
        if not r['attempted']:raise ValueError('Unexpected unattempted response')
        if r['task_id'] in tasks and tasks[r['task_id']]!=(r['task_type'],r['question']):raise ValueError('Original task/category/question join mismatch')
        tasks[r['task_id']]=(r['task_type'],r['question'])
        if r['extension_15_percent_active'] or r['incremental_15_percent_member']:raise ValueError('Unapproved 15% extension activated')
    if len(tasks)!=140 or Counter(x[0] for x in tasks.values())!={k:20 for k in CATEGORIES}:raise ValueError('140-task/seven-category population mismatch')
    if Counter(tasks[k][0] for k in primary_task_ids)!={k:2 for k in CATEGORIES}:raise ValueError('Primary task sample not two per category')
    original={r['response_key']:r for r in independent};final_by_key={r['response_key']:r for r in rows};reviewmap={}
    for review in reviews:
        key=(review['response_key'],review['review_source'])
        if key in reviewmap:raise ValueError('Duplicate independent review')
        reviewmap[key]=review
    if len(reviews)!=779 or Counter(r['review_source'] for r in reviews)!={'judge_a':352,'judge_b':352,'human':75}:raise ValueError('Independent review coverage mismatch')
    if len(criteria)!=5122 or len({(r['response_key'],r['review_source'],r['assessment']['criterion_id']) for r in criteria})!=5122 or Counter(r['review_source'] for r in criteria)!={'judge_a':2290,'judge_b':2290,'human':542}:raise ValueError('Independent criterion coverage mismatch')
    expected={'candidate_01':140,'candidate_02':133,'candidate_03':79};sources=Counter();primary=set();targeted=set()
    for r in rows:
        key=r['response_key'];old=original[key]
        if rt.value_hash(old)!=r['pre_adjudication_response_sha256']:raise ValueError('Independent baseline hash mismatch')
        for field,value in old.items():
            if field not in ('adjudicated','adjudication_status') and r[field]!=value:raise ValueError('Independent response field changed')
        if r['eligible']:
            if type(r['final_answer_correctness']) is not bool:raise ValueError('Eligible response has unavailable answer correctness')
            for slot in ('judge_a','judge_b'):
                if (key,slot) not in reviewmap or r['reviews'][slot]['state']!='reviewed_complete':raise ValueError('Eligible response lacks valid complete independent judges')
            d=adjudication.decide(True,**r['adjudication']['independent_aggregation_inputs'])
            if d['requires_manual_adjudication'] or r['final_explanation_classification']!=d['final_explanation_classification']:raise ValueError('Invalid final adjudication')
        else:
            d=adjudication.decide(False)
            if r['final_explanation_classification'] is not None or r['final_binary_classification'] is not None:raise ValueError('Excluded response received final label')
        for field,value in d.items():
            if r['adjudication'][field]!=value:raise ValueError('Adjudication provenance mismatch')
        sources[d['adjudication_source']]+=1
        member=r['eligible'] and r['task_id'] in primary_task_ids
        if r['validation_10_percent_member']!=member:raise ValueError('Primary membership differs from frozen sample')
        if member:primary.add(key)
        if (key,'human') in reviewmap:
            if member:pass
            else:
                if not r['targeted_human_member']:raise ValueError('Additional human record lacks targeted membership')
                targeted.add(key)
    if {a:sum(r['eligible'] for r in rows if r['candidate_alias']==a) for a in MODELS}!=expected:raise ValueError('Model-specific eligibility mismatch')
    derived=human_cohorts(rows,primary_task_ids,{key for key,slot in reviewmap if slot=='human'})
    if derived!=(primary,targeted):raise ValueError('Primary/targeted partition mismatch')
    if len(primary)!=38 or len(targeted)!=37 or primary&targeted or sources!={'human_review':75,'judge_consensus':277,'ineligible_response':68}:raise ValueError('Human/adjudication population mismatch')
    if validate_sources:
        # The pre-adjudication loader checks historical active master paths.
        # Final publication is explicitly resolved by the current frozen source
        # resolver; reuse the unchanged six-import loader, not the old seal view.
        from . import human_review_v3,human_contract
        context=human_review_v3.load_main(root/'results/reviews/rubric_v2_standalone_v1_1',
            [root/('results/reviews/imports/'+slot) for slot in ('ja_01','ja_02','ja_03','jb_01','jb_02','jb_03')],
            execution_index=path('results/reports/main_exec_v2/execution.v2.json'))
        from dataset_pipeline import rubric_v20
        for rec in reviews:
            source=context['responses'][rec['response_key']];slot=rec['review_source']
            validator=human_contract.validate_review if slot=='human' else rt.validate_review
            checked_review=validator(rec['review'],source['candidate'],source['reference'],rubric_v20.load_catalog())
            if not checked_review['complete']:raise ValueError('Unexpected incomplete trusted assessment')
            if slot!='human' and rec['review']!=source['judges'][slot]:raise ValueError('Independent judge record differs from canonical accepted import')
            label=consolidation.aggregate(rec['review'])['label']
            if label!=final_by_key[rec['response_key']]['reviews'][slot]['label']:raise ValueError('Independent aggregation differs from canonical raw assessments')
    report={'status':'pass','frozen_bindings_checked':checked,'baseline_manifest_sha256':sha,'sap_sha256':rt.digest(root/SAP),
        'original_task_ids':140,'categories':7,'models':3,'attempted_responses':420,'eligible':352,'excluded':68,
        'independent_judge_reviews':704,'judge_criteria':4580,'human_reviews':75,'human_criteria':542,
        'primary_human_validation':38,'primary_original_task_clusters':14,'additional_targeted_human':37,
        'human_derived_final':75,'judge_consensus_final':277,'final_classifications':352,'unresolved':0,
        'model_eligibility':expected,'primary_targeted_overlap_in_analysis':0,
        'underlying_targeted_flag_can_overlap_primary':True,'optional_15_percent_activated':False,
        'actual_trusted_validators_reused':validate_sources,'resolved_input_checksums':resolved,
        'answer_label_policy':'Retain True/False/null. Answer Accuracy is stored True / attempted, matching the frozen overall success policy; null labels are reported separately, never recoded to False.'}
    return {'root':root,'baseline':baseline,'rows':rows,'reviews':reviews,'criteria':criteria,'primary':primary,'targeted':targeted,
            'primary_task_ids':primary_task_ids,'sampling':sampling,'gate':report,'bound':bound}
