"""One-shot, sequential Qwen3.5-9B pilot using the existing experiment runner."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from llm_experiments.backends import LMStudioBackend
from llm_experiments.screening import RecordingClient
from llm_experiments.run import (prepare,execute,read_json,write_json,append_json,digest,
                                 configuration_digest,now)
from llm_experiments.schema import parse_response
from llm_experiments.selection import load_dataset

HERE=Path(__file__).resolve().parent
BASELINE=ROOT/'experiments/runs/20261015T091903Z-b6a13494'
MODEL='qwen/qwen3.5-9b'
SAMPLING={'temperature':1.0,'top_p':.95,'top_k':20,'min_p':0.0,'repeat_penalty':1.0,'presence_penalty':1.5}
CONTEXT=6144
LIMIT=4096
TIMEOUT=300


def memory_snapshot():
    p=subprocess.run(['memory_pressure','-Q'],capture_output=True,text=True,timeout=15)
    match=re.search(r'memory free percentage:\s*(\d+)%',p.stdout)
    return {'timestamp':now(),'command':'memory_pressure -Q','raw_output':p.stdout,'stderr':p.stderr,
            'exit_code':p.returncode,'available_percentage':int(match[1]) if match else None}


def verify_capabilities():
    for level in ('low','medium'):
        d=read_json(HERE/f'diagnostic_{level}.json')
        error=json.loads(d['raw_api_body'])['error']
        if d.get('error',{}).get('http_status')!=400 or error.get('param')!='reasoning' or 'not supported' not in error['message']:
            raise ValueError('Effort support is uncertain; user clarification required before pilot.')
    off=read_json(HERE/'diagnostic_off.json')['api_response']
    on=read_json(HERE/'diagnostic_on_budget_probe.json')['api_response']
    if off['stats'].get('reasoning_output_tokens')!=0 or any(o['type']=='reasoning' and o['content'].strip() for o in off['output']):
        raise ValueError('Thinking OFF was not verified.')
    if not any(o['type']=='message' and o['content'].strip() for o in off['output']):raise ValueError('No OFF final response.')
    if on['stats'].get('reasoning_output_tokens',0)<=0 or not any(o['type']=='reasoning' and o['content'].strip() for o in on['output']):
        raise ValueError('Thinking ON/separate reasoning channel was not verified.')
    return {'design':'B','configurations':['thinking_off','thinking_on_default'],
            'reasoning_effort':'low/medium explicitly rejected; only off/on supported',
            'thinking_verified':True,'reasoning_tokens':'reported directly by native API',
            'independent_reasoning_budget':'ineffective: requested 16, observed '+str(on['stats']['reasoning_output_tokens']),
            'budget_used_in_pilot':False}


class PilotClient(RecordingClient):
    def request(self,path,payload=None,*,origin=False):
        if payload is not None:
            observation=memory_snapshot()
            append_json(self.directory/'resource_observations.jsonl',observation)
            # This stops before RecordingClient journals or submits an HTTP request.
            # The controller records a documented partial run, never retries.
            if observation['available_percentage'] is not None and observation['available_percentage']<10:
                raise RuntimeError('Memory safety gate: less than 10% available before dispatch.')
        return super().request(path,payload,origin=origin)


class PilotBackend(LMStudioBackend):
    def configuration(self,parameters,metadata):
        native=metadata.get('backend_specific',{}).get('model',{})
        identity=(metadata.get('model'),native.get('architecture'),native.get('params_string'),native.get('format'),metadata.get('quantization'),native.get('size_bytes'))
        if identity!=(MODEL,'qwen3_5','9B','mlx','4bit',5977257833):
            raise ValueError('Exact installed Qwen3.5-9B MLX 4bit identity mismatch; no substitution.')
        if parameters.get('reasoning_budget') is not None:raise ValueError('No independent reasoning budget is used for Design B.')
        effective=super().configuration(parameters,metadata)
        effective['submitted_options'].update(SAMPLING)
        effective['reasoning_effort']={'requested':None,'effective_level':None,'selection':'runtime default for ON; no independent effort control'}
        effective['sampling_verification']='Fields submitted through the installed native schema. Per-parameter sampling effects are not echoed or independently proven by API acceptance.'
        return effective

    def generate(self,messages,parameters,effective,task_type):
        reply=super().generate(messages,parameters,effective,task_type)
        count=reply.usage.get('output_tokens')
        valid=parse_response(reply.raw_response,task_type)['response_schema_valid']
        # The installed MLX runtime reserves one output token. Retain an explicit
        # conservative inference rather than fabricate a finish_reason.
        if (reply.request_status=='completed' and count==parameters['max_tokens']-1 and not valid):
            reply.request_status='output_truncated'
            reply.diagnostics['truncation_basis']='invalid_or_partial_final_at_budget_minus_one'
        return reply


def prepare_configuration(name):
    baseline=read_json(BASELINE/'config.json');old=read_json(BASELINE/'selected_tasks.json')['tasks']
    dataset=ROOT/'datasets/pilot_v3';current,_=load_dataset(dataset);byid={r['id']:r for r in current}
    for r in old:
        assert all(r[k]==byid[r['id']][k] for k in ('id','task_type','question','input','difficulty'))
    params={**baseline['parameters'],**SAMPLING,'model':MODEL,'thinking':'false' if name=='thinking_off' else 'true',
            'context_size':CONTEXT,'max_tokens':LIMIT,'timeout':TIMEOUT}
    directory=prepare(dataset,HERE,name,'ids',42,[r['id'] for r in old],params)
    cfg=read_json(directory/'config.json')
    assert cfg['prompt']==baseline['prompt'] and digest(directory/'response_schemas.json')==baseline['response_schemas_sha256']
    for p in [Path(__file__),ROOT/'experiments/error_analysis/analyze.py',ROOT/'dataset_pipeline/rubrics.py']:
        cfg['source_sha256'][str(p.relative_to(ROOT))]=digest(p)
    cfg['request_configuration_sha256']=configuration_digest(cfg)
    write_json(directory/'config.json',cfg)
    (directory/'requests.jsonl').touch(exist_ok=False)
    return directory


def run():
    if (HERE/'experiment_config.json').exists():raise ValueError('Pilot already prepared/dispatched; no automatic repetition or resume.')
    decision=verify_capabilities()
    cfg={'experiment_id':'qwen3_5_9b_pilot','design':decision,'model':MODEL,
         'model_artifact_manifest_sha256':digest(HERE/'model_artifact_manifest.json'),
         'context_length':CONTEXT,'max_output_tokens':LIMIT,'timeout_seconds':TIMEOUT,'sampling':SAMPLING,
         'sampling_source':'Qwen model card Tip: thinking general and non-thinking reasoning tasks; common matched settings',
         'context_decision':{'initial_diagnostic_context':4096,'pilot_context':6144,'output':4096,
             'reason':'Reserve prompt capacity without truncating questions. User explicitly selected context 6144/output 4096.'},
         'no_retries':True,'sequential':True,'rubric_version':'1.1','rubric_annotation':'human review required; no invented completed human assessments',
         'created_at':now()}
    write_json(HERE/'experiment_config.json',cfg)
    directories=[prepare_configuration(name) for name in decision['configurations']]
    for directory in directories:
        memory=memory_snapshot();append_json(HERE/'resources.jsonl',memory)
        if memory['available_percentage'] is not None and memory['available_percentage']<10:raise RuntimeError('Insufficient available memory before configuration.')
        rows=read_json(directory/'selected_tasks.json')['tasks']
        client=PilotClient(directory,rows,timeout=TIMEOUT)
        try:
            summary=execute(directory,PilotBackend(client))
            write_json(directory/'memory_after.json',memory_snapshot())
            print(directory.name,summary['execution_status'],summary['overall'],flush=True)
        except (RuntimeError,ValueError,KeyboardInterrupt) as error:
            write_json(HERE/'execution_stopped.json',{'configuration':directory.name,'reason':str(error),'timestamp':now(),
                       'no_retry_performed':True,'remaining_configurations_not_dispatched':True})
            raise
        if summary['execution_status']!='finished':
            write_json(HERE/'execution_stopped.json',{'configuration':directory.name,'summary':summary,'reason':'configuration failed','timestamp':now()})
            break
        results=[json.loads(s) for s in (directory/'responses.jsonl').read_text().splitlines()]
        if any(r.get('thinking_verification')=='contradicted_by_response' for r in results):
            write_json(HERE/'execution_stopped.json',{'configuration':directory.name,'reason':'thinking control contradicted by actual pilot output','timestamp':now()})
            break


if __name__=='__main__':run()
