"""Matched Run 3 preparation, Thinking evidence and trace isolation; fully offline."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from llm_experiments.backends import LMStudioBackend, separate_thinking
from llm_experiments.controlled_pilot import (BASELINE, baseline_data, prepare_controlled,
                                             identity_comparison, conduct, write_comparison)
from llm_experiments.run import ROOT, read_json
from llm_experiments.review_controlled import review
from test_lmstudio_native import NativeClient


class ControlledPilotTests(unittest.TestCase):
    def test_exact_tasks_prompts_settings_schema_and_fresh_templates(self):
        old, rows, answers = baseline_data(BASELINE)
        with tempfile.TemporaryDirectory() as temporary:
            directory = prepare_controlled(runs_dir=temporary)
            current = read_json(directory / "config.json")
            selected = read_json(directory / "selected_tasks.json")["tasks"]
            self.assertEqual([r["id"] for r in selected], [r["id"] for r in rows])
            self.assertEqual(current["prompt"], old["prompt"])
            self.assertEqual(current["parameters"], {**old["parameters"], "thinking": "true", "max_tokens": 4096})
            self.assertEqual({r["rubric_version"] for r in selected}, {"1.1"})
            for a, b in zip(rows, selected):
                self.assertEqual((a["input"], a["question"]), (b["input"], b["question"]))
            report = write_comparison(directory)
            self.assertEqual(len(report["comparison"]), 7)
            self.assertEqual(report["historical_files_changed"], [])
            self.assertEqual(report["run2_correct"], 1)
            templates = [json.loads(line) for line in (directory / "run2_assessments.v1.1.jsonl").read_text().splitlines()]
            for template, answer in zip(templates, answers):
                self.assertEqual(template["explanation"], answer["explanation"])
                self.assertTrue(all(c["status"] in (None, "Not applicable") for c in template["criterion_assessments"].values()))
            with self.assertRaises(FileExistsError):
                prepare_controlled(runs_dir=temporary)

    def test_model_identity_rejects_changes_and_exposes_digest_limitation(self):
        old, _, _ = baseline_data(BASELINE)
        metadata = old["model_metadata"]
        self.assertFalse(identity_comparison(metadata, deepcopy(metadata))["immutable_weights_identity_verified"])
        for key, value in (("model", "another-model"), ("quantization", "8bit"), ("file_metadata", {})):
            changed = deepcopy(metadata)
            changed[key] = value
            with self.assertRaises(ValueError):
                identity_comparison(metadata, changed)

    def test_native_true_requires_observed_evidence_and_sends_on(self):
        for observed in (True, False):
            def transform(api):
                if observed:
                    api["output"].insert(0, {"type": "reasoning", "content": "Internal trace"})
                    api["stats"]["reasoning_output_tokens"] = 11
            client = NativeClient(transform)
            backend = LMStudioBackend(client)
            metadata = backend.metadata("qwen/qwen3-8b")
            params = {"thinking": "true", "lmstudio_api": "native", "temperature": 0, "max_tokens": 4096, "context_size": 8192}
            config = backend.configuration(params, metadata)
            question = next(iter(client.by_question))
            reply = backend.generate_native([{"role": "system", "content": "Unmodified scientific system prompt"}, {"role": "user", "content": question}], params, config)
            self.assertEqual(client.native_calls[0]["reasoning"], "on")
            self.assertEqual(reply.diagnostics["effective_thinking"], True if observed else None)
            self.assertNotIn("Internal trace", reply.raw_response)

    def test_closed_delimiters_and_ambiguous_output_are_not_repaired(self):
        final = '{"answer":{"distanz":0},"explanation":"Final only"}'
        content, reasoning, ambiguous = separate_thinking("<think>Internal trace</think>" + final)
        self.assertEqual(content, final)
        self.assertEqual(reasoning, "Internal trace")
        self.assertFalse(ambiguous)
        for text in ("<think>unfinished", "prefix<think>x</think>" + final, "<think>one</think><think>two</think>" + final):
            self.assertTrue(separate_thinking(text)[2])
            self.assertEqual(separate_thinking(text)[0], "")

    def test_empty_final_at_reserved_token_boundary_is_truncated(self):
        def transform(api):
            api["output"] = [{"type": "reasoning", "content": "Reasoning only"}]
            api["stats"].update(total_output_tokens=4095, reasoning_output_tokens=4094)
        client = NativeClient(transform)
        backend = LMStudioBackend(client)
        metadata = backend.metadata("qwen/qwen3-8b")
        params = {"thinking": "true", "lmstudio_api": "native", "temperature": 0, "max_tokens": 4096, "context_size": 8192}
        reply = backend.generate_native([{"role": "system", "content": "System"}, {"role": "user", "content": next(iter(client.by_question))}], params, backend.configuration(params, metadata))
        self.assertEqual(reply.request_status, "output_truncated")
        self.assertEqual(reply.diagnostics["truncation_basis"], "empty_final_at_budget_minus_one")
        self.assertEqual(reply.diagnostics["effective_thinking"], True)
        self.assertEqual(reply.raw_response, "")

    def test_failed_diagnostic_prevents_all_seven_requests(self):
        old, _, _ = baseline_data(BASELINE)
        # GuardedBackend uses a mock transport with the actual saved provenance.
        class NoThinkingClient:
            calls = 0
            def metadata(self, model):
                return deepcopy(old["model_metadata"])
            def request(self, path, payload, *, origin=False):
                self.calls += 1
                self.payload = payload
                api = {"model_instance_id": model if (model := payload["model"]) else "", "output": [{"type": "message", "content": '{}'}],
                       "stats": {"input_tokens": 11, "total_output_tokens": 2, "reasoning_output_tokens": 0}}
                return api, json.dumps(api)
        client = NoThinkingClient()
        with tempfile.TemporaryDirectory() as temporary:
            directory = prepare_controlled(runs_dir=temporary)
            with patch("llm_experiments.controlled_pilot.create_backend", return_value=LMStudioBackend(client)), redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError, "no unambiguous raw Thinking evidence"):
                    conduct(directory)
            self.assertEqual(client.calls, 1)
            self.assertEqual(client.payload["reasoning"], "on")
            self.assertEqual((directory / "responses.jsonl").read_text(), "")
            self.assertFalse(read_json(directory / "thinking_diagnostic.json")["thinking_confirmed_from_raw_trace"])

    def test_offline_truncation_review_preserves_raw_journal(self):
        _, _, baseline = baseline_data(BASELINE)
        with tempfile.TemporaryDirectory() as temporary:
            directory = prepare_controlled(runs_dir=temporary)
            outcomes = deepcopy(baseline)
            outcomes[0].update(raw_response="", explanation=None, answer_correct=None, status="invalid_response_format")
            outcomes[0]["usage"].update(output_tokens=4095, reasoning_tokens=4094)
            for item in outcomes:
                item["backend_diagnostics"] = {"finish_reason": None}
            text = "".join(json.dumps(item) + "\n" for item in outcomes)
            (directory / "responses.jsonl").write_text(text)
            write_comparison(directory)
            report = review(directory)
            self.assertEqual((directory / "responses.jsonl").read_text(), text)
            self.assertEqual(len(report["technical_review"]["changes"]), 1)
            self.assertEqual(report["comparison"][0]["run3"]["status"], "output_truncated")
            self.assertIsNone(report["comparison"][0]["run3"]["answer_correct"])
            self.assertEqual(report["technical_review"]["inference_requests"], 0)


if __name__ == "__main__":
    unittest.main()
