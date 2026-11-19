"""Offline preflight tests for the controlled Qwen3.5 pilot."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pilot
from llm_experiments.backends import BackendResponse


class PilotTests(unittest.TestCase):
    def metadata(self):
        model=next(m for m in pilot.read_json(pilot.HERE/'runtime_metadata.json')['discovery']['available_models'] if m['id']==pilot.MODEL)
        return {'model':pilot.MODEL,'quantization':'4bit','backend_specific':{'model':model['native']}}

    def parameters(self,thinking):
        return {'thinking':thinking,'max_tokens':4096,'context_size':6144,'temperature':1.0,'lmstudio_api':'native','structured_output':'off'}

    def test_supported_fallback_does_not_simulate_effort(self):
        d=pilot.verify_capabilities()
        self.assertEqual(d['design'],'B')
        self.assertEqual(d['configurations'],['thinking_off','thinking_on_default'])
        self.assertFalse(d['budget_used_in_pilot'])

    def test_identical_sampling_and_resource_limits_across_controls(self):
        backend=pilot.PilotBackend(None)
        off=backend.configuration(self.parameters('false'),self.metadata())
        on=backend.configuration(self.parameters('true'),self.metadata())
        self.assertEqual(off['submitted_options'],on['submitted_options'])
        self.assertEqual(off['thinking']['value'],'off')
        self.assertEqual(on['thinking']['value'],'on')
        self.assertNotIn('reasoning_effort',on['submitted_options'])
        self.assertNotIn('reasoning_budget',on['submitted_options'])
        self.assertNotIn('seed',on['submitted_options'])
        self.assertEqual(on['submitted_options']['context_length'],6144)

    def test_wrong_model_or_budget_rejected(self):
        b=pilot.PilotBackend(None);meta=self.metadata();meta['model']='qwen/qwen3-8b'
        with self.assertRaises(ValueError):b.configuration(self.parameters('false'),meta)
        params={**self.parameters('true'),'reasoning_budget':2048}
        with self.assertRaises(ValueError):b.configuration(params,self.metadata())

    def test_partial_final_at_reserved_token_boundary_is_truncated(self):
        reply=BackendResponse('{',pilot.MODEL,'completed',1,{'output_tokens':4095},self.metadata(),{},'{}',{})
        with patch('llm_experiments.backends.LMStudioBackend.generate',return_value=reply):
            result=pilot.PilotBackend(None).generate([],self.parameters('true'),{},'hamming')
        self.assertEqual(result.request_status,'output_truncated')
        self.assertEqual(result.diagnostics['truncation_basis'],'invalid_or_partial_final_at_budget_minus_one')
        self.assertNotIn('finish_reason',result.diagnostics)

    def test_valid_json_at_boundary_not_falsely_truncated(self):
        reply=BackendResponse('{"answer":{"distanz":0},"explanation":"Identical strings."}',pilot.MODEL,'completed',1,{'output_tokens':4095},self.metadata(),{},'{}',{})
        with patch('llm_experiments.backends.LMStudioBackend.generate',return_value=reply):
            result=pilot.PilotBackend(None).generate([],self.parameters('true'),{},'hamming')
        self.assertEqual(result.request_status,'completed')

    def test_same_canonical_questions_and_conservative_capacity(self):
        old=pilot.read_json(pilot.BASELINE/'selected_tasks.json')['tasks']
        rows,_=pilot.load_dataset(pilot.ROOT/'datasets/pilot_v3');index={r['id']:r for r in rows}
        prompt=pilot.read_json(pilot.BASELINE/'config.json')['prompt']['content']
        self.assertEqual(len(old),7)
        for r in old:
            for k in ('id','input','question','task_type'):self.assertEqual(r[k],index[r['id']][k])
            # UTF-8 byte length bounds text token count conservatively; reserve
            # another 256 tokens for the short, text-only native chat envelope.
            self.assertLess(len((prompt+r['question']).encode())+256,pilot.CONTEXT-pilot.LIMIT)

    def test_memory_gate_stops_before_request_journal_or_network(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            client=pilot.PilotClient(tmp,[{'id':'x','question':'q'}])
            with patch.object(pilot,'memory_snapshot',return_value={'available_percentage':3}),patch('llm_experiments.screening.RecordingClient.request',side_effect=AssertionError('No dispatch')):
                with self.assertRaises(RuntimeError):client.request('/api/v1/chat',{'input':'q'},origin=True)
            self.assertFalse((Path(tmp)/'requests.jsonl').exists())


if __name__=='__main__':unittest.main()
