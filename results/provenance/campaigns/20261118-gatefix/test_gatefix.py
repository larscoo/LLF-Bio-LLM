"""Tests for narrow truncation opt-in and execution-time acknowledgement."""
import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
REPO=Path('/Volumes/fhgr/Code-Projekte/LLF-Bio-LLM')
sys.path.insert(0,str(REPO))
HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

class GateFixTests(unittest.TestCase):
    def modules(self):return [load('patched_'+c,HERE/'patch'/c/'run_campaign.py') for c in ('20261118','20261118-deepseekfix')]
    def record(self):return {'status':'output_truncated','request_completed':True,'api_response':{'done':True,'done_reason':'length'},'answer_correct':None,'response_schema_valid':False,'raw_response':'','task_type':'hamming'}
    def test_default_blocks_but_explicit_opt_in_accepts_length_stops(self):
        for m in self.modules():
            r=self.record();self.assertFalse(m.smoke_output_acceptable(r));self.assertTrue(m.smoke_output_acceptable(r,True))
    def test_request_and_format_failures_and_fake_length_stops_still_block(self):
        for m in self.modules():
            for field,value in [('status','request_failed'),('request_completed',False),('answer_correct',True),('api_response',{'done':True,'done_reason':'stop'}),('api_response',{'done_reason':'length'})]:
                r=self.record();r[field]=value;self.assertFalse(m.smoke_output_acceptable(r,True))
            r=self.record();r.update(status='invalid_response_format',request_completed=True);self.assertFalse(m.smoke_output_acceptable(r,True))
    def test_complete_schema_valid_scientifically_wrong_answer_is_accepted(self):
        for m in self.modules():
            r=self.record();r.update(status='completed',response_schema_valid=True,answer_correct=False,raw_response='{"answer":{"distanz":999},"explanation":"Fixture"}',api_response={'done':True,'done_reason':'stop'})
            self.assertTrue(m.smoke_output_acceptable(r))
    def test_execution_uses_saved_policy_and_rejects_changed_evidence(self):
        for m in self.modules():
            with tempfile.TemporaryDirectory() as tmp:
                here=Path(tmp);(here/'submissions').mkdir();p=here/'submissions/full-qwen38-medium.json'
                p.write_text(json.dumps({'phase':'full','condition':'qwen38-medium','allow_smoke_truncation':True,'smoke_gate':{'responses_sha256':'original'}}))
                case={'phase':'full','condition':'qwen38-medium'}
                with patch.object(m,'smoke_gate',return_value={'responses_sha256':'original'}) as gate:
                    m.execution_smoke_gate({},case,here,here);self.assertTrue(gate.call_args.kwargs['allow_smoke_truncation'])
                with patch.object(m,'smoke_gate',return_value={'responses_sha256':'modified'}):
                    with self.assertRaisesRegex(ValueError,'evidence changed'):m.execution_smoke_gate({},case,here,here)
    def test_existing_submissions_keep_strict_default(self):
        for m in self.modules():
            with tempfile.TemporaryDirectory() as tmp:
                with patch.object(m,'smoke_gate',return_value={}) as gate:
                    m.execution_smoke_gate({},{'phase':'full','condition':'existing'},Path(tmp),Path(tmp))
                    self.assertFalse(gate.call_args.kwargs['allow_smoke_truncation'])
    def test_submit_persists_flag_and_smoke_evidence_before_sbatch(self):
        for c in ('20261118','20261118-deepseekfix'):
            runner=load('run_campaign',HERE/'patch'/c/'run_campaign.py')
            with patch.dict(sys.modules,{'run_campaign':runner}):m=load('submit_'+c,HERE/'patch'/c/'submit.py')
            with tempfile.TemporaryDirectory() as tmp:
                here=Path(tmp);(here/'submissions').mkdir();condition={'id':'qwen38-medium','model':'qwen3.8:27b'}
                plan={'cases':[{'condition':'qwen38-medium','phase':'full','group':'new','run_id':'new-run','expected_count':10}]}
                with patch.object(m,'HERE',here),patch.object(m,'PROJECT',here),patch.object(m,'smoke_gate',return_value={'digest':'pin','responses_sha256':'evidence'}) as gate,patch.object(m.subprocess,'run',return_value=SimpleNamespace(stdout='999\n',stderr='',returncode=0)),patch('builtins.print'):
                    m.submit(plan,'full',[condition],allow_smoke_truncation=True)
                r=json.loads((here/'submissions/full-qwen38-medium.json').read_text());self.assertTrue(r['allow_smoke_truncation']);self.assertEqual(r['smoke_gate']['responses_sha256'],'evidence');self.assertTrue(gate.call_args.kwargs['allow_smoke_truncation'])
    def test_opt_in_is_rejected_for_smoke_phase(self):
        c='20261118';runner=load('run_campaign',HERE/'patch'/c/'run_campaign.py')
        with patch.dict(sys.modules,{'run_campaign':runner}):m=load('submit_smoke',HERE/'patch'/c/'submit.py')
        with self.assertRaises(ValueError):m.submit({},'smoke',[],allow_smoke_truncation=True)

    def test_actual_smoke_gate_accepts_only_opted_in_recorded_length_stop(self):
        from llm_experiments.run import summarize,write_json
        m=load('run_campaign',HERE/'patch/20261118/run_campaign.py')
        with patch.dict(sys.modules,{'run_campaign':m}):
            fixture_module=load('campaign_fixture',REPO/'mercury_artifacts/campaigns/20261118/test_campaign.py')
        fixture=fixture_module.CampaignTests();fixture.setUp()
        with tempfile.TemporaryDirectory() as tmp:
            project,directory=fixture.fixture(tmp);p=directory/'responses.jsonl'
            rs=[json.loads(line) for line in p.read_text().splitlines()]
            rs[0]['status']='output_truncated';rs[0]['answer_correct']=None;rs[0]['api_response']['done_reason']='length'
            p.write_text(''.join(json.dumps(r)+'\n' for r in rs))
            selected=json.loads((directory/'selected_tasks.json').read_text())['tasks']
            write_json(directory/'summary.json',summarize(selected,rs,'finished'))
            with self.assertRaisesRegex(ValueError,'failures/truncations'):m.smoke_gate(fixture.plan,'qwen38-medium',project)
            gate=m.smoke_gate(fixture.plan,'qwen38-medium',project,allow_smoke_truncation=True)
            self.assertEqual(gate['acknowledged_truncations'],1)
            self.assertEqual(gate['overall']['evaluable_answers'],6)
            self.assertTrue(gate['allow_smoke_truncation'])

if __name__=='__main__':unittest.main()
