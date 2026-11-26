"""Preparation-only, blinded Rubric v2.0 criterion review; no model/API calls.

Methodology and criteria are loaded from the workbook-derived catalog. Candidate
identity, answer correctness and other reviews never enter a judge request.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from datetime import datetime, timezone

from dataset_pipeline import rubric_v20 as rubric
from .schema import strict_json

PROMPT_VERSION = 'rubric-v2.0-judge-preparation-1.1'
PROMPT_FILE = Path(__file__).with_name('prompts') / 'rubric_v2_0_judge.txt'
# Judge-facing evaluation rules only. The full catalog retains every source row;
# provenance, run-specific pilot wording and metric instructions are not review inputs.
JUDGE_METHODOLOGY_CELLS = {f'Methodik!B{i}' for i in range(4, 24)} | {
    'Methodik!B25', 'Methodik!B27', 'Methodik!B29'}
EVALUATION_FIELDS = ('criterion_id', 'status', 'justification', 'evidence_quote', 'checked', 'reviewer_note')
OUTPUT_FIELDS = ('rubric_version', 'task_type', 'task_id', 'criterion_evaluations')
# This list describes the existing deterministic dataset evidence schema, not a
# second rubric. Unknown source fields are excluded rather than sent to judges.
REFERENCE_FIELDS = {
    'transkription': ('basenschritte','orientierte_dna','rna','rna_richtung','umgekehrt','verwendete_dna_richtung'),
    'hamming': ('abweichungen','distanz','positionen'),
    'translation': ('codons','ignorierter_codonrest','protein','rest_nach_stopp','stopp_position','uebersprungenes_praefix'),
    'motivsuche': ('fenster','positionen'),
    'alignment': ('alignment_1','alignment_2','alignment_spalten','bewertung','dp_matrix','score','traceback'),
    'phylo_distanz': ('distance','nodes','root'),
    'phylo_verwandtschaft': ('nodes','relationship','root'),
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def sha256(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def statuses(dimension):
    return rubric.load_catalog()['statuses'][dimension]


def output_schema(task_type, task_id, applicability_map):
    """Task-specific JSON Schema; semantic checks also run in validate_output."""
    variants=[]
    for c in rubric.task_criteria(task_type):
        permitted=list(statuses(c['dimension'])) if applicability_map[c['id']] else ['Not applicable']
        if applicability_map[c['id']] and c['dimension']=='RE':
            permitted.remove('Not applicable')
        properties={'criterion_id':{'const':c['id']},'status':{'enum':permitted},
            'justification':{'type':'string','minLength':1,'pattern':'\\S'},
            'evidence_quote':{'type':'string'},'checked':{'const':'ja'},'reviewer_note':{'type':'string'}}
        variants.append({'type':'object','additionalProperties':False,'required':list(EVALUATION_FIELDS),'properties':properties})
    return {'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object',
        'additionalProperties':False,'required':list(OUTPUT_FIELDS),'properties':{
            'rubric_version':{'const':rubric.VERSION},'task_type':{'const':task_type},'task_id':{'const':task_id},
            'criterion_evaluations':{'type':'array','minItems':len(variants),'maxItems':len(variants),
                'items':{'oneOf':variants}}}}


def prepare_input(task, candidate, reference_record=None):
    """Build a payload from an allowlist, never serialize a whole response record.

    reference_record must be a verified dataset record with identical task input;
    its historical rubric binding is preserved, not relabelled or copied as v2.
    Template ambiguities are recorded in internal readiness metadata. This function
    prepares artifacts only; it does not authorize live calibration/evaluation.
    """
    if candidate.get('task_id')!=task['id']:raise ValueError('Candidate/task identity mismatch.')
    if not isinstance(candidate.get('explanation'),str):
        raise ValueError('A stored public explanation is required; no private reasoning fallback.')
    kind=task['task_type'];criteria=rubric.task_criteria(kind)
    features=(task.get('difficulty') or {}).get('features')
    if not isinstance(features,dict):raise ValueError('Task instance features are required for applicability.')
    applicable=rubric.applicability(kind,features)
    reference=None
    if reference_record is not None:
        if any(reference_record.get(k)!=task.get(k) for k in ('id','task_type','input','question')) or reference_record.get('difficulty',{}).get('features')!=features:
            raise ValueError('Reference record does not match the exact task.')
        raw=reference_record['rubric']['reference_evidence']
        if not isinstance(raw,dict):raise ValueError('Invalid reference evidence.')
        reference={'reference_answer':deepcopy(reference_record['gold_answer']),
            'solver_evidence':{k:deepcopy(raw[k]) for k in REFERENCE_FIELDS[kind] if k in raw},
            'policy':'Deterministic dataset solver evidence; no criterion evaluations. A representative alignment is not the only accepted optimum.'}
    catalog=rubric.load_catalog()
    payload={'rubric_version':rubric.VERSION,'task':{'task_id':task['id'],'task_type':kind,
            'question':task['question'],'parameters':deepcopy(task['input'])},
        'candidate':{'answer':deepcopy(candidate.get('answer')),'explanation':candidate['explanation']},
        'methodology':[deepcopy(row) for row in catalog['methodology'] if row['source_cell'] in JUDGE_METHODOLOGY_CELLS],
        'status_definitions':[deepcopy(row) for row in catalog['methodology'] if row['topic'].startswith(('RE ', 'VC ')) or row['topic']=='Not applicable'],
        'review_worksheet_columns':deepcopy(catalog['workbook_columns']['Kriterienbewertung A']),
        'allowed_statuses':deepcopy(catalog['statuses']),
        'criteria':[{**deepcopy(c),'applicable_to_task':applicable[c['id']]} for c in criteria],
        'verified_reference_information':reference,
        'output_schema':output_schema(kind,task['id'],applicable)}
    # Canonical serialization catches non-finite values and makes identical jobs
    # byte-identical regardless of candidate/judge metadata dictionary ordering.
    canonical(payload)
    return payload


def build_messages(payload):
    return [{'role':'system','content':PROMPT_FILE.read_text(encoding='utf-8')},
            {'role':'user','content':canonical(payload)}]


def validate_output(raw, payload, forbidden_identity_terms=()):
    """Reject missing/duplicate/unknown criteria, bad statuses, and false quotes.

    Returns criterion decisions plus the SAME deterministic aggregator used for
    human reviews. Never permits an independently generated overall judge label.
    """
    value=strict_json(raw) if isinstance(raw,str) else deepcopy(raw)
    if not isinstance(value,dict) or set(value)!=set(OUTPUT_FIELDS):raise ValueError('Unexpected/missing output fields.')
    task=payload['task']
    if (value['rubric_version'],value['task_type'],value['task_id'])!=(rubric.VERSION,task['task_type'],task['task_id']):
        raise ValueError('Wrong task identity or rubric version.')
    criteria={c['id']:c for c in payload['criteria']};items=value['criterion_evaluations']
    if not isinstance(items,list) or len(items)!=len(criteria):raise ValueError('Exactly one evaluation per criterion required.')
    seen=set();decisions={};explanation=payload['candidate']['explanation']
    identity_pattern=re.compile(r'\b(?:as an? (?:AI|language model)|I am an? (?:AI|language model)|LLM judge|OpenAI|Anthropic)\b',re.I)
    for item in items:
        if not isinstance(item,dict) or set(item)!=set(EVALUATION_FIELDS):raise ValueError('Unexpected/missing evaluation fields.')
        ident=item['criterion_id']
        if not isinstance(ident,str) or ident not in criteria or ident in seen:raise ValueError('Unknown/duplicate criterion ID.')
        seen.add(ident);c=criteria[ident];status=item['status']
        if not isinstance(status,str) or status not in statuses(c['dimension']):raise ValueError('Invalid status for criterion dimension.')
        if not c['applicable_to_task'] and status!='Not applicable':raise ValueError('Inapplicable task criterion must be Not applicable.')
        # VC Not applicable also covers absent independently verifiable claims,
        # even when the task-level condition is always. Missing coverage belongs to RE.
        if c['dimension']=='RE' and c['applicable_to_task'] and status=='Not applicable':
            raise ValueError('Applicable Required Explanation cannot be dismissed as Not applicable.')
        for k in ('justification','evidence_quote','reviewer_note'):
            if not isinstance(item[k],str):raise ValueError('Evaluation text fields must be strings.')
        if not item['justification'].strip():raise ValueError('Justification is required for every decision.')
        if item['checked']!='ja':raise ValueError('Incomplete review: checked must be ja for a validated evaluation.')
        quote=item['evidence_quote']
        if quote and quote not in explanation:raise ValueError('Evidence quote is absent from the public explanation.')
        if status=='Incorrect' and not quote.strip():raise ValueError('Incorrect requires an explicit quoted explanation claim.')
        text=' '.join(item[k] for k in ('justification','reviewer_note'))
        if identity_pattern.search(text) or any(term and term.casefold() in text.casefold() for term in forbidden_identity_terms):
            raise ValueError('Reviewer identity/self-reference must not appear in blinded evaluation.')
        decisions[ident]=status
    if seen!=criteria.keys():raise ValueError('Criterion set mismatch.')
    applicability_map={c['id']:c['applicable_to_task'] for c in payload['criteria']}
    return {'evaluation':value,'aggregation':rubric.aggregate(decisions,task['task_type'],applicability_map)}


def worksheet_rows(validated):
    """Map reviewed decisions to existing columns A:K, no LLM-only fields."""
    value=validated['evaluation'];criteria={c['id']:c for c in rubric.task_criteria(value['task_type'])}
    byid={v['criterion_id']:v for v in value['criterion_evaluations']}
    return [[value['task_type'],value['task_id'],c['id'],c['dimension'],c['description'],c['applicability'],
        byid[c['id']]['status'],byid[c['id']]['justification'],byid[c['id']]['evidence_quote'],
        byid[c['id']]['checked'],byid[c['id']]['reviewer_note']] for c in criteria.values()]


def prepare_independent_jobs(task, candidate, configurations, reference_record=None):
    """At least two independent anonymous slots, one identical review request.

    Returned metadata is INTERNAL and must not be sent as part of model messages
    or imported into blinded reviewer sheets. No execution/API code is included.
    """
    if len(configurations)<2:raise ValueError('Prepare at least two independent reviewer configurations.')
    slots=[c.get('reviewer_slot') for c in configurations]
    if any(not isinstance(s,str) or not s.strip() for s in slots) or len(set(slots))!=len(slots):
        raise ValueError('Distinct internal reviewer slots required.')
    payload=prepare_input(task,candidate,reference_record);messages=build_messages(payload)
    schema=payload['output_schema'];request={'messages':messages,'response_schema':schema}
    catalog=rubric.load_catalog()
    jobs=[]
    for config in configurations:
        metadata={'reviewer_configuration':deepcopy(config),'task_id':task['id'],
            'rubric_version':rubric.VERSION,'prompt_version':PROMPT_VERSION,
            'prompt_sha256':sha256(messages[0]['content']),'request_sha256':sha256(canonical(request)),
            'rubric_catalog_sha256':sha256(canonical(catalog)),
            'rubric_template_sha256':catalog['source']['sha256'],
            'methodology_source_cells':[row['source_cell'] for row in payload['methodology']],
            'reference_information_sha256':sha256(canonical(payload['verified_reference_information'])),
            'created_at':datetime.now(timezone.utc).isoformat(),'preparation_only':True,
            'methodology_ready':not bool(catalog.get('ambiguities')),
            'judge_configuration_ready':all(bool(config.get(k)) for k in ('model','model_version','backend')),
            'live_evaluation_ready':not bool(catalog.get('ambiguities')) and all(bool(config.get(k)) for k in ('model','model_version','backend')),
            'unresolved_template_ambiguities':deepcopy(catalog.get('ambiguities',[])),
            'inference_performed':False,
            'candidate_provenance':{'model':candidate.get('model'),
                'original_inference_rubric_version':candidate.get('rubric_version'),
                'original_prompt_version':candidate.get('prompt_version'),
                'original_prompt_sha256':candidate.get('prompt_sha256')}}
        jobs.append({'request':deepcopy(request),'internal_metadata':metadata})
    return jobs


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--dataset',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True,help='New preparation directory; never overwrites existing artifacts.')
    parser.add_argument('--judge-configurations',type=Path,default=Path(__file__).with_name('judge_configurations.v2.0.json'))
    args=parser.parse_args()
    from .selection import load_dataset
    load_dataset(args.dataset)  # Validate original dataset hashes before evidence use.
    references={r['id']:r for r in (strict_json(line) for line in (args.dataset/'dataset.jsonl').read_text().splitlines())}
    selected=strict_json((args.run/'selected_tasks.json').read_text())['tasks']
    responses=[strict_json(s) for s in (args.run/'responses.jsonl').read_text().splitlines() if s.strip()]
    byid={r['task_id']:r for r in responses}
    if len(byid)!=len(responses) or len({r['id'] for r in selected})!=len(selected) or set(byid)!={r['id'] for r in selected}:
        raise ValueError('Duplicate, missing or unexpected task/response identifiers.')
    configuration_document=strict_json(args.judge_configurations.read_text())
    if configuration_document.get('rubric_version',rubric.VERSION)!=rubric.VERSION or configuration_document.get('prompt_version',PROMPT_VERSION)!=PROMPT_VERSION:
        raise ValueError('Judge configuration rubric/prompt version does not match the active preparation contract.')
    configurations=configuration_document['reviewers']
    jobs=[];unavailable=[]
    for task in selected:
        response=byid[task['id']]
        if response.get('status')!='completed' or not isinstance(response.get('explanation'),str):
            unavailable.append({'task_id':task['id'],'reason':'No complete, separated public explanation; no reasoning fallback.'})
            continue
        prepared=prepare_independent_jobs(task,response,configurations,references[task['id']])
        for job in prepared:
            job['internal_metadata']['source_run']={
                'directory':str(args.run.resolve()),
                'responses_sha256':hashlib.sha256((args.run/'responses.jsonl').read_bytes()).hexdigest(),
                'selected_tasks_sha256':hashlib.sha256((args.run/'selected_tasks.json').read_bytes()).hexdigest(),
                'configuration_sha256':hashlib.sha256((args.run/'config.json').read_bytes()).hexdigest(),
                'verified_reference_dataset':str(args.dataset.resolve()),
                'reference_dataset_manifest_sha256':hashlib.sha256((args.dataset/'manifest.json').read_bytes()).hexdigest()}
        jobs.extend(prepared)
    args.output.mkdir(parents=True,exist_ok=False)
    for slot in [c['reviewer_slot'] for c in configurations]:
        pairs=[j for j in jobs if j['internal_metadata']['reviewer_configuration']['reviewer_slot']==slot]
        # Use index-only filenames; user-configured reviewer/model identifiers are
        # not used as paths or included in the blinded request files.
        index=[c['reviewer_slot'] for c in configurations].index(slot)+1
        (args.output/f'reviewer_{index}.requests.jsonl').write_text(''.join(canonical(j['request'])+'\n' for j in pairs),encoding='utf-8')
        (args.output/f'reviewer_{index}.internal_metadata.jsonl').write_text(''.join(canonical(j['internal_metadata'])+'\n' for j in pairs),encoding='utf-8')
    (args.output/'unavailable.json').write_text(json.dumps(unavailable,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'prepared_review_requests':len(jobs),'unavailable_explanations':len(unavailable),'inference_performed':False}))


# Final standalone experiments use the authoritative Scientific Evaluation Prompt
# and the extended portable contract. The preparation CLI above is retained as a
# historical draft workflow, rather than silently changing old request artifacts.
from .judge_review_runtime import output_schema as standalone_output_schema
from .judge_review_runtime import validate_review as validate_standalone_output


if __name__=='__main__':main()
