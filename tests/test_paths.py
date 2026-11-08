"""Relocation must preserve provenance and reject changed or ambiguous inputs."""
from copy import deepcopy
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest

from llm_experiments.paths import resolve_dataset, resolve_recorded_file
from llm_experiments.controlled_pilot import prepare_controlled, write_comparison
from llm_experiments.run import ROOT, read_json, write_json


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class DatasetPathTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.dataset = self.root / "datasets" / "renamed"
        self.dataset.mkdir(parents=True)
        (self.dataset / "dataset.jsonl").write_text('{"id": "example"}\n')
        (self.dataset / "manifest.json").write_text('{}\n')
        self.metadata = {"directory": str(self.root / "old-mac" / "pilot_v3"),
                         "manifest_sha256": sha(self.dataset / "manifest.json"),
                         "files_sha256": {"dataset.jsonl": sha(self.dataset / "dataset.jsonl")}}

    def test_relocated_renamed_dataset_matches_all_hashes_without_mutation(self):
        before = deepcopy(self.metadata)
        files = {p.name: p.read_bytes() for p in self.dataset.iterdir()}
        self.assertEqual(resolve_dataset(self.metadata, self.root), self.dataset.resolve())
        self.assertEqual(self.metadata, before)
        self.assertEqual(files, {p.name: p.read_bytes() for p in self.dataset.iterdir()})

    def test_relative_recorded_path_is_relative_to_repository(self):
        self.metadata["directory"] = "datasets/renamed"
        self.assertEqual(resolve_dataset(self.metadata, self.root), self.dataset.resolve())

    def test_existing_changed_recorded_dataset_never_falls_back(self):
        recorded = Path(self.metadata["directory"])
        shutil.copytree(self.dataset, recorded)
        (recorded / "dataset.jsonl").write_text('changed')
        with self.assertRaisesRegex(ValueError, "Recorded dataset hash mismatch"):
            resolve_dataset(self.metadata, self.root)

    def test_changed_manifest_or_data_file_is_rejected(self):
        for name in ("manifest.json", "dataset.jsonl"):
            path = self.dataset / name
            content = path.read_bytes()
            path.write_text('changed')
            with self.assertRaisesRegex(ValueError, "found 0"):
                resolve_dataset(self.metadata, self.root)
            path.write_bytes(content)

    def test_multiple_matching_copies_are_ambiguous(self):
        shutil.copytree(self.dataset, self.root / "datasets" / "duplicate")
        with self.assertRaisesRegex(ValueError, "found 2"):
            resolve_dataset(self.metadata, self.root)

    def test_missing_hashes_and_path_traversal_are_rejected(self):
        for hashes in ({}, {"../outside": "abc"}, {"/absolute": "abc"}):
            with self.assertRaises(ValueError):
                resolve_dataset({**self.metadata, "files_sha256": hashes}, self.root)

    def test_recorded_file_relocates_with_hash_and_rejects_changed_copy(self):
        target = self.root / "experiments" / "runs" / "baseline" / "config.json"
        target.parent.mkdir(parents=True)
        target.write_text('{}')
        expected = sha(target)
        recorded = self.root / "missing-mac" / "experiments" / "runs" / "baseline" / "config.json"
        self.assertEqual(resolve_recorded_file(recorded, expected, self.root), target.resolve())
        target.write_text('changed')
        with self.assertRaises(ValueError):
            resolve_recorded_file(recorded, expected, self.root)

    def test_existing_changed_file_never_falls_back(self):
        recorded = self.root / "old" / "experiments" / "config.json"
        local = self.root / "experiments" / "config.json"
        recorded.parent.mkdir(parents=True)
        local.parent.mkdir(parents=True)
        recorded.write_text('changed')
        local.write_text('{}')
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            resolve_recorded_file(recorded, sha(local), self.root)

    def test_archived_source_path_is_preferred_and_cannot_mask_corruption(self):
        relative = Path("experiments/runs/run/source_snapshot/llm_experiments/run.py")
        archived = self.root / relative
        current = self.root / "llm_experiments/run.py"
        for path in (archived, current):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('same source')
        recorded = self.root / "missing-mac" / relative
        expected = sha(archived)
        self.assertEqual(resolve_recorded_file(recorded, expected, self.root), archived.resolve())
        archived.write_text('corrupted archive')
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            resolve_recorded_file(recorded, expected, self.root)

    def test_comparison_with_moved_baseline_and_historical_inventory(self):
        with tempfile.TemporaryDirectory() as output:
            directory = prepare_controlled(runs_dir=output)
            before = (directory / "config.json").read_bytes()
            plan = read_json(directory / "comparison_plan.json")
            historical = {p: Path(p).read_bytes() for p in plan["historical_sha256"]}
            old_root = self.root / "missing-mac" / "LLF-Bio-LLM"
            def moved(path):
                return str(old_root / Path(path).relative_to(ROOT))
            plan["baseline"] = moved(plan["baseline"])
            plan["historical_sha256"] = {moved(p): value for p, value in plan["historical_sha256"].items()}
            write_json(directory / "comparison_plan.json", plan)
            plan_before = (directory / "comparison_plan.json").read_bytes()
            report = write_comparison(directory)
            self.assertEqual(report["historical_files_changed"], [])
            self.assertEqual(len(report["comparison"]), 7)
            self.assertEqual((directory / "config.json").read_bytes(), before)
            self.assertEqual((directory / "comparison_plan.json").read_bytes(), plan_before)
            self.assertTrue(all(Path(p).read_bytes() == content for p, content in historical.items()))


if __name__ == "__main__":
    unittest.main()
