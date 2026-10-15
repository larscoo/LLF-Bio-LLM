"""Generation invariants, answer agreement, export isolation and reproducibility."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from benchmark.evaluate import evaluate
from dataset_pipeline.generate import TASK_TYPES, export, generate, validate_records
from reference_solvers.alignment import check_alignment

ROOT = Path(__file__).resolve().parents[1]


class DatasetPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = generate(per_type=24, seed=42)

    def test_seed_reproducibility_and_independent_type_streams(self):
        self.assertEqual(self.records, generate(24, 42))
        self.assertNotEqual(self.records, generate(24, 43))
        selected = generate(24, 42, ["hamming", "transkription"])
        self.assertEqual(selected, [r for r in self.records if r["task_type"] in ("hamming", "transkription")])
        self.assertEqual(generate(5, 42, ["translation"]),
                         [r for r in self.records if r["task_type"] == "translation"][:5])

    def test_counts_ids_and_unset_explanations(self):
        self.assertEqual(Counter(r["task_type"] for r in self.records), dict.fromkeys(TASK_TYPES, 24))
        self.assertEqual(len({r["id"] for r in self.records}), len(self.records))
        for r in self.records:
            self.assertIsNone(r["reference_explanation"])
            self.assertEqual(r["language"], "en")
            self.assertEqual(r["provenance"]["instance"], "synthetic")
            for heading in ("Given:", "Question:", "Return:"):
                self.assertIn(heading, r["question"])

    def test_generation_conditions_and_independent_sequence_checks(self):
        frames, strands, relation_counts = set(), set(), Counter()
        for r in self.records:
            d, a, kind = r["input"], r["gold_answer"], r["task_type"]
            if kind == "transkription":
                strands.add((d["strangtyp"], d["richtung"]))
                target = "5->3" if d["strangtyp"] == "codierend" else "3->5"
                bases = list(d["dna"])
                if d["richtung"] != target:
                    bases.reverse()
                mapping = dict(zip("ACGT", "ACGU" if d["strangtyp"] == "codierend" else "UGCA"))
                self.assertEqual(a["rna"], "".join(mapping[b] for b in bases))
            elif kind == "hamming":
                distance = sum(x != y for x, y in zip(d["dna_1"], d["dna_2"]))
                self.assertEqual(a["distanz"], distance)
                if r["generation_stratum"] == "identical":
                    self.assertEqual(distance, 0)
                elif r["generation_stratum"] == "all_different":
                    self.assertEqual(distance, len(d["dna_1"]))
                else:
                    self.assertTrue(0 < distance < len(d["dna_1"]))
            elif kind == "translation":
                frames.add(d["leseraster"])
                body = d["rna"][d["leseraster"] - 1:]
                codons = [body[i:i + 3] for i in range(0, len(body), 3)]
                stops = [i for i, c in enumerate(codons) if c in ("UAA", "UAG", "UGA")]
                if r["generation_stratum"].startswith(("terminal_stop", "stop_with_suffix")):
                    self.assertTrue(stops)
                    self.assertEqual(len(a["protein"]), stops[0])
                else:
                    self.assertFalse(stops)
                    self.assertEqual(len(a["protein"]), len(body) // 3)
            elif kind == "motivsuche":
                # Look at every possible position, allowing overlapping matches.
                expected = [i + 1 for i in range(len(d["dna"])) if d["dna"].startswith(d["motiv"], i)]
                self.assertEqual(a["positionen"], expected)
                mode = r["generation_stratum"]
                if mode == "absent":
                    self.assertEqual(expected, [])
                elif mode == "single":
                    self.assertEqual(len(expected), 1)
                elif mode == "overlapping":
                    self.assertTrue(any(y - x < len(d["motiv"]) for x, y in zip(expected, expected[1:])))
                else:
                    self.assertGreaterEqual(len(expected), 2)
            elif kind == "alignment":
                self.assertTrue(check_alignment(d["dna_1"], d["dna_2"], a["alignment_1"],
                    a["alignment_2"], a["score"], d["match"], d["mismatch"], d["luecke"])["akzeptiert"])
            elif kind == "phylo_verwandtschaft":
                outcome = "equal" if a["naeher_mit"] is None else "b" if a["naeher_mit"] == d["b"] else "c"
                self.assertEqual(r["generation_stratum"], "closer_" + outcome)
                relation_counts[outcome] += 1
                self.assertNotIn(":", d["newick"])
        self.assertEqual(len(strands), 4)
        self.assertEqual(frames, {1, 2, 3})
        self.assertEqual(relation_counts, {"b": 8, "c": 8, "equal": 8})

    def test_export_question_isolation_hashes_and_existing_evaluator(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data"
            export(self.records, path, seed=42, per_type=24)
            full = [json.loads(line) for line in (path / "dataset.jsonl").read_text().splitlines()]
            questions = [json.loads(line) for line in (path / "questions.jsonl").read_text().splitlines()]
            self.assertEqual(full, self.records)
            for record, q in zip(full, questions):
                self.assertEqual(set(q), {"id", "task_type", "language", "question"})
                self.assertEqual(q["question"], record["question"])
            tasks = json.loads((path / "tasks.json").read_text())
            self.assertTrue(all("pruefschritte" not in t for t in tasks["aufgaben"]))
            responses = {"version": 1, "laeufe": [{"id": "solver-check", "modell": "reference-only", "antworten": [
                {"aufgabe_id": r["id"], "antwort": r["gold_answer"]} for r in full]}]}
            report = evaluate(tasks, responses)
            self.assertEqual(report["laeufe"][0]["zusammenfassung"]["endantwort_quote"], 1.0)
            manifest = json.loads((path / "manifest.json").read_text())
            for name, digest in manifest["files_sha256"].items():
                self.assertEqual(hashlib.sha256((path / name).read_bytes()).hexdigest(), digest)
            second = Path(directory) / "second"
            export(generate(24, 42), second, 42, 24)
            for file in path.iterdir():
                self.assertEqual(file.read_bytes(), (second / file.name).read_bytes())
            before = (path / "dataset.jsonl").read_bytes()
            with self.assertRaises(FileExistsError):
                export(self.records, path, 42, 24)
            self.assertEqual((path / "dataset.jsonl").read_bytes(), before)

    def test_invalid_generation_and_corruption_rejected(self):
        for count in (0, -1, True, 1.5, 10001):
            with self.assertRaises(ValueError):
                generate(count)
        for types in ([], ["unknown"], ["hamming", "hamming"]):
            with self.assertRaises(ValueError):
                generate(types=types)
        for key, value in (("gold_answer", {"rna": "WRONG"}), ("question", "Wrong question"),
                           ("id", "wrong"), ("reference_explanation", "Not defined")):
            records = deepcopy(self.records)
            records[0][key] = value
            with self.assertRaises(ValueError):
                validate_records(records)
        with self.assertRaises(ValueError):
            validate_records(self.records + [self.records[0]])

    def test_cli_writes_dataset_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pilot"
            command = [sys.executable, "-m", "dataset_pipeline.generate", "--per-type", "2",
                       "--seed", "17", "--output", str(path)]
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Saved 14 questions", result.stdout)
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Generation failed", result.stderr)


if __name__ == "__main__":
    unittest.main()
