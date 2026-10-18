"""Offline tests only: no running Ollama, downloaded model or real inference."""
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from llm_experiments.schema import parse_response, response_schema, ANSWER_FIELDS
from llm_experiments.selection import load_dataset, select
from llm_experiments.ollama import OllamaClient, OllamaError, resolve_thinking
from llm_experiments.run import prepare, execute, read_json, evaluate_answer, request_payload, summarize, PROMPT_FILE, ROOT, write_json

DATA = ROOT / "datasets/pilot_v2"


def metadata():
    return {"model": "qwen3:8b", "digest": "mock-immutable-digest", "quantization": "Q4_K_M",
            "ollama_version": "mock-version", "show": {"thinking": {"values": [False, True], "default": True}},
            "tag": {}, "discovery_errors": []}


class FakeOllama:
    def __init__(self, overrides=None):
        self.calls = []
        self.overrides = overrides or {}
        self.info = metadata()
        full = [json.loads(line) for line in (DATA / "dataset.jsonl").read_text().splitlines()]
        self.by_question = {r["question"]: r for r in full}

    def metadata(self, model):
        return self.info

    def request(self, path, payload):
        self.calls.append(deepcopy(payload))
        row = self.by_question[payload["messages"][1]["content"]]
        value = self.overrides.get(row["task_type"], {"answer": row["gold_answer"], "explanation": "  Scientific explanation.\nPreserve this spacing.  "})
        if isinstance(value, BaseException):
            raise value
        content = value if isinstance(value, str) else json.dumps(value)
        api = {"model": "qwen3:8b", "done": True, "message": {"role": "assistant", "content": content},
               "prompt_eval_count": 123, "eval_count": 50, "total_duration": 5000000, "done_reason": "stop"}
        return api, json.dumps(api)


class ResponseSchemaTests(unittest.TestCase):
    def test_valid_types_and_explanation_preservation(self):
        answers = {"transkription": {"rna": "AUG"}, "hamming": {"distanz": 2}, "translation": {"protein": ""},
                   "motivsuche": {"positionen": []}, "alignment": {"score": -1, "alignment_1": "AA", "alignment_2": "A-"},
                   "phylo_distanz": {"distanz": 2.5}, "phylo_verwandtschaft": {"naeher_mit": None}}
        for kind, answer in answers.items():
            explanation = "  A scientific claim.\nAnother line: α.  "
            result = parse_response(json.dumps({"answer": answer, "explanation": explanation}), kind)
            self.assertTrue(result["response_schema_valid"])
            self.assertEqual(result["parsed_response"]["explanation"], explanation)
            self.assertEqual(set(response_schema(kind)["properties"]), {"answer", "explanation"})

    def test_malformed_json_never_repaired(self):
        valid = '{"answer":{"distanz":2},"explanation":"x"}'
        for raw in ("```json\n" + valid + "\n```", "Here is " + valid, valid + " text", "{", "", '{"answer":NaN,"explanation":"x"}',
                    '{"answer":{"distanz":1e999},"explanation":"x"}', '{"answer":{},"answer":{},"explanation":"x"}'):
            with self.subTest(raw=raw):
                r = parse_response(raw, "hamming")
                self.assertFalse(r["json_valid"])
                self.assertEqual(r["errors"][0]["stage"], "parsing")

    def test_outer_keys_and_types(self):
        for value in (None, [], {}, {"answer": {}}, {"answer": {}, "explanation": "x", "extra": 1},
                      {"answer": "bad", "explanation": "x"}, {"answer": {}, "explanation": 1}):
            r = parse_response(json.dumps(value), "transkription")
            self.assertTrue(r["json_valid"])
            self.assertFalse(r["format_valid"])
            self.assertEqual(r["errors"][0]["stage"], "outer_schema")

    def test_answer_schemas_strict_types(self):
        cases = [("transkription", {"rna": 1}), ("hamming", {"distanz": True}), ("hamming", {"distanz": 2.0}),
                 ("hamming", {"distanz": -1}), ("translation", {"protein": None}), ("motivsuche", {"positionen": [0]}),
                 ("motivsuche", {"positionen": [True]}), ("alignment", {"score": 1, "alignment_1": "A"}),
                 ("phylo_distanz", {"distanz": "1"}), ("phylo_verwandtschaft", {"naeher_mit": False}),
                 ("transkription", {"rna": "AUG", "extra": 1})]
        for kind, answer in cases:
            r = parse_response(json.dumps({"answer": answer, "explanation": "x"}), kind)
            self.assertEqual(r["status"], "invalid_answer_schema")

    def test_empty_explanation_is_schema_failure_not_scientific_label(self):
        for explanation in ("", " \n\t "):
            r = parse_response(json.dumps({"answer": {"distanz": 2}, "explanation": explanation}), "hamming")
            self.assertTrue(r["answer_schema_valid"])
            self.assertEqual(r["status"], "invalid_explanation_schema")
            self.assertEqual(r["parsed_response"]["explanation"], explanation)


class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, _ = load_dataset(DATA)

    def test_smoke_deterministic_and_order_independent(self):
        a, details = select(self.rows, "smoke", 42)
        b, again = select(list(reversed(self.rows)), "smoke", 42)
        self.assertEqual((a, details), (b, again))
        self.assertEqual(len(a), 7)
        self.assertEqual({r["task_type"] for r in a}, set(ANSWER_FIELDS))

    def test_stratified_21_and_difficulty_fallback(self):
        chosen, procedure = select(self.rows, "stratified", 42)
        self.assertEqual(len({r["id"] for r in chosen}), 21)
        for kind in ANSWER_FIELDS:
            self.assertEqual({r["difficulty"]["level"] for r in chosen if r["task_type"] == kind}, {"easy", "medium", "hard"})
        self.assertFalse(any(e["substitution"] for e in procedure["events"]))
        reduced = [r for r in self.rows if r["task_type"] != "hamming" or r["difficulty"]["level"] != "hard"]
        selected, procedure = select(reduced, "stratified", 42)
        substitutions = [e for e in procedure["events"] if e["substitution"]]
        self.assertEqual(len(selected), 21)
        self.assertEqual(len(substitutions), 1)
        self.assertEqual((substitutions[0]["requested_level"], substitutions[0]["selected_level"]), ("hard", "medium"))

    def test_full_and_explicit_ids(self):
        self.assertEqual(len(select(self.rows, "full")[0]), 140)
        ids = [self.rows[4]["id"], self.rows[1]["id"]]
        self.assertEqual([r["id"] for r in select(self.rows, "ids", task_ids=ids)[0]], ids)
        for invalid in ([], ["unknown"], [ids[0], ids[0]]):
            with self.assertRaises(ValueError):
                select(self.rows, "ids", task_ids=invalid)


class EvaluatorIntegrationTests(unittest.TestCase):
    def test_alternative_optima_and_score_semantics(self):
        row = {"id": "alignment-check", "task_type": "alignment", "input": {"dna_1": "AA", "dna_2": "A", "match": 1, "mismatch": -1, "luecke": -2}}
        for second in ("A-", "-A"):
            self.assertTrue(evaluate_answer(row, {"score": -1, "alignment_1": "AA", "alignment_2": second})["case"]["endantwort_korrekt"])
        self.assertFalse(evaluate_answer(row, {"score": 1, "alignment_1": "AA", "alignment_2": "A-"})["case"]["endantwort_korrekt"])

    def test_equal_relatedness_null_and_distance_tolerance(self):
        row = {"id": "tree-check", "task_type": "phylo_verwandtschaft", "input": {"newick": "(A,(B,C));", "a": "A", "b": "B", "c": "C"}}
        self.assertTrue(evaluate_answer(row, {"naeher_mit": None})["case"]["endantwort_korrekt"])
        self.assertFalse(evaluate_answer(row, {"naeher_mit": "B"})["case"]["endantwort_korrekt"])
        row = {"id": "distance-check", "task_type": "phylo_distanz", "input": {"newick": "(A:2,B:2);", "taxon_1": "A", "taxon_2": "B"}}
        self.assertTrue(evaluate_answer(row, {"distanz": 4 + 1e-13})["case"]["endantwort_korrekt"])


class OllamaClientTests(unittest.TestCase):
    def test_local_origin_only_and_no_proxy(self):
        for endpoint in ("https://example.com", "http://localhost:11434/api", "http://user@localhost:11434"):
            with self.assertRaises(ValueError):
                OllamaClient(endpoint)
        self.assertEqual(OllamaClient().endpoint, "http://localhost:11434")

    def test_timeout_http_and_malformed_api_response(self):
        client = OllamaClient(timeout=0.01)
        for error, category in ((TimeoutError("timed out"), "timeout"),
                                (urllib.error.URLError(TimeoutError()), "timeout"),
                                (urllib.error.HTTPError("url", 400, "bad", {}, io.BytesIO(b'{"error":"unsupported option"}')), "http")):
            with patch.object(client.opener, "open", side_effect=error):
                with self.assertRaises(OllamaError) as context:
                    client.request("/api/chat", {})
                self.assertEqual(context.exception.category, category)
        with patch.object(client.opener, "open") as mocked:
            mocked.return_value.__enter__.return_value.read.return_value = b'not-json'
            with self.assertRaises(OllamaError) as context:
                client.request("/api/chat", {})
            self.assertEqual(context.exception.raw_body, 'not-json')

    def test_metadata_discovery_errors_and_quantization(self):
        client = OllamaClient()
        with patch.object(client, "request", side_effect=[({"version": "test"}, "{}"),
                ({"models": [{"name": "qwen3:8b", "digest": "abc", "details": {"quantization_level": "Q4_K_M"}}]}, "{}"),
                OllamaError("show failed")]):
            info = client.metadata("qwen3:8b")
        self.assertEqual(info["digest"], "abc")
        self.assertEqual(info["quantization"], "Q4_K_M")
        self.assertEqual(len(info["discovery_errors"]), 1)

    def test_thinking_controls_models_and_legacy(self):
        self.assertFalse(resolve_thinking(metadata(), "false")["value"])
        info = metadata()
        info["show"] = {"thinking": {"values": ["low", "high"], "default": "low"}}
        with self.assertRaises(ValueError):
            resolve_thinking(info, "false")
        self.assertEqual(resolve_thinking(info, "auto")["effective"], "low")
        info["show"] = {"capabilities": ["completion"]}
        self.assertFalse(resolve_thinking(info, "false")["sent"])
        info["show"] = {"capabilities": ["completion", "thinking"], "details": {"family": "qwen3"}}
        self.assertFalse(resolve_thinking(info, "false")["value"])
        info["model"], info["show"] = "unknown", {}
        with self.assertRaises(ValueError):
            resolve_thinking(info, "false")


class RunnerTests(unittest.TestCase):
    def prepare(self, directory):
        return prepare(DATA, directory, run_id="mock-smoke")

    def results(self, directory):
        return [json.loads(line) for line in (directory / "responses.jsonl").read_text().splitlines()]

    def test_successful_run_metadata_no_leakage_and_dataset_unchanged(self):
        hashes = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in DATA.iterdir() if p.is_file()}
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            config = read_json(directory / "config.json")
            selected = read_json(directory / "selected_tasks.json")["tasks"]
            client = FakeOllama()
            summary = execute(directory, client)
            self.assertEqual(summary["overall"]["correct_final_answers"], 7)
            self.assertEqual(summary["overall"]["accuracy_among_evaluable"], 1)
            self.assertEqual(len(client.calls), 7)
            for call, row, result in zip(client.calls, selected, self.results(directory)):
                self.assertEqual(call["messages"], [{"role": "system", "content": PROMPT_FILE.read_text()}, {"role": "user", "content": row["question"]}])
                self.assertEqual(set(call), {"model", "stream", "messages", "options", "think"})
                self.assertFalse(call["think"])
                self.assertEqual(result["explanation"], "  Scientific explanation.\nPreserve this spacing.  ")
                self.assertIsNone(result["explanation_assessment"])
                self.assertEqual(result["usage"]["eval_count"], 50)
                self.assertEqual(result["raw_response"], result["api_response"]["message"]["content"])
            saved = read_json(directory / "config.json")
            self.assertEqual(saved["model_metadata"]["digest"], "mock-immutable-digest")
            self.assertEqual(config["prompt"]["sha256"], hashlib.sha256(PROMPT_FILE.read_bytes()).hexdigest())
            self.assertEqual(saved["parameters"]["temperature"], 0)
            self.assertEqual(saved["response_schema_version"], "1.0")
            with self.assertRaises(FileExistsError):
                self.prepare(temporary)
        self.assertEqual(hashes, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in hashes})

    def test_failed_and_invalid_outputs_recorded_without_repair(self):
        overrides = {"hamming": OllamaError("timed out", "timeout"), "translation": OllamaError("API failed", "http", "server error", 500),
                     "motivsuche": "```json\n{}\n```", "alignment": {"answer": {"score": "wrong"}, "explanation": "x"},
                     "phylo_distanz": {"answer": {"distanz": 3}, "explanation": "x", "extra": 1},
                     "phylo_verwandtschaft": {"answer": {"naeher_mit": None}, "explanation": " "}}
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            client = FakeOllama(overrides)
            summary = execute(directory, client)["overall"]
            results = self.results(directory)
            self.assertEqual(len(results), 7)
            self.assertEqual(summary["failed_requests"], 2)
            self.assertEqual(summary["completed_model_requests"], 5)
            self.assertEqual(summary["valid_json_responses"], 4)
            self.assertEqual(summary["evaluable_answers"], 1)
            self.assertEqual(summary["overall_final_answer_success_rate"], 1 / 7)
            for result in results[1:]:
                self.assertIsNone(result["answer_correct"])
                self.assertIsNone(result["explanation_assessment"])
            self.assertEqual(next(r for r in results if r["task_type"] == "motivsuche")["raw_response"], overrides["motivsuche"])
            self.assertEqual(next(r for r in results if r["task_type"] == "translation")["raw_api_body"], "server error")

    def test_valid_but_incorrect_is_separate_from_format_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            execute(directory, FakeOllama({"transkription": {"answer": {"rna": "WRONG"}, "explanation": "x"}}))
            result = self.results(directory)[0]
            self.assertEqual(result["status"], "completed")
            self.assertFalse(result["answer_correct"])
            self.assertTrue(result["response_schema_valid"])

    def test_resume_skips_all_recorded_requests_and_handles_unknown_inflight(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            interrupted = FakeOllama({"alignment": KeyboardInterrupt()})
            with self.assertRaises(KeyboardInterrupt):
                execute(directory, interrupted)
            self.assertEqual(len(interrupted.calls), 5)
            self.assertEqual(len(self.results(directory)), 4)
            resumed = FakeOllama()
            summary = execute(directory, resumed)["overall"]
            self.assertEqual(len(resumed.calls), 2)
            self.assertEqual(summary["recorded"], 7)
            self.assertEqual(summary["failed_requests"], 1)
            self.assertEqual(summary["correct_final_answers"], 6)
            final = FakeOllama()
            execute(directory, final)
            self.assertEqual(final.calls, [])
            self.assertEqual(len(self.results(directory)), 7)
            self.assertEqual(len({r["task_id"] for r in self.results(directory)}), 7)

    def test_unsupported_config_recorded_without_requests(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            client = FakeOllama()
            client.info["show"] = {"thinking": {"values": ["low", "high"], "default": "low"}}
            summary = execute(directory, client)
            self.assertEqual(summary["execution_status"], "configuration_failed")
            self.assertEqual(client.calls, [])
            self.assertEqual(summary["overall"]["pending"], 7)

    def test_summary_without_evaluable_responses(self):
        rows, _ = load_dataset(DATA)
        summary = summarize(rows[:1], [], "prepared")
        self.assertIsNone(summary["overall"]["accuracy_among_evaluable"])
        self.assertEqual(summary["overall"]["pending"], 1)
        self.assertIsNone(summary["explanation_metrics"])

    def test_resume_refuses_changed_model_and_duplicate_journal(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            with self.assertRaises(KeyboardInterrupt):
                execute(directory, FakeOllama({"alignment": KeyboardInterrupt()}))
            changed = FakeOllama()
            changed.info["digest"] = "different-digest"
            self.assertEqual(execute(directory, changed)["execution_status"], "configuration_failed")
            self.assertEqual(changed.calls, [])
            path = directory / "responses.jsonl"
            with path.open("a") as stream:
                stream.write(path.read_text().splitlines()[0] + "\n")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                execute(directory, FakeOllama())

    def test_unsupported_option_failure_is_explicit_without_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            client = FakeOllama({"hamming": OllamaError("bad request", "http", '{"error":"unsupported option seed"}', 400)})
            summary = execute(directory, client)
            self.assertEqual(len(client.calls), 7)
            self.assertEqual(summary["unsupported_parameters_reported_by_server"], ["seed"])

    def test_incomplete_api_message_and_strict_journal_resume(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            client = FakeOllama()
            with patch.object(client, "request", return_value=({"done": False, "message": {"content": "partial"}}, '{"done":false}')):
                summary = execute(directory, client)
            self.assertEqual(summary["overall"]["failed_requests"], 7)
            with (directory / "responses.jsonl").open("a") as stream:
                stream.write('{"task_id":')
            with self.assertRaises(ValueError):
                execute(directory, FakeOllama())

    def test_prepare_cli_never_calls_ollama(self):
        with tempfile.TemporaryDirectory() as temporary:
            command = [sys.executable, "-m", "llm_experiments.run", "--prepare-only", "--selection", "stratified", "--dataset", str(DATA), "--runs-dir", temporary, "--run-id", "offline"]
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("no Ollama requests", result.stdout)
            run = Path(temporary) / "offline"
            self.assertEqual(len(read_json(run / "selected_tasks.json")["tasks"]), 21)
            self.assertEqual((run / "responses.jsonl").read_text(), "")

    def test_resume_refuses_modified_request_configuration(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.prepare(temporary)
            config = read_json(directory / "config.json")
            config["parameters"]["temperature"] = 0.5
            write_json(directory / "config.json", config)
            client = FakeOllama()
            with self.assertRaisesRegex(ValueError, "configuration or prompt hash"):
                execute(directory, client)
            self.assertEqual(client.calls, [])


if __name__ == "__main__":
    unittest.main()
