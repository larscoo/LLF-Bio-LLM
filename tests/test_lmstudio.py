"""Offline LM Studio tests; every model/API response is mocked."""
from contextlib import redirect_stderr
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from llm_experiments.backends import LMStudioBackend, OllamaBackend, BackendResponse
from llm_experiments.check_backend import check
from llm_experiments.http_client import BackendError
from llm_experiments.lmstudio import LMStudioClient, thinking_configuration
from llm_experiments.run import ROOT, PROMPT_FILE, prepare, execute, read_json
from llm_experiments.schema import parse_response

DATA = ROOT / "datasets/pilot_v2"
MODEL = "qwen/qwen3-8b"
NATIVE = {"type": "llm", "key": MODEL, "display_name": "Qwen3 8B", "architecture": "qwen3",
          "quantization": {"name": "4bit", "bits_per_weight": 4}, "format": "mlx", "size_bytes": 4623961222,
          "loaded_instances": [{"id": MODEL, "config": {"context_length": 8192}}],
          "capabilities": {"reasoning": {"allowed_options": ["off", "on"], "default": "on"}},
          "selected_variant": MODEL + "@4bit"}


class FakeLMStudio(LMStudioClient):
    def __init__(self, models=None, overrides=None):
        super().__init__()
        self.models = [{"id": MODEL, "object": "model"}] if models is None else models
        self.native = {"models": [deepcopy(NATIVE)]}
        self.overrides, self.calls = overrides or {}, []
        full = [json.loads(line) for line in (DATA / "dataset.jsonl").read_text().splitlines()]
        self.by_question = {r["question"]: r for r in full}

    def metadata(self, model=None, discovery=None):
        with patch("llm_experiments.lmstudio.local_installation", return_value={"app_version": {"value": "mock-app", "server_confirmed": False}}):
            return super().metadata(model, discovery)

    def request(self, path, payload=None, *, origin=False):
        self.calls.append((path, deepcopy(payload)))
        if path == "/models":
            return {"data": self.models}, json.dumps({"data": self.models})
        if path == "/api/v1/models":
            return deepcopy(self.native), json.dumps(self.native)
        if path != "/chat/completions":
            raise AssertionError("Unexpected endpoint: " + path)
        row = self.by_question[payload["messages"][1]["content"]]
        value = self.overrides.get(row["task_type"], {"answer": row["gold_answer"], "explanation": "  Justification.\nKeep exact text.  "})
        if isinstance(value, BaseException):
            raise value
        content = value if isinstance(value, str) else json.dumps(value)
        api = {"model": MODEL, "choices": [{"finish_reason": "stop", "message": {
            "role": "assistant", "content": content, "reasoning_content": "Separate reasoning; not the explanation."}}],
            "usage": {"prompt_tokens": 111, "completion_tokens": 42}}
        return api, json.dumps(api)

    @property
    def chat_calls(self):
        return [payload for path, payload in self.calls if path == "/chat/completions"]


class LMStudioDiscoveryTests(unittest.TestCase):
    def test_one_suitable_model_discovered_embedding_excluded(self):
        client = FakeLMStudio(models=[{"id": MODEL}, {"id": "embedding"}])
        client.native["models"].append({"key": "embedding", "type": "embedding"})
        info = client.metadata()
        self.assertEqual(info["model"], MODEL)
        self.assertEqual(info["quantization"], "4bit")
        self.assertIsNone(info["digest"])
        self.assertIsNone(info["backend_version"])
        self.assertEqual(info["file_metadata"]["format"], "mlx")
        self.assertEqual(client.chat_calls, [])

    def test_no_models(self):
        with self.assertRaisesRegex(ValueError, "No language model"):
            FakeLMStudio(models=[]).metadata()

    def test_multiple_models_require_explicit_selection(self):
        client = FakeLMStudio(models=[{"id": MODEL}, {"id": "qwen3-14b"}])
        with self.assertRaisesRegex(ValueError, "Multiple models"):
            client.metadata()
        self.assertEqual(client.metadata(MODEL)["model"], MODEL)
        with self.assertRaisesRegex(ValueError, "unavailable"):
            client.metadata("qwen3:8b")

    def test_native_api_absent_does_not_invent_metadata(self):
        client = LMStudioClient()
        with patch.object(client, "request", side_effect=[({"data": [{"id": MODEL}]}, "{}"), BackendError("not found", "http", http_status=404)]), patch("llm_experiments.lmstudio.local_installation", return_value={}):
            info = client.metadata()
        self.assertIsNone(info["quantization"])
        self.assertIsNone(info["digest"])
        self.assertEqual(len(info["discovery_errors"]), 1)
        self.assertEqual(thinking_configuration(info, "false")["verification"], "unverified")

    def test_readonly_check_and_ambiguous_selection_report(self):
        params = {"backend": "lmstudio", "endpoint": "http://127.0.0.1:1234/v1", "timeout": 5,
                  "model": MODEL, "temperature": 0, "seed": 42, "max_tokens": 1024, "context_size": 8192, "thinking": "false"}
        client = FakeLMStudio()
        with patch("llm_experiments.check_backend.create_backend", return_value=LMStudioBackend(client)):
            report = check(params)
        self.assertTrue(report["reachable"])
        self.assertEqual(report["selected_model"], MODEL)
        self.assertFalse(report["inference_performed"])
        self.assertEqual(client.chat_calls, [])
        client = FakeLMStudio(models=[{"id": MODEL}, {"id": "other"}])
        with patch("llm_experiments.check_backend.create_backend", return_value=LMStudioBackend(client)):
            report = check({**params, "model": None})
        self.assertTrue(report["reachable"])
        self.assertIn("Multiple models", report["error"]["message"])
        self.assertEqual(len(report["available_models"]), 2)

    def test_connection_and_timeout_without_server(self):
        for error in (TimeoutError("timeout"), OSError("connection refused")):
            client = LMStudioClient()
            with patch.object(client.opener, "open", side_effect=error):
                with self.assertRaises(BackendError) as context:
                    client.discover()
                self.assertEqual(context.exception.category, "timeout" if isinstance(error, TimeoutError) else "transport")


class LMStudioRunnerTests(unittest.TestCase):
    def prepare(self, directory, **extra):
        return prepare(DATA, directory, run_id="lm-smoke", parameters={"backend": "lmstudio", "lmstudio_api": "openai", "model": MODEL, **extra})

    def run_quiet(self, directory, client):
        with redirect_stderr(io.StringIO()):
            return execute(directory, client)

    def rows(self, directory):
        return [json.loads(line) for line in (directory / "responses.jsonl").read_text().splitlines()]

    def test_success_same_prompt_raw_reasoning_and_metadata(self):
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in DATA.iterdir() if p.is_file()}
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            client = FakeLMStudio()
            warning = io.StringIO()
            with redirect_stderr(warning):
                summary = execute(directory, client)
            self.assertIn("UNVERIFIED", warning.getvalue())
            self.assertEqual(summary["overall"]["correct_final_answers"], 7)
            selected = read_json(directory / "selected_tasks.json")["tasks"]
            for row, call, result in zip(selected, client.chat_calls, self.rows(directory)):
                self.assertEqual(call["messages"], [{"role": "system", "content": PROMPT_FILE.read_text()}, {"role": "user", "content": row["question"]}])
                self.assertEqual(call["model"], MODEL)
                self.assertNotIn("think", call)
                self.assertNotIn("chat_template_kwargs", call)
                self.assertNotIn("response_format", call)
                self.assertNotIn("num_ctx", call)
                self.assertEqual(result["explanation"], "  Justification.\nKeep exact text.  ")
                self.assertEqual(result["reasoning_content"], "Separate reasoning; not the explanation.")
                self.assertEqual(result["raw_response"], result["api_response"]["choices"][0]["message"]["content"])
                self.assertEqual(result["usage"]["input_tokens"], 111)
                self.assertEqual(result["usage"]["output_tokens"], 42)
                self.assertEqual(result["backend"], "lmstudio")
                self.assertEqual(result["model"], MODEL)
                self.assertIsNone(result["explanation_assessment"])
            config = read_json(directory / "config.json")
            self.assertEqual(config["resolved_model"], MODEL)
            self.assertEqual(config["effective_configuration"]["thinking"]["verification"], "unverified")
            self.assertEqual(config["effective_configuration"]["observed_parameters"]["loaded_context_sizes_at_preflight"], [8192])
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before})

    def test_invalid_model_outputs_shared_parser(self):
        cases = ("```json\n{}\n```", {"answer": {}, "explanation": "x"},
                 {"answer": {"rna": 2}, "explanation": "x"}, {"answer": {"rna": "A"}, "explanation": " "})
        for output in cases:
            with self.subTest(output=output), tempfile.TemporaryDirectory() as temporary:
                directory = self.prepare(temporary)
                self.run_quiet(directory, FakeLMStudio(overrides={"transkription": output}))
                result = self.rows(directory)[0]
                expected = parse_response(output if isinstance(output, str) else json.dumps(output), "transkription")
                self.assertEqual(result["status"], expected["status"])
                self.assertEqual(result["parsed_response"], expected["parsed_response"])
                self.assertIsNone(result["answer_correct"])
                self.assertEqual(len(self.rows(directory)), 7)

    def test_api_failure_timeout_and_error_body_preserved(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            client = FakeLMStudio(overrides={"hamming": BackendError("timeout", "timeout"),
                "translation": BackendError("bad API", "http", '{"error":"unsupported seed"}', 400)})
            summary = self.run_quiet(directory, client)
            self.assertEqual(summary["overall"]["failed_requests"], 2)
            self.assertEqual(len(client.chat_calls), 7)
            self.assertEqual(self.rows(directory)[2]["raw_api_body"], '{"error":"unsupported seed"}')
            self.assertEqual(summary["unsupported_parameters_reported_by_server"], ["seed"])

    def test_unverified_thinking_can_block_requests(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary, require_verified_thinking=True)
            client = FakeLMStudio()
            summary = self.run_quiet(directory, client)
            self.assertEqual(summary["execution_status"], "configuration_failed")
            self.assertIn("unverified", summary["configuration_error"])
            self.assertEqual(client.chat_calls, [])

    def test_optional_structured_output_and_discovery(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary, model=None, structured_output="schema")
            client = FakeLMStudio()
            self.run_quiet(directory, client)
            self.assertEqual(read_json(directory / "config.json")["resolved_model"], MODEL)
            for call in client.chat_calls:
                self.assertEqual(call["response_format"]["type"], "json_schema")
                self.assertEqual(set(call["response_format"]["json_schema"]["schema"]["properties"]), {"answer", "explanation"})

    def test_resume_no_duplicates_and_model_metadata_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            first = FakeLMStudio(overrides={"alignment": KeyboardInterrupt()})
            with self.assertRaises(KeyboardInterrupt):
                self.run_quiet(directory, first)
            second = FakeLMStudio()
            summary = self.run_quiet(directory, second)
            self.assertEqual(len(second.chat_calls), 2)
            self.assertEqual(summary["overall"]["correct_final_answers"], 6)
            self.assertEqual(len({r["task_id"] for r in self.rows(directory)}), 7)
            third = FakeLMStudio()
            self.run_quiet(directory, third)
            self.assertEqual(third.chat_calls, [])

    def test_common_internal_reply_and_backend_independent_scientific_results(self):
        # Reuse the old mock transport as an Ollama test double; all scientific
        # results still pass through the same runner and benchmark evaluator.
        class FakeOllama:
            def metadata(self, model):
                return {"model": model, "digest": "ollama-digest", "show": {"thinking": {"values": [False, True]}}, "ollama_version": "mock"}
            def request(self, path, payload):
                row = reference.by_question[payload["messages"][1]["content"]]
                api = {"done": True, "model": "qwen3:8b", "message": {"content": json.dumps({"answer": row["gold_answer"], "explanation": "  Justification.\nKeep exact text.  "})}}
                return api, json.dumps(api)
        reference = FakeLMStudio()
        with tempfile.TemporaryDirectory() as temporary:
            lm = self.prepare(Path(temporary) / "lm")
            ollama = prepare(DATA, Path(temporary) / "ollama", run_id="ollama-smoke")
            self.run_quiet(lm, reference)
            execute(ollama, FakeOllama())
            for left, right in zip(self.rows(lm), self.rows(ollama)):
                for field in ("task_id", "parsed_response", "format_valid", "answer_correct", "answer_evaluation", "explanation", "explanation_assessment"):
                    self.assertEqual(left[field], right[field], field)
            info = reference.metadata(MODEL)
            backend = LMStudioBackend(reference)
            backend.info = info
            params = read_json(lm / "config.json")["parameters"]
            row = read_json(lm / "selected_tasks.json")["tasks"][0]
            reply = backend.generate([{"role": "system", "content": PROMPT_FILE.read_text()}, {"role": "user", "content": row["question"]}], params, backend.configuration(params, info), row["task_type"])
            self.assertIsInstance(reply, BackendResponse)
            self.assertEqual(reply.request_status, "completed")


if __name__ == "__main__":
    unittest.main()
