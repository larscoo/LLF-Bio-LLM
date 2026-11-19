"""Offline checks for selections, provenance, commands and structured-output safety."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
sys.path.insert(0, str(PROJECT))
spec = importlib.util.spec_from_file_location('followup_runner', HERE / 'run_campaign.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
from llm_experiments.backends import OllamaBackend
from llm_experiments.schema import ANSWER_FIELDS, parse_response, response_schema


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((HERE / 'plan.json').read_text())

    def test_baselines_and_exact_truncation_coverage(self):
        runner.validate(self.plan, PROJECT)
        self.assertEqual(sum(c['expected_count'] for c in self.plan['cases']), 221)
        self.assertEqual(sum(c['expected_count'] for c in self.plan['cases'] if c['profile'] == 'tokens'), 74)
        self.assertEqual(len({c['group'] for c in self.plan['cases']}), 11)

    def test_ordinary_completed_task_cannot_enter_retry_subset(self):
        p = deepcopy(self.plan)
        c = next(c for c in p['cases'] if c['profile'] == 'tokens')
        baseline = PROJECT / 'experiments/runs' / c['baseline_run'] / 'responses.jsonl'
        normal = next(json.loads(line)['task_id'] for line in baseline.read_text().splitlines() if json.loads(line)['status'] == 'completed')
        c['task_ids'][0] = normal
        with self.assertRaisesRegex(ValueError, 'outside'):
            runner.validate(p, PROJECT)

    def test_baseline_hash_mismatch_stops_before_inference(self):
        p = deepcopy(self.plan)
        p['baseline_sha256'][next(iter(p['baseline_sha256']))] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'changed'):
            runner.validate(p, PROJECT)

    def test_missing_retry_chunk_is_rejected(self):
        p = deepcopy(self.plan)
        p['cases'].remove(next(c for c in p['cases'] if c['profile'] == 'tokens' and len(c['task_ids']) == 10))
        with self.assertRaisesRegex(ValueError, 'each original truncation'):
            runner.validate(p, PROJECT)

    def test_generated_commands_use_recorded_ids_and_budgets(self):
        for c in self.plan['cases']:
            cmd = runner.benchmark_command(c, 'http://127.0.0.1:11499', 'python', PROJECT)
            self.assertEqual(cmd[cmd.index('--task-ids')+1:cmd.index('--selection-seed')], c['task_ids'])
            self.assertEqual(cmd[cmd.index('--max-tokens')+1], str(c['parameters']['max_tokens']))
            self.assertEqual(cmd[cmd.index('--structured-output')+1], c['parameters']['structured_output'])
            self.assertNotIn('--resume', cmd)
            self.assertNotEqual(c['run_id'], c['baseline_run'])

    def test_submit_dry_run_never_submits_or_creates_records(self):
        spec = importlib.util.spec_from_file_location('followup_submit', HERE / 'submit.py')
        submit = importlib.util.module_from_spec(spec)
        # submit imports run_campaign by its local module name.
        sys.path.insert(0, str(HERE))
        try:
            spec.loader.exec_module(submit)
        finally:
            sys.path.pop(0)
        with tempfile.TemporaryDirectory() as tmp, patch.object(submit, 'HERE', Path(tmp)), patch.object(submit.subprocess, 'run') as run:
            submit.submit_groups(self.plan, ['format-gemma'], dry_run=True)
            run.assert_not_called()
            self.assertEqual(list(Path(tmp).iterdir()), [])


class StructuredOutputTests(unittest.TestCase):
    def test_schema_sent_for_each_task_type_and_length_remains_truncated(self):
        class Client:
            def request(self, route, payload):
                self.payload = payload
                self.route = route
                api = {'done': True, 'done_reason': 'length', 'message': {'content': '{"answer":{"distanz":0},"explanation":"Example"}'}}
                return api, json.dumps(api)
        client = Client()
        backend = OllamaBackend(client)
        backend.info = {'model': 'local-test'}
        params = {'model': 'local-test', 'temperature': 0, 'seed': 42, 'context_size': 40960, 'max_tokens': 32768, 'structured_output': 'schema'}
        for task_type in ANSWER_FIELDS:
            result = backend.generate([], params, {'thinking': {'sent': True, 'value': True, 'effective': True}}, task_type)
            self.assertEqual(client.payload['format'], response_schema(task_type))
            self.assertTrue(client.payload['think'])
            self.assertEqual(client.payload['options']['num_predict'], 32768)
            self.assertEqual(result.request_status, 'output_truncated')

    def test_strict_baseline_parser_still_rejects_markdown(self):
        self.assertFalse(parse_response('```json\n{"answer":{"distanz":0},"explanation":"Example"}\n```', 'hamming')['json_valid'])


if __name__ == '__main__':
    unittest.main()
