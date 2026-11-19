"""Offline tests of pinned DeepSeek compatibility and isolated job execution."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
SOURCE=HERE/'runner_source'
sys.path.insert(0,str(SOURCE));sys.path.insert(0,str(HERE))
import run_campaign as runner
from llm_experiments.ollama import resolve_thinking
from llm_experiments.run import prepare,execute,read_json
REPO=Path('/Volumes/fhgr/Code-Projekte/LLF-Bio-LLM')
# On Mercury, the real project is HERE.parents[2]. The local staging fixture uses REPO.
PROJECT=HERE.parents[2] if (HERE.parents[2]/'datasets/pilot_v3').exists() else REPO


def metadata():
    return {'model':'deepseek-r1:70b','digest':'d37b54d01a76512a5adbaa9da4ee1c00833bf2dfefb0d4cc54351ba529e0f4da','ollama_version':'0.40.15',
            'show':{'details':{'family':'llama'},'capabilities':['thinking','completion']},'tag':{},'discovery_errors':[]}


class DeepSeekFixTests(unittest.TestCase):
    def test_documented_true_is_sent_with_explicit_legacy_basis(self):
        r=resolve_thinking(metadata(),'true')
        self.assertIs(r['value'],True);self.assertIn('legacy',r['basis'])

    def test_only_exact_pinned_model_and_capability_are_allowed(self):
        for change in ('model','digest','family','capability','discovery'):
            m=metadata()
            if change=='model':m['model']='other:70b'
            elif change=='digest':m['digest']='different'
            elif change=='family':m['show']['details']['family']='other'
            elif change=='capability':m['show']['capabilities']=[]
            else:m['discovery_errors']=[{'endpoint':'show','message':'failed'}]
            with self.assertRaises(ValueError):resolve_thinking(m,'true')

    def test_explicit_values_override_legacy_exception(self):
        m=metadata();m['show']['thinking']={'values':[False]}
        with self.assertRaises(ValueError):resolve_thinking(m,'true')
        with self.assertRaises(ValueError):resolve_thinking(metadata(),'medium')
        with self.assertRaises(ValueError):resolve_thinking(metadata(),'false')

    def test_plan_hashes_and_original_sources_untouched(self):
        p=json.loads((HERE/'plan.json').read_text())
        with patch.object(runner,'PROJECT',PROJECT):runner.validate(p)
        self.assertEqual(sum(c['expected_count'] for c in p['cases']),147)
        self.assertEqual(len(p['cases']),15)
        self.assertTrue(all('deepseekfix' in c['run_id'] for c in p['cases']))
        case=p['cases'][0];command=runner.benchmark_command(case,'http://127.0.0.1:12345','python',PROJECT)
        self.assertEqual(command[command.index('--runs-dir')+1],str(PROJECT/'experiments/runs'))
        self.assertEqual(command[command.index('--thinking')+1],'true')

    def test_real_adapter_records_true_and_keeps_length_unscored(self):
        m=metadata();rows=[json.loads(x) for x in (SOURCE/'datasets/pilot_v3/dataset.jsonl').read_text().splitlines()];row=rows[0]
        class Client:
            def metadata(self,model):return deepcopy(m)
            def request(self,path,payload):
                self.payload=payload
                api={'model':m['model'],'done':True,'done_reason':'length','message':{'content':json.dumps({'answer':row['gold_answer'],'explanation':'Fixture explanation.'}),'thinking':'Fixture reasoning.'}}
                return api,json.dumps(api)
        with tempfile.TemporaryDirectory() as tmp:
            p=prepare(SOURCE/'datasets/pilot_v3',tmp,'isolated',mode='ids',task_ids=[row['id']],parameters={'backend':'ollama','model':m['model'],'thinking':'true','structured_output':'schema'})
            client=Client();execute(p,client)
            self.assertIs(client.payload['think'],True);self.assertIsInstance(client.payload['format'],dict)
            r=json.loads((p/'responses.jsonl').read_text());self.assertEqual(r['status'],'output_truncated');self.assertIsNone(r['answer_correct'])
            self.assertIn('legacy',read_json(p/'config.json')['effective_configuration']['thinking']['basis'])

    def test_fixed_smoke_is_accepted_by_the_full_gate(self):
        plan=json.loads((HERE/'plan.json').read_text());case=next(c for c in plan['cases'] if c['phase']=='smoke')
        rows=[json.loads(x) for x in (SOURCE/'datasets/pilot_v3/dataset.jsonl').read_text().splitlines()]
        by_question={r['question']:r for r in rows}
        class Client:
            def metadata(self,model):return metadata()
            def request(self,path,payload):
                row=by_question[payload['messages'][1]['content']]
                api={'model':'deepseek-r1:70b','done':True,'done_reason':'stop','message':{'content':json.dumps({'answer':row['gold_answer'],'explanation':'Fixture explanation.'}),'thinking':'Fixture reasoning.'}}
                return api,json.dumps(api)
        with tempfile.TemporaryDirectory() as tmp:
            project=Path(tmp)
            p=prepare(SOURCE/'datasets/pilot_v3',project/'experiments/runs',case['run_id'],mode='ids',task_ids=case['task_ids'],parameters={**case['parameters'],'backend':'ollama','model':case['model'],'thinking':'true'})
            execute(p,Client())
            state=project/'mercury_artifacts/campaigns/20261118-deepseekfix/status'/case['group'];state.mkdir(parents=True);(state/'state.json').write_text('{"state":"finished"}')
            gate=runner.smoke_gate(plan,'deepseek70-on',project)
            self.assertEqual(gate['digest'],metadata()['digest'])
            self.assertEqual(gate['ollama_version'],'0.40.15')

if __name__=='__main__':unittest.main()
