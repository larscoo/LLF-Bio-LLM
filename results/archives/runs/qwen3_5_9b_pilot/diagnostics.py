"""Explicit one-shot local capability diagnostics, separate from pilot observations."""
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from llm_experiments.lmstudio import LMStudioClient
from llm_experiments.http_client import BackendError
from llm_experiments.run import write_json,now
HERE=Path(__file__).resolve().parent
MODEL='qwen/qwen3.5-9b'
SAMPLING={'temperature':1.0,'top_p':.95,'top_k':20,'min_p':0.0,'repeat_penalty':1.0,'presence_penalty':1.5}


def main():
    c=LMStudioClient(timeout=120)
    for label,control,extra in [('medium','medium',{}),('low','low',{}),('off','off',{}),('on_budget_probe','on',{'reasoning_budget':16})]:
        p=HERE/f'diagnostic_{label}.json'
        if p.exists():raise ValueError('Diagnostic already dispatched; no automatic repeat: '+str(p))
        payload={'model':MODEL,'system_prompt':'You are a helpful assistant.',
            'input':'Compute 17 multiplied by 19. Return JSON with product and a brief explanation.',
            'stream':False,'store':False,'integrations':[],'reasoning':control,
            'context_length':4096,'max_output_tokens':256,**SAMPLING,**extra}
        record={'kind':'capability_diagnostic_not_primary','timestamp':now(),'url':c.origin+'/api/v1/chat',
                'timeout_seconds':120,'request':payload,'status':'dispatched_outcome_pending'}
        write_json(p,record);start=time.perf_counter()
        try:
            api,raw=c.request('/api/v1/chat',payload,origin=True)
            record.update(status='returned',api_response=api,raw_api_body=raw)
        except BackendError as e:
            record.update(status='error',error={'category':e.category,'message':str(e),'http_status':e.http_status},raw_api_body=e.raw_body)
        record['duration_seconds']=time.perf_counter()-start
        write_json(p,record)
        print(label,{k:v for k,v in record.items() if k not in ('request','raw_api_body','api_response')},
              (record.get('api_response') or {}).get('stats'),flush=True)
        if label in ('medium','low') and record['status']=='returned':
            raise ValueError('Effort support uncertain: API accepted an unadvertised level. Stop for clarification before pilot.')
        if record.get('error',{}).get('category') in ('timeout','transport'):
            raise ValueError('Diagnostic outcome unavailable; stop before pilot.')


if __name__=='__main__':main()
