"""Native reasoning controls and truncation; no live model required."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

import test_lmstudio as compatible_tests
from test_lmstudio import FakeLMStudio, MODEL
from llm_experiments.backends import LMStudioBackend
from llm_experiments.http_client import BackendError
from llm_experiments.lmstudio import thinking_configuration
from llm_experiments.run import PROMPT_FILE, read_json


class NativeClient(FakeLMStudio):
    def __init__(self, transform=None):
        super().__init__()
        self.transform = transform

    def request(self, path, payload=None, *, origin=False):
        if path != "/api/v1/chat":
            return super().request(path, payload, origin=origin)
        if not origin:
            raise AssertionError("Native chat must address the server origin")
        self.calls.append((path, deepcopy(payload)))
        row = self.by_question[payload["input"]]
        api = {"model_instance_id": MODEL, "output": [{"type": "message", "content": json.dumps({
            "answer": row["gold_answer"], "explanation": "  Explicit explanation.  "})}],
            "stats": {"input_tokens": 111, "total_output_tokens": 42, "reasoning_output_tokens": 0}}
        if self.transform:
            self.transform(api)
        return api, json.dumps(api)

    @property
    def native_calls(self):
        return [payload for path, payload in self.calls if path == "/api/v1/chat"]


class NativeTests(unittest.TestCase):
    # Reuse helpers without inheriting/rerunning the older compatible-route suite.
    prepare = compatible_tests.LMStudioRunnerTests.prepare
    run_quiet = compatible_tests.LMStudioRunnerTests.run_quiet
    rows = compatible_tests.LMStudioRunnerTests.rows

    def test_supported_control_and_response_consistency_shared_evaluator(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary, lmstudio_api="native", require_verified_thinking=True)
            client = NativeClient()
            summary = self.run_quiet(directory, client)
            self.assertEqual(summary["overall"]["correct_final_answers"], 7)
            config = read_json(directory / "config.json")
            self.assertEqual(config["effective_configuration"]["thinking"]["verification"], "supported_api_control")
            self.assertIsNone(config["effective_configuration"]["thinking"]["effective"])
            self.assertTrue(config["effective_configuration"]["unsupported_parameters"])
            selected = read_json(directory / "selected_tasks.json")["tasks"]
            for row, call, result in zip(selected, client.native_calls, self.rows(directory)):
                self.assertEqual(call["system_prompt"], PROMPT_FILE.read_text())
                self.assertEqual(call["input"], row["question"])
                self.assertEqual(call["reasoning"], "off")
                self.assertEqual(call["max_output_tokens"], 1024)
                self.assertEqual(call["context_length"], 8192)
                self.assertFalse(call["store"])
                self.assertEqual(call["integrations"], [])
                self.assertNotIn("seed", call)
                self.assertNotIn("previous_response_id", call)
                self.assertEqual(result["thinking_verification"], "supported_control_response_consistent")
                self.assertIs(result["effective_thinking"], False)
                self.assertEqual(result["requested_thinking"], "false")
                self.assertEqual(result["usage"]["reasoning_tokens"], 0)
                self.assertIsNone(result["explanation_assessment"])
                self.assertEqual(json.loads(result["raw_api_body"]), result["api_response"])

    def test_unsupported_control_and_structured_output_fail_before_generation(self):
        for option in ("missing", "off_unavailable", "structured"):
            with self.subTest(option=option), tempfile.TemporaryDirectory() as temporary:
                directory = self.prepare(temporary, lmstudio_api="native", structured_output="schema" if option == "structured" else "off")
                client = NativeClient()
                if option == "missing":
                    client.native["models"][0]["capabilities"] = {}
                if option == "off_unavailable":
                    client.native["models"][0]["capabilities"]["reasoning"]["allowed_options"] = ["on"]
                result = self.run_quiet(directory, client)
                self.assertEqual(result["execution_status"], "configuration_failed")
                self.assertEqual(client.native_calls, [])
                self.assertEqual(client.chat_calls, [])

    def test_true_and_auto_have_explicit_configuration(self):
        client = NativeClient()
        metadata = client.metadata(MODEL)
        self.assertEqual(thinking_configuration(metadata, "true", "native")["value"], "on")
        auto = thinking_configuration(metadata, "auto", "native")
        self.assertFalse(auto["sent"])
        self.assertEqual(auto["verification"], "unverified")

    def test_reasoning_contradiction_and_missing_evidence_never_claim_disabled(self):
        for mode in ("reasoning", "missing"):
            def transform(api):
                if mode == "reasoning":
                    api["stats"]["reasoning_output_tokens"] = 9
                    api["output"].insert(0, {"type": "reasoning", "content": "Separate reasoning"})
                else:
                    api["stats"].pop("reasoning_output_tokens")
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temporary:
                directory = self.prepare(temporary, lmstudio_api="native")
                self.run_quiet(directory, NativeClient(transform))
                result = self.rows(directory)[0]
                self.assertIsNone(result["effective_thinking"])
                self.assertEqual(result["thinking_verification"], "contradicted_by_response" if mode == "reasoning" else "unverified")
                self.assertEqual(result["explanation"], "  Explicit explanation.  ")
                if mode == "reasoning":
                    self.assertEqual(result["reasoning_content"], "Separate reasoning")

    def test_native_truncation_preserves_valid_partial_json_without_scoring(self):
        def transform(api):
            api["stats"].update(total_output_tokens=1024, reasoning_output_tokens=1022)
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary, lmstudio_api="native")
            summary = self.run_quiet(directory, NativeClient(transform))
            self.assertEqual(summary["overall"]["truncated_generations"], 7)
            self.assertEqual(summary["overall"]["evaluable_answers"], 0)
            for row in self.rows(directory):
                self.assertEqual(row["status"], "output_truncated")
                self.assertTrue(row["request_completed"])
                self.assertTrue(row["response_schema_valid"])
                self.assertIsNone(row["answer_correct"])
                self.assertEqual(row["usage"]["reasoning_tokens"], 1022)
                self.assertIsNone(row["backend_diagnostics"]["finish_reason"])
                self.assertEqual(row["backend_diagnostics"]["truncation_basis"], "output_token_budget_reached")
            repeated = NativeClient()
            self.run_quiet(directory, repeated)
            self.assertEqual(repeated.native_calls, [])

    def test_openai_length_empty_content_is_truncation_not_json_failure(self):
        class TruncatedClient(FakeLMStudio):
            def request(self, path, payload=None, *, origin=False):
                api, raw = super().request(path, payload, origin=origin)
                if path == "/chat/completions":
                    api["choices"][0].update(finish_reason="length")
                    api["choices"][0]["message"]["content"] = ""
                    api["usage"]["completion_tokens_details"] = {"reasoning_tokens": 1022}
                    raw = json.dumps(api)
                return api, raw
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            summary = self.run_quiet(directory, TruncatedClient())
            self.assertEqual(summary["overall"]["truncated_generations"], 7)
            for row in self.rows(directory):
                self.assertEqual(row["status"], "output_truncated")
                self.assertEqual(row["raw_response"], "")
                self.assertEqual(row["usage"]["reasoning_tokens"], 1022)
                self.assertIsNone(row["answer_correct"])
                self.assertIn('"finish_reason": "length"', row["raw_api_body"])

    def test_native_reported_length_with_empty_final_output(self):
        def transform(api):
            api["finish_reason"] = "length"
            api["output"] = [{"type": "reasoning", "content": "Preserved reasoning"}]
            api["stats"].update(total_output_tokens=1022, reasoning_output_tokens=1022)
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary, lmstudio_api="native")
            self.run_quiet(directory, NativeClient(transform))
            row = self.rows(directory)[0]
            self.assertEqual(row["status"], "output_truncated")
            self.assertEqual(row["raw_response"], "")
            self.assertEqual(row["reasoning_content"], "Preserved reasoning")
            self.assertEqual(row["backend_diagnostics"]["truncation_basis"], "reported_finish_reason")
            self.assertIsNone(row["answer_correct"])

    def test_openai_truncated_null_content_preserves_original_api(self):
        client = FakeLMStudio()
        backend = LMStudioBackend(client)
        backend.metadata(MODEL)
        api = {"model": MODEL, "choices": [{"finish_reason": "length", "message": {"content": None}}],
               "usage": {"completion_tokens_details": {"reasoning_tokens": 1022}}}
        from unittest.mock import patch
        parameters = {"lmstudio_api": "openai", "thinking": "false"}
        with patch.object(client, "request", return_value=(api, json.dumps(api))):
            response = backend.generate([], parameters, {"submitted_options": {}}, "hamming")
        self.assertEqual(response.request_status, "output_truncated")
        self.assertEqual(response.raw_response, "")
        self.assertIsNone(response.api_response["choices"][0]["message"]["content"])
        self.assertEqual(response.usage["reasoning_tokens"], 1022)

    def test_native_http_rejection_has_no_compatible_fallback_or_retry(self):
        class Rejected(NativeClient):
            def request(self, path, payload=None, *, origin=False):
                if path == "/api/v1/chat":
                    self.calls.append((path, deepcopy(payload)))
                    raise BackendError("unsupported reasoning", "http", '{"error":"unsupported reasoning"}', 400)
                return super().request(path, payload, origin=origin)
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary, lmstudio_api="native")
            client = Rejected()
            summary = self.run_quiet(directory, client)
            self.assertEqual(summary["overall"]["failed_requests"], 7)
            self.assertEqual(len(client.native_calls), 7)
            self.assertEqual(client.chat_calls, [])
            self.assertEqual(self.rows(directory)[0]["unsupported_parameters"], ["reasoning"])


if __name__ == "__main__":
    unittest.main()
