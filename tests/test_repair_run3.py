"""Offline repair tests: select by evidence, bound retries, preserve completed data."""
from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from llm_experiments.backends import LMStudioBackend
from llm_experiments.repair_run3 import (DEFAULT_RUN, prepare_repair, execute_repair,
                                         inspect_response, line_map, records)
from llm_experiments.run import read_json
from llm_experiments.review_controlled import review
from test_lmstudio_native import NativeClient


def original_run():
    backup = DEFAULT_RUN / "retry_backup/before_budget_repair"
    return backup if backup.is_dir() else DEFAULT_RUN


class RepairTests(unittest.TestCase):
    def copy_run(self, temporary):
        destination = Path(temporary) / "run3"
        shutil.copytree(original_run(), destination, ignore=shutil.ignore_patterns(
            "retry_backup", "retry_attempts", "repair_revisions", "repair_manifest.json",
            "active_revision.json", "active_retry_request.json", "manifest.json", "backup_manifest.json"))
        return destination

    def fake_backend(self, directory, truncated=False):
        info = read_json(directory / "config.json")["model_metadata"]
        def transform(api):
            api["output"].insert(0, {"type": "reasoning", "content": "Separate diagnostic reasoning"})
            api["stats"]["reasoning_output_tokens"] = 10
        class Client(NativeClient):
            def metadata(self, model=None, discovery=None):
                return deepcopy(info)
            def request(self, path, payload=None, *, origin=False):
                api, raw = super().request(path, payload, origin=origin)
                if path == "/api/v1/chat" and truncated:
                    api["output"] = [{"type": "reasoning", "content": "Still reasoning"}]
                    api["stats"].update(total_output_tokens=payload["max_output_tokens"] - 1,
                                        reasoning_output_tokens=payload["max_output_tokens"] - 2)
                    raw = json.dumps(api)
                return api, raw
        client = Client(transform)
        return LMStudioBackend(client), client

    def test_inspection_never_equates_all_parse_errors_with_truncation(self):
        record = records(original_run() / "responses.jsonl")[0]
        self.assertEqual(inspect_response(record, 4096)["classification"], "truncated")
        changed = deepcopy(record)
        changed["usage"].update(output_tokens=20, reasoning_tokens=10)
        changed["raw_response"] = "malformed JSON"
        self.assertEqual(inspect_response(changed, 4096)["classification"], "other_failure")
        changed["request_completed"] = False
        changed["status"] = "ambiguous_reasoning_output"
        self.assertEqual(inspect_response(changed, 4096)["classification"], "uncertain")

    def test_original_uniform_budget_review_cannot_overwrite_repaired_results(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / "repair_manifest.json").write_text('{}')
            with self.assertRaisesRegex(ValueError, "must not overwrite repaired artifacts"):
                review(directory)

    def test_only_three_retry_and_completed_records_and_templates_are_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.copy_run(temporary)
            before = line_map(directory / "responses.jsonl")
            before_templates = line_map(directory / "run3_assessments.v1.1.jsonl")
            plan = prepare_repair(directory)
            self.assertEqual(len(plan["eligible_task_ids"]), 3)
            backend, client = self.fake_backend(directory)
            with redirect_stdout(io.StringIO()):
                summary = execute_repair(directory, backend)
            self.assertEqual(len(client.native_calls), 3)
            self.assertEqual(summary["overall"]["recorded"], 7)
            after = line_map(directory / "responses.jsonl")
            after_templates = line_map(directory / "run3_assessments.v1.1.jsonl")
            for ident in before.keys() - set(plan["eligible_task_ids"]):
                self.assertEqual(after[ident], before[ident])
                self.assertEqual(after_templates[ident], before_templates[ident])
            for call in client.native_calls:
                self.assertEqual(call["max_output_tokens"], 8192)
                self.assertEqual(call["context_length"], 12288)
                self.assertEqual(call["reasoning"], "on")
            active = {r["task_id"]: r for r in records(directory / "responses.jsonl")}
            for ident in plan["eligible_task_ids"]:
                self.assertTrue(active[ident]["answer_correct"])
                self.assertEqual(active[ident]["retry"]["attempts_total"], 2)
                self.assertEqual(active[ident]["explanation_assessment"], None)
                annotation = json.loads(after_templates[ident])
                self.assertTrue(all(i["status"] in (None, "Not applicable") for i in annotation["criterion_assessments"].values()))
            execute_repair(directory, backend)
            self.assertEqual(len(client.native_calls), 3)
            self.assertEqual(line_map(directory / "retry_backup/before_budget_repair/responses.jsonl"), before)
            with self.assertRaisesRegex(ValueError, "already prepared"):
                prepare_repair(directory)

    def test_at_most_one_larger_retry_and_interrupted_marker_blocks_dispatch(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.copy_run(temporary)
            prepare_repair(directory)
            backend, client = self.fake_backend(directory, truncated=True)
            marker = directory / "active_retry_request.json"
            marker.write_text('{}')
            with self.assertRaisesRegex(ValueError, "interrupted retry marker"):
                execute_repair(directory, backend)
            self.assertEqual(client.native_calls, [])
            marker.unlink()
            with redirect_stdout(io.StringIO()):
                execute_repair(directory, backend)
            self.assertEqual(len(client.native_calls), 6)
            self.assertEqual([c["max_output_tokens"] for c in client.native_calls], [8192, 12288] * 3)
            for ident in read_json(directory / "repair_manifest.json")["eligible_task_ids"]:
                row = next(r for r in records(directory / "responses.jsonl") if r["task_id"] == ident)
                self.assertEqual(row["status"], "output_truncated")
                self.assertIsNone(row["answer_correct"])
                self.assertEqual(row["retry"]["attempts_total"], 3)

    def test_non_budget_parse_failure_does_not_trigger_a_larger_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = self.copy_run(temporary)
            prepare_repair(directory)
            backend, client = self.fake_backend(directory)
            def malformed(api):
                api["output"] = [{"type": "reasoning", "content": "Separate trace"},
                                 {"type": "message", "content": "not JSON"}]
                api["stats"]["reasoning_output_tokens"] = 10
            client.transform = malformed
            with redirect_stdout(io.StringIO()):
                execute_repair(directory, backend)
            self.assertEqual(len(client.native_calls), 3)
            manifest = read_json(directory / "repair_manifest.json")
            self.assertTrue(all(len(a) == 1 and a[0]["inspection"]["classification"] == "other_failure"
                                for a in manifest["attempts"].values()))


if __name__ == "__main__":
    unittest.main()
