"""Offline screening classifications and original seven-task compatibility."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from llm_experiments.screening import (BASELINE, RecordingClient, completion_status,
                                       prepare_off, screening_summary)
from llm_experiments.run import read_json, ROOT


def record(**overrides):
    return {"task_id": "x", "task_type": "hamming", "request_completed": True,
            "status": "completed", "raw_response": '{"answer":{"distanz":1},"explanation":"Evidence"}',
            "errors": [], "usage": {"output_tokens": 20, "reasoning_tokens": 0},
            "response_seconds": 2, **overrides}


class ScreeningTests(unittest.TestCase):
    def test_completion_categories_independent_of_correctness(self):
        cases = [(record(answer_correct=False), "Complete"),
                 (record(status="output_truncated"), "Incomplete"),
                 (record(backend_diagnostics={"finish_reason": "length"}), "Incomplete"),
                 (record(raw_response=""), "Incomplete"),
                 (record(raw_response="{oops"), "Invalid format"),
                 (record(raw_response='{"answer":{"distanz":1},"explanation":" "}'), "Invalid format"),
                 (record(status="request_failed", request_completed=False, errors=[{"category":"timeout"}]), "Timeout"),
                 (record(status="request_failed", request_completed=False), "API error")]
        for r, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(completion_status(r), expected)

    def test_denominators_and_no_scientific_failure_label_for_truncation(self):
        rows = [{"id": "x", "task_type": "hamming", "input": {"s1": "A", "s2": "T"}},
                {"id": "y", "task_type": "hamming", "input": {"s1": "A", "s2": "A"}}]
        with patch("llm_experiments.screening.evaluate_answer", return_value={"case":{"endantwort_korrekt":True}}):
            c,a = screening_summary(rows, [record(), record(task_id="y",status="output_truncated")])
        self.assertEqual(c["completion_rate"], .5)
        self.assertEqual(a["unconditional_answer_accuracy"], .5)
        self.assertEqual(a["conditional_answer_accuracy"], 1)
        self.assertEqual(a["tasks"][1]["answer_correctness"], "Not evaluated")
        with self.assertRaises(ValueError):
            screening_summary(rows, [record(), record()])

    def test_unassessable_reported_separately(self):
        with patch("llm_experiments.screening.evaluate_answer", side_effect=ValueError("unknown")):
            _,a=screening_summary([{"id":"x"}], [record()])
        self.assertEqual(a["not_assessable_complete"],1)
        self.assertEqual(a["tasks"][0]["answer_correctness"],"Not assessable")
        self.assertEqual(a["complete"],1)

    def test_preparation_exact_original_tasks_prompt_schema_no_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=prepare_off(Path(tmp))
            new=read_json(run/"selected_tasks.json")["tasks"]
            old=read_json(BASELINE/"selected_tasks.json")["tasks"]
            self.assertEqual(len(new),7)
            for a,b in zip(old,new):
                for k in ("id","task_type","question","input","difficulty"):
                    self.assertEqual(a[k],b[k])
            self.assertEqual(read_json(run/"config.json")["prompt"],read_json(BASELINE/"config.json")["prompt"])
            self.assertEqual((run/"responses.jsonl").read_text(),"")
            with self.assertRaises(FileExistsError):
                prepare_off(Path(tmp))

    def test_exact_native_payload_journal_and_duplicate_dispatch_guard(self):
        rows=[{"id":"x","question":"question"}]
        with tempfile.TemporaryDirectory() as tmp:
            client=RecordingClient(tmp,rows)
            payload={"input":"question","reasoning":"off","model":"qwen3-14b"}
            with patch("llm_experiments.lmstudio.LocalJSONClient.request",return_value=({},"{}")):
                client.request("/api/v1/chat",payload,origin=True)
                with self.assertRaises(ValueError):
                    client.request("/api/v1/chat",payload,origin=True)
            journal=[json.loads(line) for line in (Path(tmp)/"requests.jsonl").read_text().splitlines()]
            self.assertEqual(len(journal),1)
            self.assertEqual(journal[0]["payload"],payload)
            self.assertEqual(json.loads(journal[0]["request_body"]),payload)

class BudgetVerificationTests(unittest.TestCase):
    def test_native_budget_scoped_to_empirically_verified_gguf_model(self):
        from llm_experiments.screening import verified_budget_evidence
        for metadata in ({'model':'qwen/qwen3-8b'}, {'model':'qwen3-14b','quantization':'4bit'}):
            with self.assertRaises(ValueError):
                verified_budget_evidence(metadata)

    def test_accepted_but_ignored_budget_rejected(self):
        from llm_experiments.screening import verified_budget_evidence
        metadata={'model':'qwen3-14b','quantization':'Q4_K_M','backend_specific':{'model':{
            'format':'gguf','size_bytes':9001753376,'max_context_length':32768}}}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'installed_budget_evidence.json').write_text('{}')
            for name,cap,context in [('budget_probe_14b.json',16,8192),('budget_probe_14b_32.json',32,16384)]:
                (root/name).write_text(json.dumps({'request':{'model':'qwen3-14b','reasoning':'on',
                    'reasoning_budget':cap,'context_length':context,'max_output_tokens':256},
                    'api_response':{'stats':{'reasoning_output_tokens':254},
                                    'output':[{'type':'message','content':'{}'}]}}))
            with self.assertRaises(ValueError):
                verified_budget_evidence(metadata,root)
            for name,cap in [('budget_probe_14b.json',16),('budget_probe_14b_32.json',32)]:
                path=root/name;data=json.loads(path.read_text())
                data['api_response']['stats']['reasoning_output_tokens']=cap-1
                path.write_text(json.dumps(data))
            self.assertEqual(verified_budget_evidence(metadata,root)['status'],
                             'supported_installed_api_and_empirically_verified_runtime')

    def test_budget_and_sampling_submitted_only_with_verified_evidence(self):
        from llm_experiments.screening import VerifiedBudgetBackend
        metadata={'model':'qwen3-14b','backend_specific':{'model':{'capabilities':{'reasoning':{'allowed_options':['off','on']}}}}}
        params={'thinking':'true','reasoning_budget':2048,'max_tokens':4096,'context_size':16384,'temperature':.6,'lmstudio_api':'native'}
        with patch('llm_experiments.screening.verified_budget_evidence',return_value={'status':'verified'}):
            effective=VerifiedBudgetBackend(None).configuration(params,metadata)
        self.assertEqual(effective['submitted_options'],{'temperature':.6,'max_output_tokens':4096,
            'context_length':16384,'reasoning_budget':2048,'top_p':.95,'top_k':20})
        self.assertNotIn('seed',effective['submitted_options'])
