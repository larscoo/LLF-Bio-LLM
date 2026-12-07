"""Exact named Ollama controls; no unsupported-name or cross-backend fallback."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from llm_experiments.ollama import resolve_thinking
from llm_experiments.backends import ollama_payload, LMStudioBackend
from llm_experiments.run import prepare, execute, read_json, ROOT


class NamedThinkingTests(unittest.TestCase):
    def info(self):
        return {'model':'qwen3.8:27b','digest':'test-digest','ollama_version':'test-version','show':{'thinking':{'values':[False,'low','medium','xhigh'],'default':'medium'}},'tag':{},'discovery_errors':[]}

    def test_named_level_and_boolean_false_are_distinct_and_exact(self):
        for value in ('low','medium','xhigh'):
            self.assertEqual(resolve_thinking(self.info(),value)['value'],value)
        self.assertIs(resolve_thinking(self.info(),'false')['value'],False)
        for value in ('true','high','invalid'):
            with self.assertRaises(ValueError):resolve_thinking(self.info(),value)

    def test_no_named_fallback_without_advertised_values(self):
        info=self.info();info['show']={'capabilities':['thinking'],'details':{'family':'qwen3'}}
        with self.assertRaisesRegex(ValueError,'advertised'):resolve_thinking(info,'medium')

    def test_type_coercion_is_rejected(self):
        info=self.info();info['show']['thinking']['values']=[0,1]
        for value in ('false','true'):
            with self.assertRaises(ValueError):resolve_thinking(info,value)

    def test_lmstudio_named_levels_fail_before_inference(self):
        with self.assertRaisesRegex(ValueError,'only for Ollama'):
            LMStudioBackend(None).configuration({'thinking':'medium'}, {})

    def test_named_payload_and_saved_configuration_end_to_end(self):
        info=self.info()
        rows=[json.loads(line) for line in (ROOT/'datasets/pilot_v3/dataset.jsonl').read_text().splitlines()]
        by_question={r['question']:r for r in rows}
        class Client:
            def metadata(self,model):return deepcopy(info)
            def request(self,route,payload):
                self.last=payload
                row=by_question[payload['messages'][1]['content']]
                api={'model':info['model'],'done':True,'done_reason':'stop','message':{'content':json.dumps({'answer':row['gold_answer'],'explanation':'Test explanation.'}),'thinking':'Test reasoning.'}}
                return api,json.dumps(api)
        with tempfile.TemporaryDirectory() as tmp:
            p=prepare(ROOT/'datasets/pilot_v3',tmp,'named',mode='ids',task_ids=[rows[0]['id']],parameters={'model':info['model'],'thinking':'medium','structured_output':'schema'})
            client=Client();execute(p,client)
            self.assertEqual(client.last['think'],'medium')
            self.assertIsInstance(client.last['format'],dict)
            config=read_json(p/'config.json')
            self.assertEqual(config['parameters']['thinking'],'medium')
            self.assertEqual(config['effective_configuration']['thinking']['effective'],'medium')
            self.assertEqual(read_json(p/'summary.json')['overall']['recorded'],1)
            self.assertTrue(json.loads((p/'responses.jsonl').read_text())['answer_correct'])

if __name__=='__main__':unittest.main()
