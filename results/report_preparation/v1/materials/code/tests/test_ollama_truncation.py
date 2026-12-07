"""Explicit Ollama length stops must never become scientific answer results."""
from copy import deepcopy
import fcntl
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from llm_experiments.review_ollama import review, reviewed_record, REVIEW_NAME
from llm_experiments.run import prepare, execute, read_json, write_json, summarize
from test_llm_experiments import DATA, FakeOllama


class LengthClient(FakeOllama):
    def __init__(self, content=""):
        super().__init__()
        self.content = content

    def request(self, path, payload):
        api, _ = super().request(path, payload)
        api.update(done_reason="length", eval_count=16384)
        api["message"].update(content=self.content, thinking="Retained reasoning only.")
        return api, json.dumps(api)


class OllamaTruncationTests(unittest.TestCase):
    def fixture(self, output, content="", legacy=False):
        row = next(r for r in FakeOllama().by_question.values() if r["task_type"] == "hamming")
        directory = prepare(DATA, output, run_id="sample", mode="ids", task_ids=[row["id"]])
        execute(directory, LengthClient(content))
        if legacy:
            record = json.loads((directory / "responses.jsonl").read_text())
            record["status"] = "invalid_response_format"
            (directory / "responses.jsonl").write_text(json.dumps(record) + "\n")
            rows = read_json(directory / "selected_tasks.json")["tasks"]
            write_json(directory / "summary.json", summarize(rows, [record], "finished"))
        return directory

    def test_live_length_stop_with_empty_final_preserves_raw_evidence(self):
        with tempfile.TemporaryDirectory() as output:
            directory = self.fixture(output)
            record = json.loads((directory / "responses.jsonl").read_text())
            self.assertEqual(record["status"], "output_truncated")
            self.assertIsNone(record["answer_correct"])
            self.assertEqual(record["raw_response"], "")
            self.assertEqual(record["api_response"]["done_reason"], "length")
            self.assertEqual(record["reasoning_content"], "Retained reasoning only.")
            self.assertEqual(read_json(directory / "summary.json")["overall"]["truncated_generations"], 1)

    def test_live_length_stop_even_with_valid_json_is_not_evaluated(self):
        content = '{"answer":{"distanz":0},"explanation":"Final-looking content"}'
        with tempfile.TemporaryDirectory() as output:
            directory = self.fixture(output, content)
            record = json.loads((directory / "responses.jsonl").read_text())
            self.assertTrue(record["response_schema_valid"])
            self.assertEqual(record["status"], "output_truncated")
            self.assertIsNone(record["answer_correct"])
            self.assertIsNone(record["answer_evaluation"])

    def test_offline_review_corrects_counts_without_touching_originals_or_http(self):
        with tempfile.TemporaryDirectory() as output:
            directory = self.fixture(output, legacy=True)
            originals = {p.name: p.read_bytes() for p in directory.iterdir() if p.is_file()}
            with patch("urllib.request.OpenerDirector.open", side_effect=AssertionError("No HTTP permitted")):
                report = review(directory)
                self.assertEqual(review(directory), report)
            self.assertEqual(report["inference_requests"], 0)
            self.assertEqual(report["reviewed_overall"]["truncated_generations"], 1)
            self.assertEqual(report["reviewed_overall"]["evaluable_answers"], 0)
            self.assertEqual(len(report["changes"]), 1)
            self.assertTrue(all((directory / name).read_bytes() == data for name, data in originals.items()))
            reviewed = json.loads((directory / "technical_reviews" / REVIEW_NAME / "responses.reviewed.jsonl").read_text())
            original = json.loads(originals["responses.jsonl"])
            for key in ("raw_api_body", "api_response", "reasoning_content", "raw_response", "errors", "usage"):
                self.assertEqual(reviewed[key], original[key])

    def test_ordinary_invalid_json_is_not_relabelled_by_token_count(self):
        record = {"status": "invalid_response_format", "request_completed": True,
                  "api_response": {"done": True, "done_reason": "stop", "eval_count": 16384}}
        self.assertEqual(reviewed_record(record), (record, False))

    def test_unchanged_journal_lines_remain_byte_identical(self):
        with tempfile.TemporaryDirectory() as output:
            directory = self.fixture(output, legacy=True)
            path = directory / "responses.jsonl"
            record = json.loads(path.read_bytes())
            record["api_response"]["done_reason"] = "stop"
            original = (json.dumps(record, ensure_ascii=True, separators=(", ", ":  ")) + "\n").encode()
            path.write_bytes(original)
            report = review(directory)
            self.assertEqual(report["changes"], [])
            self.assertEqual((directory / "technical_reviews" / REVIEW_NAME / "responses.reviewed.jsonl").read_bytes(), original)

    def test_timeout_is_never_converted_to_truncation(self):
        record = {"status": "request_failed", "request_completed": False,
                  "api_response": {"done": True, "done_reason": "length"}, "errors": [{"category": "timeout"}]}
        self.assertEqual(reviewed_record(record), (record, False))

    def test_review_clears_previous_scientific_score_but_preserves_content(self):
        record = {"status": "completed", "request_completed": True, "answer_correct": True,
                  "answer_evaluation": {"old": True}, "answer": {"distanz": 0},
                  "api_response": {"done": True, "done_reason": "length"}}
        before = deepcopy(record)
        result, changed = reviewed_record(record)
        self.assertTrue(changed)
        self.assertEqual(record, before)
        self.assertIsNone(result["answer_correct"])
        self.assertIsNone(result["answer_evaluation"])
        self.assertEqual(result["answer"], record["answer"])

    def test_changed_source_or_review_output_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as output:
            directory = self.fixture(output, legacy=True)
            review(directory)
            response = directory / "technical_reviews" / REVIEW_NAME / "responses.reviewed.jsonl"
            response.write_text('tampered')
            with self.assertRaisesRegex(ValueError, "output hash mismatch"):
                review(directory)
        with tempfile.TemporaryDirectory() as output:
            directory = self.fixture(output, legacy=True)
            review(directory)
            summary = directory / "summary.json"
            summary.write_text(summary.read_text() + "\n")
            with self.assertRaisesRegex(ValueError, "different inputs"):
                review(directory)

    def test_active_or_incomplete_run_is_rejected(self):
        with tempfile.TemporaryDirectory() as output:
            directory = self.fixture(output)
            marker = directory / "active_request.json"
            marker.write_text('{}')
            with self.assertRaisesRegex(ValueError, "marker"):
                review(directory)
            marker.unlink()
            (directory / "responses.jsonl").write_text('')
            with self.assertRaisesRegex(ValueError, "terminal result"):
                review(directory)

    def test_locked_run_is_rejected(self):
        with tempfile.TemporaryDirectory() as output:
            directory = self.fixture(output)
            with (directory / "run.lock").open("rb") as stream:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with self.assertRaisesRegex(ValueError, "locked"):
                    review(directory)


if __name__ == "__main__":
    unittest.main()
