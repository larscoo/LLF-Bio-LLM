"""Offline retrospective analysis. No inference backend or network client is used.

Run from the repository root: python3 results/reports/error_analysis/analyze.py
All writes are restricted to this analysis directory.
"""
import ast
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from llm_experiments.paths import run_directory
from benchmark.evaluate import _reference, evaluate
from llm_experiments.schema import parse_response, strict_json, response_schema
from reference_solvers.alignment import check_alignment
from reference_solvers.translation import CODON_TABLE

RUN3 = 'qwen3_8b_run3_thinking'
CODES = ['CONCEPTUAL_ERROR','PROCEDURAL_ERROR','ARITHMETIC_ERROR','SEQUENCE_MANIPULATION_ERROR',
         'FINAL_ANSWER_INCONSISTENCY','SCIENTIFIC_CLAIM_ERROR','INCOMPLETE_EXPLANATION',
         'OUTPUT_FORMAT_ERROR','TASK_STRUCTURE_ERROR','GENERATION_FAILURE','UNDETERMINED']
ANSWERS = ['Correct','Incorrect','Not assessable','Not complete']
FORMATS = ['Valid','Invalid JSON','Schema violation','Not complete']


def read(path):
    return strict_json(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(name, data):
    path = HERE/name
    if path.parent.resolve() != HERE:
        raise ValueError('Analysis outputs must remain in results/reports/error_analysis/.')
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def lines(path):
    return [strict_json(s) for s in Path(path).read_text().splitlines()]


def fingerprint(record):
    raw = record.get('raw_api_body')
    if raw is None:
        raw = json.dumps([record.get('api_response'),record.get('raw_response')],sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def safe_number(expression):
    """Finite exact rational arithmetic; no eval, names, calls, powers or attributes."""
    if len(expression)>256:
        raise ValueError('Expression too long.')
    expression=expression.strip()
    tree=ast.parse(expression,mode='eval')
    if len(list(ast.walk(tree)))>40:
        raise ValueError('Expression too complex.')
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):
            return Fraction(ast.get_source_segment(expression,node))
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
            return visit(node.operand) * (-1 if isinstance(node.op,ast.USub) else 1)
        if isinstance(node,ast.BinOp) and isinstance(node.op,(ast.Add,ast.Sub,ast.Mult,ast.Div)):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add): return a+b
            if isinstance(node.op,ast.Sub): return a-b
            if isinstance(node.op,ast.Mult): return a*b
            return a/b
        raise ValueError('Unsupported arithmetic syntax.')
    try:
        result=visit(tree.body)
        value=int(result) if result.denominator==1 else float(result)
        if not math.isfinite(value): raise ValueError('Nonfinite value.')
        return value
    except (ZeroDivisionError,OverflowError) as exc:
        raise ValueError('Undefined/nonfinite arithmetic.') from exc


def recover_expression(raw,kind):
    """Recover only an explicit, unique distance expression inside answer.distanz.

    A temporary in-memory representation permits strict extraction of the envelope.
    It never changes the original format label, raw message, or any source file.
    """
    if kind!='phylo_distanz': return None,None,None
    pattern=r'^\s*\{\s*"answer"\s*:\s*\{\s*"distanz"\s*:\s*(?P<expr>[0-9.()+*/\- \t]+)\s*\}\s*,\s*"explanation"\s*:'
    match=re.match(pattern,raw)
    if not match: return None,None,None
    expr=match.group('expr').strip()
    try:
        value=safe_number(expr)
        surrogate=raw[:match.start('expr')]+json.dumps(value)+raw[match.end('expr'):]
        parsed=strict_json(surrogate)
        if set(parsed)!={'answer','explanation'} or not isinstance(parsed['explanation'],str):
            return None,None,None
        if parsed['answer']!={'distanz':value}: return None,None,None
        return parsed['answer'],parsed['explanation'],{'method':'explicit_answer_numeric_expression',
            'expression':expr,'value':value,'span':[match.start('expr'),match.end('expr')],
            'original_output_modified':False,'arithmetic_policy':'finite literals and +,-,*,/ only; exact rational calculation'}
    except (ValueError,TypeError,SyntaxError): return None,None,None


def structural_issues(kind,answer,data):
    if kind!='alignment' or not isinstance(answer,dict): return []
    a,b=answer.get('alignment_1'),answer.get('alignment_2')
    if not isinstance(a,str) or not isinstance(b,str): return []
    issues=[]
    if len(a)!=len(b): issues.append({'rule':'equal_alignment_lengths','observed':[len(a),len(b)],'expected':'equal lengths'})
    if any(c not in 'ACGT-' for c in a+b): issues.append({'rule':'alignment_alphabet','observed':[a,b],'expected':'ACGT and gaps only'})
    if a.replace('-','')!=data['dna_1'] or b.replace('-','')!=data['dna_2']:
        issues.append({'rule':'sequence_preservation','observed':[a.replace('-',''),b.replace('-','')],
                       'expected':[data['dna_1'],data['dna_2']]})
    if len(a)==len(b) and any(x==y=='-' for x,y in zip(a,b)):
        issues.append({'rule':'no_double_gap','observed':[a,b],'expected':'no gap-gap columns'})
    return issues


def reference(row):
    return _reference({'typ':row['task_type'],'eingabe':row['input']})


def evaluate_answer(row,answer):
    result=evaluate({'version':1,'aufgaben':[{'id':row['id'],'typ':row['task_type'],'eingabe':row['input']}]},
                    {'version':1,'laeufe':[{'id':'retrospective','modell':'stored-response',
                        'antworten':[{'aufgabe_id':row['id'],'antwort':answer}]}]})
    return result['laeufe'][0]['ergebnisse'][0]


def source(path,line=None,pointer=None):
    value={'path':str(path.relative_to(ROOT)),'sha256':sha(path)}
    if line is not None: value['line']=line
    if pointer is not None: value['json_pointer']=pointer
    return value


def inventory():
    # This is a fixed historical cohort, not an analysis of every future run.
    declared=read(HERE/'response_inventory.json')['canonical_attempts']
    cohort={row['attempt_id'].split('/')[0] for row in declared}
    attempts=[]
    for rid in sorted(cohort):
        directory=run_directory(rid,ROOT)
        if not (directory/'responses.jsonl').is_file(): continue
        cfg=read(directory/'config.json')
        selected=read(directory/'selected_tasks.json')['tasks'];byid={r['id']:r for r in selected}
        canonical=directory/'responses.jsonl'
        if rid==RUN3:
            canonical=directory/'retry_backup/before_budget_repair/responses.jsonl'
            cfg=read(canonical.parent/'config.json')
        for i,record in enumerate(lines(canonical),1):
            attempts.append({'run':rid,'record':record,'row':byid[record['task_id']],
                             'attempt':1,'role':'original','config':cfg,'source':source(canonical,i), 'aliases':[]})
        if rid==RUN3:
            for path in sorted((directory/'retry_attempts').rglob('response.json')):
                record=read(path);number=int(path.parent.name.split('_')[1])
                attempts.append({'run':rid,'record':record,'row':byid[record['task_id']],
                                 'attempt':number,'role':'retry','config':read(path.parent/'configuration.json'),
                                 'source':source(path),'aliases':[]})
    keymap={(a['run'],a['row']['id'],fingerprint(a['record'])):a for a in attempts}
    if len(keymap)!=len(attempts): raise ValueError('Canonical attempt fingerprint collision.')
    for rid in sorted(cohort):
        run=run_directory(rid,ROOT)
        if not (run/'responses.jsonl').exists(): continue
        for path in sorted(run.rglob('responses*.jsonl')):
            for i,record in enumerate(lines(path),1):
                key=(rid,record['task_id'],fingerprint(record))
                if key not in keymap: raise ValueError('Unaccounted stored response: '+str(path))
                a=keymap[key];ref=source(path,i)
                if ref!=a['source'] and ref not in a['aliases']:a['aliases'].append(ref)
        for record in lines(run/'responses.jsonl'):
            keymap[(rid,record['task_id'],fingerprint(record))]['active']=True
    for a in attempts:a.setdefault('active',False)
    return sorted(attempts,key=lambda a:(a['run'],a['row']['id'],a['attempt']))


def add(record,code,observation,justification,origin='final_explanation',proof=None,provisional=False,rubric=None):
    if code not in record['error_types']:record['error_types'].append(code)
    item={'error_type':code,'observation':observation,'source':origin,'justification':justification,
          'provisional':provisional}
    if proof is not None:item['deterministic_check']=proof
    if rubric is not None:item['rubric_basis']=rubric
    record['evidence'].append(item)
    if provisional:
        record['manual_review_required']=True
        record['classification_confidence']='Medium'
        record['review_reasons'].append(justification)


def classify(attempt,observations):
    old,row=attempt['record'],attempt['row'];kind=row['task_type'];cfg=attempt['config'];params=cfg['parameters']
    gold,facts=reference(row);raw=old.get('raw_response') or ''
    metadata=cfg.get('model_metadata') or {};fmt=metadata.get('file_metadata',{}).get('format','unknown')
    thinking=('requested OFF, uncontrolled reasoning observed' if attempt['run']=='20261015T083449Z-c36f197c'
              else 'ON bounded 2048' if params.get('reasoning_budget')==2048 else 'ON unbounded' if params['thinking']=='true' else 'OFF')
    r={'run_id':attempt['run'],'task_id':row['id'],'task_type':kind,
       'attempt_id':f"{attempt['run']}/{row['id']}/attempt_{attempt['attempt']}",
       'attempt_number':attempt['attempt'],'attempt_role':attempt['role'],'is_active_response':attempt['active'],
       'model_size':'14B' if '14b' in (old.get('model') or '').lower() else '8B',
       'model_variant':(metadata.get('file_metadata',{}).get('selected_variant') or metadata.get('model','unknown'))+' / '+str(metadata.get('quantization'))+' / '+fmt,
       'backend':params['backend']+'/'+params.get('lmstudio_api','openai'), 'thinking_configuration':thinking,
       'completion_status':'Complete','answer_correctness':'Not assessable','format_validity':'Not complete',
       'error_types':[],'evidence':[],'reference_answer':gold,'reference_evidence':facts,
       'observed_final_answer':None,'answer_used_for_validation':None,'answer_recovery':None,
       'raw_final_message':raw,'user_facing_explanation':None,'json_syntax_valid':False,
       'generic_response_schema_valid':False,'task_structure_issues':[],
       'classification_confidence':'High','manual_review_required':False,'review_reasons':[],
       'source_record':attempt['source'],'source_aliases':attempt['aliases'],
       'question_source':source(run_directory(attempt['run'],ROOT)/'selected_tasks.json'),
       'original_question':row['question'],'input':row['input'],'required_response_schema':response_schema(kind),
       'requested_parameters':params,'usage':old.get('usage'),'generation_diagnostics':{
          'legacy_status':old.get('status'),'finish_reason':(old.get('backend_diagnostics') or {}).get('finish_reason'),
          'reasoning_used_for_scientific_answer':False},'scientific_validation':None,
       'existing_assessment_conflicts':[],'explanation_rubric_assessment':'not_performed'}
    finish=r['generation_diagnostics']['finish_reason']
    if not raw.strip() or old.get('status')=='output_truncated' or finish=='length':
        r.update(completion_status='Incomplete',answer_correctness='Not complete',format_validity='Not complete')
        add(r,'GENERATION_FAILURE','No complete final answer exists in the separated final channel.',
            'No final answer is recovered from hidden reasoning. Truncation/empty final channel is a generation outcome, not a scientific error.',
            'generation_metadata',{'finish_reason':finish,'legacy_status':old.get('status'),'final_characters':len(raw),'usage':old.get('usage')})
        return r
    parsed=parse_response(raw,kind);r['json_syntax_valid']=parsed['json_valid'];r['generic_response_schema_valid']=parsed['response_schema_valid']
    candidate=parsed['parsed_response'];answer=None;explanation=None
    if parsed['json_valid']:
        r['format_validity']='Valid' if parsed['response_schema_valid'] else 'Schema violation'
        if isinstance(candidate,dict):
            answer=candidate.get('answer');explanation=candidate.get('explanation')
    else:
        r['format_validity']='Invalid JSON'
        answer,explanation,recovery=recover_expression(raw,kind);r['answer_recovery']=recovery
    r['observed_final_answer']=({'distanz':r['answer_recovery']['expression']} if r['answer_recovery'] and r['answer_recovery']['method']=='explicit_answer_numeric_expression' else answer);r['user_facing_explanation']=explanation
    normalized=dict(answer) if isinstance(answer,dict) else None
    if normalized is not None:
        for key,value in list(normalized.items()):
            numeric=(key=='distanz' and kind in ('hamming','phylo_distanz')) or (key=='score' and kind=='alignment')
            if numeric and isinstance(value,str) and re.fullmatch(r'[+-]?\d+(?:\.\d+)?',value.strip()):
                recovered=safe_number(value)
                if kind!='phylo_distanz' and type(recovered) is not int:continue
                normalized[key]=recovered
                r['answer_recovery']={'method':'explicit_unambiguous_numeric_string','field':key,'original':value,'value':recovered,'original_output_modified':False}
    r['answer_used_for_validation']=normalized
    issues=structural_issues(kind,answer,row['input']);r['task_structure_issues']=issues
    if issues and r['json_syntax_valid']:r['format_validity']='Schema violation'
    if r['format_validity']!='Valid':
        add(r,'OUTPUT_FORMAT_ERROR',r['format_validity'],
            'Original output is checked without repair against the original outer/task schemas and documented alignment structural constraints.',
            'final_message',{'parser_errors':parsed['errors'],'task_structure_issues':issues})
    if issues:
        add(r,'TASK_STRUCTURE_ERROR','Candidate alignment violates task-specific structural constraints.',
            'Structural failures are separate from JSON syntax; scientific evaluation does not invent missing alignment columns.',
            'final_answer',issues)
    if normalized is None:
        r['answer_correctness']='Not assessable';r['manual_review_required']=True;r['classification_confidence']='Low'
        r['review_reasons'].append('No unambiguous final answer can be recovered from the existing final message.')
        add(r,'UNDETERMINED','Scientific answer is ambiguous/unrecoverable.','No answer inferred from reasoning.','final_message')
    else:
        # A malformed answer schema may still hold an unambiguous numeric answer.
        # Otherwise avoid calling a missing/wrongly typed value a scientific error.
        answer_shape=parse_response(json.dumps({'answer':normalized,'explanation':'format-independent validation'}),kind)['answer_schema_valid']
        if not answer_shape:
            r['answer_correctness']='Not assessable';r['manual_review_required']=True;r['classification_confidence']='Low'
            r['review_reasons'].append('Answer field types/contents do not identify an unambiguous scientific answer.')
            add(r,'UNDETERMINED','No unambiguous schema-independent answer.','Scientific content cannot be reliably extracted.','final_answer')
        else:
            result=evaluate_answer(row,normalized);r['scientific_validation']=result
            r['answer_correctness']='Correct' if result['endantwort_korrekt'] else 'Incorrect'
    if isinstance(explanation,str):
        key=hashlib.sha256(raw.encode()).hexdigest()
        for item in observations.get(key,[]):
            span=item['observation']
            if span not in explanation:raise ValueError('Curated evidence span is absent from original explanation.')
            add(r,item['error_type'],span,item['justification'],origin=item.get('source','final_explanation'),proof=item.get('deterministic_check'),
                provisional=item.get('provisional',False),rubric=item.get('rubric_basis'))
    if r['answer_correctness']=='Incorrect' and not any(e['error_type'] not in ('OUTPUT_FORMAT_ERROR','TASK_STRUCTURE_ERROR') for e in r['evidence']):
        add(r,'UNDETERMINED','Final answer disagrees with the deterministic reference.',
            'The output mismatch alone does not identify a conceptual, procedural or arithmetic cause.','final_answer',{'expected':gold,'observed':normalized})
        r['manual_review_required']=True;r['classification_confidence']='Medium'
        r['review_reasons'].append('Underlying error mechanism cannot be determined reliably from the final answer alone.')
    r['completion_status']='Complete' if r['format_validity']=='Valid' else 'Invalid format'
    return r


def views(records):
    result=[]
    for run in sorted({r['run_id'] for r in records}):
        result.append((run+'/original',[r for r in records if r['run_id']==run and r['attempt_role']=='original']))
        if run==RUN3:
            result.append((run+'/repaired_active',[r for r in records if r['run_id']==run and r['is_active_response']]))
    for name,subset in result:
        if len({r['task_id'] for r in subset})!=len(subset):raise ValueError('Retries pooled in aggregate.')
    return result


def stats(records):
    return {'total_attempted_tasks':len(records),
        'complete_final_messages':sum(r['format_validity']!='Not complete' for r in records),
        'complete_responses':sum(r['completion_status']=='Complete' for r in records),
        'valid_json_responses':sum(r['json_syntax_valid'] for r in records),
        'valid_format_responses':sum(r['format_validity']=='Valid' for r in records),
        'scientifically_correct':sum(r['answer_correctness']=='Correct' for r in records),
        'scientifically_incorrect':sum(r['answer_correctness']=='Incorrect' for r in records),
        'not_assessable':sum(r['answer_correctness']=='Not assessable' for r in records),
        'not_complete':sum(r['answer_correctness']=='Not complete' for r in records),
        'strict_success':sum(r['answer_correctness']=='Correct' and r['format_validity']=='Valid' for r in records),
        'manual_review_required':sum(r['manual_review_required'] for r in records),
        **{'error_'+c:sum(c in r['error_types'] for r in records) for c in CODES}}


def csv_file(name,rows,fields=None):
    if not rows and not fields:raise ValueError('CSV requires declared fields.')
    with (HERE/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields or list(rows[0]));writer.writeheader();writer.writerows(rows)


def make_schema(example):
    def spec(value):
        if isinstance(value,bool):return {'type':'boolean'}
        if isinstance(value,str):return {'type':'string'}
        if type(value) is int:return {'type':'integer'}
        if isinstance(value,list):return {'type':'array'}
        if isinstance(value,dict):return {'type':'object'}
        return {'type':['object','null']}
    properties={k:spec(v) for k,v in example.items()}
    properties.update(answer_correctness={'enum':ANSWERS},format_validity={'enum':FORMATS},
        completion_status={'enum':['Complete','Incomplete','Invalid format']},
        attempt_role={'enum':['original','retry']},classification_confidence={'enum':['High','Medium','Low']},
        error_types={'type':'array','uniqueItems':True,'items':{'enum':CODES}},
        reference_answer={'type':'object'},observed_final_answer={'type':['object','null']},
        answer_used_for_validation={'type':['object','null']},answer_recovery={'type':['object','null']},
        user_facing_explanation={'type':['string','null']},usage={'type':['object','null']},
        scientific_validation={'type':['object','null']},
        evidence={'type':'array','items':{'type':'object','required':['error_type','observation','source','justification','provisional'],
            'properties':{'error_type':{'enum':CODES},'observation':{'type':'string'},'source':{'enum':[
                'final_explanation','final_answer','final_answer_vs_explanation','final_message','generation_metadata']},
                'justification':{'type':'string'},'provisional':{'type':'boolean'},
                'deterministic_check':{},'rubric_basis':{'type':'object'}},'additionalProperties':False}},
        source_record={'type':'object','required':['path','sha256'],'properties':{'path':{'type':'string'},
            'sha256':{'type':'string','pattern':'^[0-9a-f]{64}$'},'line':{'type':'integer'},'json_pointer':{'type':'string'}},'additionalProperties':False})
    return {'$schema':'https://json-schema.org/draft/2020-12/schema','title':'Retrospective Qwen bioinformatics response classification v1',
            'description':'No criterion scores/overall explanation labels; semantic interpretations may be provisional.',
            'type':'object','required':list(properties),'properties':properties,'additionalProperties':False}


def validate_schema(value,schema,path='$'):
    # Dependency-free validation for every keyword emitted by make_schema().
    if 'enum' in schema and value not in schema['enum']:raise ValueError(path+': invalid enumeration')
    if 'type' in schema:
        allowed=schema['type'] if isinstance(schema['type'],list) else [schema['type']]
        types={'object':isinstance(value,dict),'array':isinstance(value,list),'string':isinstance(value,str),
               'integer':type(value) is int,'boolean':type(value) is bool,'null':value is None}
        if not any(types[k] for k in allowed):raise ValueError(path+': invalid type')
    if isinstance(value,dict):
        if set(schema.get('required',[]))-value.keys():raise ValueError(path+': missing properties')
        if schema.get('additionalProperties') is False and value.keys()-schema.get('properties',{}).keys():raise ValueError(path+': additional properties')
        for key,child in value.items():
            if key in schema.get('properties',{}):validate_schema(child,schema['properties'][key],path+'.'+key)
    if isinstance(value,list):
        if schema.get('uniqueItems') and len({json.dumps(x,sort_keys=True) for x in value})!=len(value):raise ValueError(path+': duplicate items')
        for i,child in enumerate(value):validate_schema(child,schema.get('items',{}),path+f'[{i}]')
    if isinstance(value,str) and 'pattern' in schema and not re.search(schema['pattern'],value):raise ValueError(path+': pattern mismatch')


def check_classification(r,schema):
    validate_schema(r,schema)
    if set(r['error_types'])!={e['error_type'] for e in r['evidence']}:raise ValueError('Every label requires evidence.')
    if any(e['provisional'] for e in r['evidence']) and not r['manual_review_required']:raise ValueError('Provisional judgement requires adjudication.')
    if r['format_validity']=='Valid' and (not r['json_syntax_valid'] or not r['generic_response_schema_valid'] or r['task_structure_issues']):
        raise ValueError('Valid format contradicts structural evidence.')
    if r['answer_correctness']=='Not assessable' and not r['manual_review_required']:raise ValueError('Unassessable answer needs review.')
    if r['answer_correctness']=='Not complete' and r['error_types']!=['GENERATION_FAILURE']:
        raise ValueError('Do not diagnose hidden reasoning as a user-facing scientific answer.')


def assessment_inventory():
    files=[];substantive=[]
    for path in sorted(p for parent in (ROOT/'results/runs',ROOT/'results/archives/runs') for p in parent.rglob('*assess*.jsonl')):
        scored=[]
        for item in lines(path):
            scores={k:v['status'] for k,v in item.get('criterion_assessments',{}).items() if v.get('status') not in (None,'Not applicable')}
            if item.get('label') is not None or scores:
                scored.append({'task_id':item.get('task_id'),'label':item.get('label'),'criterion_scores':scores})
        files.append({'path':str(path.relative_to(ROOT)),'sha256':sha(path),'substantively_scored_records':scored})
        substantive.extend(scored)
    # Current stored JSONL templates have no substantive scores. Future scores
    # require explicit reconciliation; this script must not silently assume none.
    return {'files':files,'substantively_scored_records':substantive,
            'applicability_not_applicable_is_not_a_scored_judgement':True,
            'workbooks':'Preserved byte-for-byte; not parsed or adjudicated by this analysis. External spreadsheet decisions require manual comparison.'}


def aggregate(records):
    run_views=views(records)
    summary=[]
    for name,subset in run_views:
        summary.append({'cohort':'per_run_views_not_additive','group_dimension':'run_view','group_value':name,
                        'cohort_denominator':len(subset),**stats(subset)})
    for cohort in ('original_only','repaired_active'):
        primary=[r for r in records if (r['is_active_response'] if cohort=='repaired_active' and r['run_id']==RUN3 else r['attempt_role']=='original')]
        assert len(primary)==len({(r['run_id'],r['task_id']) for r in primary})
        summary.append({'cohort':cohort,'group_dimension':'overall','group_value':'all_runs',
                        'cohort_denominator':len(primary),**stats(primary)})
        for dimension in ('model_size','model_variant_backend','thinking_configuration','run_id','task_type','error_type'):
            buckets=defaultdict(list)
            for r in primary:
                keys=r['error_types'] if dimension=='error_type' else [r['model_variant']+' / '+r['backend']] if dimension=='model_variant_backend' else [r[dimension]]
                for key in keys:buckets[key].append(r)
            if dimension=='error_type':
                for code in CODES:buckets.setdefault(code,[])
            for key,subset in sorted(buckets.items()):
                summary.append({'cohort':cohort,'group_dimension':dimension,'group_value':key,
                                'cohort_denominator':len(primary),**stats(subset)})
    return run_views,summary


def report(records,run_views,summary,assessment):
    output=['# Retrospective error classification of existing Qwen3 bioinformatics pilots','',
        'No new model requests were made. All outputs are descriptive retrospective analyses stored separately from experiments, datasets and Rubric v1.1 assessments.','',
        '## Scope and provenance','',
        '40 unique bioinformatics attempts: Run 1 (7), Run 2 (7), Run 3 originals (7), Run 3 retries (5), 14B OFF (7), 14B bounded ON (7). Original attempts use canonical stored response records; repair mirrors, reviewed copies, revision snapshots and trace exports are aliases, not new observations. Each canonical attempt has a stable ID, source SHA256 and line/pointer, and active-response flag. Four arithmetic-only capability diagnostics are outside the bioinformatics pilot scope and are listed separately. The blocked 8B bounded screening contributed zero responses.','',
        '## Methodology and three variables','',
        '- **Answer Correctness:** Correct, Incorrect, Not assessable or Not complete. Deterministic solvers and the existing evaluator assess the explicit final answer, independently of output format. Alternative optimal alignments are accepted. No answer is inferred from hidden reasoning or substituted from the explanation.',
        '- **Format Validity:** Valid, Invalid JSON, Schema violation or Not complete. The original strict outer/task schema is checked without modifying the stored output. Alignment equal lengths, allowed symbols, sequence preservation and absence of gap-gap columns are additionally checked as task-specific structural constraints. Incorrect numeric scores are scientific errors, not schema errors.',
        '- **Error Type:** multi-label observable diagnostics using the requested vocabulary. Empty lists mean no observed error, not a comprehensive certificate of explanation quality. Error counts may exceed sample counts. UNDETERMINED records uncertainty rather than an invented cause.','',
        'An explicit arithmetic expression uniquely located in final answer.distanz is evaluated with a bounded, non-executable AST allowing finite numeric literals and +,-,*,/ only. The recovered value and source span are recorded while the original Invalid JSON label and raw output remain unchanged. Unambiguous numeric strings can similarly be evaluated independently of their Schema violation. Ambiguous/unrecoverable final answers require manual review; incomplete final channels remain Not complete.','',
        'Reference facts are independently recalculated with existing deterministic solvers and compared to stored gold answers. Codon lists are checked against the standard code and actual frame; motif windows against exact substrings and n−m+1; alignment structure and scores against the existing optimal-alignment validator; tree paths/MRCAs against the Newick solver. Final messages are taken from the stored separated final channel. Reasoning traces contribute only generation/separation provenance in this analysis, never a missing final answer or user-facing explanation.','',
        'All 27 nonempty final messages were inspected. Prose taxonomic interpretations and limited RE-A4 sufficiency observations are evidence-bound, **provisional**, and queued for human adjudication. The RE-A4 text is cited verbatim with the immutable rubric hash. No full criterion assessment or overall explanation-quality label is created, and a wrong demonstrated calculation is not by itself treated as a missing RE. The analysis is not an LLM-only correctness judgement: answer and explicit numeric/sequence findings carry deterministic validation; interpretive claims remain provisional.','',
        'Existing JSONL assessment files were inspected: no substantive criterion scores or overall labels were present; Not applicable applicability markers are not scores. Workbooks are preserved and not interpreted as machine-readable adjudications. No existing annotations were overwritten or silently reconciled.','',
        '## Run comparisons','',
        '| Run view | Tasks | Complete final messages | Contract complete / valid format | Scientific correct | Scientific incorrect | Not assessable | Not complete | Strict success |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for name,subset in run_views:
        t=stats(subset)
        output.append(f"| {name} | {t['total_attempted_tasks']} | {t['complete_final_messages']} | {t['valid_format_responses']} | {t['scientifically_correct']} | {t['scientifically_incorrect']} | {t['not_assessable']} | {t['not_complete']} | {t['strict_success']} |")
    output += ['', '**Strict success** means scientifically correct AND valid required output. Scientific correctness alone includes independently recoverable format defects. Contract completion in this retrospective table includes the requested alignment structural checks; complete final messages simply means the final channel is present and not truncated.', '',
        'The 14B alignment responses have valid JSON syntax but unequal row lengths (8 versus 9), so their retrospective Format Validity is Schema violation. The old screening parser accepted those string field types; its original completion counts are retained unchanged. This is an explicitly added analysis-only structural check, not a revision of historical screening results.', '',
        'Each run-view row has seven unique tasks. Run 3 original and repaired active rows overlap and must not be summed. classification_summary.csv supplies two alternative primary cohorts: original_only (35 unique run/task observations) and repaired_active (the same 35 slots with Run 3 active responses substituted). The five retry records remain detailed diagnostics; they are never five additional independent primary samples. Model/variant/backend/thinking/task/error summaries are stratified by cohort. Comparisons include distinct contexts, timeouts, sampling and formats; they do not isolate a causal effect.', '',
        '## Per-response classification: 40 unique attempts','',
        '| Run | Task | Attempt | Active | Answer Correctness | Format Validity | Error Type | Review |',
        '| --- | --- | ---: | --- | --- | --- | --- | --- |']
    for r in records:
        record_link=str(ROOT/r['source_record']['path'])+(f":{r['source_record']['line']}" if 'line' in r['source_record'] else '')
        task_link=f"[{r['task_type']}]({record_link})"
        output.append(f"| {r['run_id']} | {task_link} | {r['attempt_number']} | {r['is_active_response']} | {r['answer_correctness']} | {r['format_validity']} | {', '.join(r['error_types']) or 'none observed'} | {r['manual_review_required']} |")
    output += ['', '## Task-level findings and concrete examples','',
        '- **Distance:** both 14B runs put `3 + 6 + 9 + 8` (or reordered operands) in the numeric field. The unambiguous result is 26, equal to the reference; both are scientifically Correct and Invalid JSON. Run 2 instead explicitly states `3 + 8 + 8 = 24`; that sum is 19 and its path wrongly includes side leaf T15. The reference path is 3,6,9,8.',
        '- **Translation:** bounded 14B lists the correct codons, which translate to `GHCELGLT`, but returns `GHCEGLLT`. This is a final-answer assembly/order inconsistency, not a judgement that its correct codon list is scientifically false. Run 2 and 14B OFF also return proteins inconsistent with their own stated codons; Run 3’s wrong codon list is internally consistent with its wrong protein and is not labeled final-answer inconsistency on that basis.',
        '- **Motif:** Run 3 and bounded 14B both correctly return `[4]`, yet claim exhaustive window ranges ending at 23 and 24. The DNA has length 28 and motif length 4, giving 25 candidate starts. Scientific-claim/procedural labels concern the explicit explanation, independently of the correct final answer.',
        '- **Relatedness:** 14B OFF explicitly concludes “The answer is null” while returning `T14`; Run 2 likewise concludes neither is closer while selecting `T14` and additionally calls terminal taxon T5 the root. Correct explanatory conclusions do not rescue the separate wrong final answer.',
        '- **Alignment:** both 14B rows are structurally malformed; no missing gaps are invented. Run 2’s valid ungapped alignment has 3 matches and 5 mismatches, giving score 1 rather than 4. Bounded 14B’s own arithmetic would give 8−3−2=3 rather than its adjusted 4. Limited sufficiency flags cite RE-A4, not the mere presence of a wrong score.',
        '- **Generation:** the six original uncontrolled Run 1 truncations and seven distinct Run 3 original/retry failures have no complete final answer. They receive GENERATION_FAILURE rather than scientific-error labels derived from private reasoning. Hamming responses are correct and show no observed error.', '',
        '## Error frequencies: alternative primary cohorts','',
        '| Error type | Original-only cohort (35) | Repaired-active cohort (35) |',
        '| --- | ---: | ---: |']
    cohort_data={cohort:[r for r in summary if r['cohort']==cohort and r['group_dimension']=='overall'][0] for cohort in ('original_only','repaired_active')}
    for code in CODES:
        output.append(f"| {code} | {cohort_data['original_only']['error_'+code]} | {cohort_data['repaired_active']['error_'+code]} |")
    queue=[r for r in records if r['manual_review_required']]
    output += ['', 'These are multi-label response frequencies. Provisional sufficiency/semantic interpretations are included and separately visible in evidence.provisional and manual_review_queue.csv. Do not interpret frequencies as observed latent cognitive causes or definitive rubric assessments.', '',
        '## Uncertainty and manual adjudication','',
        f'{len(queue)} unique attempts require review. The queue identifies exact spans, justifications, source records and confidence. Particular uncertainties: mixed substitution/complement wording in Run 2 transcription; semantic conceptual/procedural taxonomy; the origin of unsupported alignment scores; provisional RE-A4 adequacy; and bounded 14B’s “evolutionary distances” wording in a tree with no branch lengths. The latter retains a correct topology answer with UNDETERMINED wording diagnosis, not an asserted false branch-length claim.', '',
        'No final answer in this dataset required Not assessable: the two invalid numeric expressions were uniquely recoverable. The code and tests nevertheless explicitly handle ambiguous answers and unsafe expressions. Human review should compare provisional findings with any workbook annotations; no conflict is assumed merely from final-answer/rubric-label differences.', '',
        '## Implications for model selection','',
        '14B OFF has 2/7 scientifically correct versus 1/7 strict success; bounded 14B has 4/7 scientifically correct versus 3/7 strict success. Format-aware recovery exposes success missed by the strict screening metric, but structurally malformed alignments remain scientifically incorrect. The larger model is not a demonstrated solution to systematic transcription, translation and alignment failures on these questions. Correct answers can still carry explicit explanation errors (motif windows), and wrong answers can coexist with correct intermediate evidence (translation and relatedness).', '',
        'Seven tasks per configuration, reused questions, different runtimes/quantization/sampling, historical controls and selected Run 3 retries preclude statistical significance or a causal superiority claim. A larger task-balanced validation and human review of provisional diagnostics are appropriate before model selection; no model is automatically selected and the main study is not started.', '',
        '## Files and reproduction','',
        'All new artifacts are in results/reports/error_analysis/. No existing shared code is changed. analyze.py is the offline analysis module; build_observations.py reproduces evidence-bound prose observations; test_analysis.py exercises recovery, structural distinctions, scientific equivalence, deduplication, schemas and cohorts. Run `python3 results/reports/error_analysis/build_observations.py`, then `python3 results/reports/error_analysis/analyze.py`. Run focused tests with `python3 -m unittest discover -s results/reports/error_analysis -p "test_*.py" -v`.', '',
        'Required deliverables: [classification schema](classification_schema.json), [all response classifications](response_classifications.jsonl), [classification summaries](classification_summary.csv), [task comparisons](task_comparison.csv), [manual review queue](manual_review_queue.csv), and [preservation verification](preservation_verification.json). The per-response task links above open the original source records.', '',
        'The first protected_source_hashes.json snapshot predates classification. preservation_verification.json checks all protected inputs again. response_inventory.json records canonical attempts, aliases and exclusions. source_manifest.json records analysis source/output hashes after generation. No network calls or backend inference functions are used.', '']
    if (HERE/'test_results.json').exists():
        qa=read(HERE/'test_results.json')
        output += ['', '## Automated validation results', '', f"{qa['total_tests']} tests passed ({qa['analysis_tests']} focused analysis tests plus {qa['existing_tests']} existing project tests). See test_results.json and test_results.txt for exact commands and output. All 40 records passed classification_schema.json validation, evidence-label consistency checks, canonical-attempt uniqueness, seven-task view checks, and stored-gold/input cross-checks.", '']
    (HERE/'error_analysis_report.md').write_text('\n'.join(output))


def main():
    protected=read(HERE/'protected_source_hashes.json')
    for name,digest in protected.items():
        if not (ROOT/name).is_file() or sha(ROOT/name)!=digest:raise ValueError('Protected source changed: '+name)
    attempts=inventory();observations=read(HERE/'explanation_observations.json')
    records=[classify(a,observations) for a in attempts]
    if len(records)!=len({r['attempt_id'] for r in records}):raise ValueError('Duplicate attempt IDs.')
    assert len(records)==40 and sum(r['attempt_role']=='retry' for r in records)==5
    schema=make_schema(records[0])
    for r in records:check_classification(r,schema)
    # Verify the actual task/gold/schema contract, rather than invent evidence fields.
    stored_gold={r['id']:r for r in lines(ROOT/'datasets/pilot_v3/dataset.jsonl')}
    for r in records:
        assert r['input']==stored_gold[r['task_id']]['input']
        assert r['reference_answer']==stored_gold[r['task_id']]['gold_answer']
    assessment=assessment_inventory()
    if assessment['substantively_scored_records']:
        # Future annotations are not silently reconciled. They require review even
        # where no conflict can be inferred from these independent dimensions.
        for r in records:
            if any(s['task_id']==r['task_id'] for s in assessment['substantively_scored_records']):
                r['manual_review_required']=True;r['classification_confidence']='Medium'
                r['review_reasons'].append('Substantive existing annotations require independent conflict review.')
    write('classification_schema.json',schema)
    (HERE/'response_classifications.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n' for r in records))
    write('assessment_inspection.json',assessment)
    write('response_inventory.json',{'unique_bioinformatics_attempts':len(records),'canonical_attempts':[
        {'attempt_id':r['attempt_id'],'source':r['source_record'],'aliases':r['source_aliases'],'active':r['is_active_response']} for r in records],
        'excluded':[{'path':'results/reports/model_screening/budget_probe_8b.json','reason':'arithmetic-only capability probe, not a bioinformatics pilot response'},
                    {'path':'results/reports/model_screening/budget_probe_14b.json','reason':'arithmetic-only capability probe'},
                    {'path':'results/reports/model_screening/budget_probe_14b_32.json','reason':'arithmetic-only capability probe'},
                    {'path':'results/runs/qwen3_8b_run3_thinking/thinking_diagnostic.json','reason':'arithmetic-only diagnostic; backup copy is an alias'},
                    {'path':'results/reports/model_screening/blocked_screening_a.json','reason':'zero executed responses'},
                    {'path':'results/reports/error_analysis/exports/run3_truncated_traces.json','reason':'derivative export of canonical attempts, not new responses'}]})
    run_views,summary=aggregate(records);csv_file('classification_summary.csv',summary)
    comparison=[]
    for view,subset in run_views:
        for r in subset:
            comparison.append({'run_view':view,'task_type':r['task_type'],'task_id':r['task_id'],
                'attempt_id':r['attempt_id'],'attempt_role':r['attempt_role'],'completion_status':r['completion_status'],
                'answer_correctness':r['answer_correctness'],'format_validity':r['format_validity'],
                'strict_success':r['answer_correctness']=='Correct' and r['format_validity']=='Valid',
                'error_types':';'.join(r['error_types']),'manual_review_required':r['manual_review_required']})
    csv_file('task_comparison.csv',comparison)
    queue=[{'attempt_id':r['attempt_id'],'run_id':r['run_id'],'task_id':r['task_id'],
            'answer_correctness':r['answer_correctness'],'format_validity':r['format_validity'],
            'error_types':';'.join(r['error_types']),'confidence':r['classification_confidence'],
            'review_reasons':' | '.join(r['review_reasons']),
            'source':r['source_record']['path']+(f":{r['source_record']['line']}" if 'line' in r['source_record'] else ''),
            'provisional_evidence':json.dumps([e for e in r['evidence'] if e['provisional']],ensure_ascii=False)}
           for r in records if r['manual_review_required']]
    csv_file('manual_review_queue.csv',queue)
    report(records,run_views,summary,assessment)
    changed=[name for name,digest in protected.items() if not (ROOT/name).is_file() or sha(ROOT/name)!=digest]
    write('preservation_verification.json',{'protected_file_count':len(protected),'all_unchanged':not changed,'changed':changed,
        'hash_algorithm':'SHA256','before_snapshot':'protected_source_hashes.json','new_model_requests':0,
        'new_artifacts_directory':'results/reports/error_analysis','shared_code_changes':[]})
    if changed:raise ValueError('Protected files changed.')
    manifest={str(p.relative_to(ROOT)):sha(p) for p in sorted(HERE.iterdir()) if p.is_file() and p.name!='source_manifest.json'}
    write('source_manifest.json',{'sha256':manifest})
    print(json.dumps({'attempts':len(records),'retries':5,'manual_review':len(queue),'all_attempts_diagnostic_only':stats(records),
                      'run_views':{name:stats(subset) for name,subset in run_views},'protected_files_unchanged':len(protected)},indent=2))


if __name__=='__main__':main()
