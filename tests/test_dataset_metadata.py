"""Scientific feature checks, rubric contracts, and v1-to-v2 preservation."""
from copy import deepcopy
import hashlib
import itertools
import json
from pathlib import Path
import unittest
import tempfile

from dataset_pipeline.difficulty import classify
from dataset_pipeline.generate import generate, validate_records, export
from dataset_pipeline.properties import reference_properties
from dataset_pipeline.rubrics import load_catalog, validate_catalog, new_assessment
from dataset_pipeline.validate import validate_dataset

ROOT = Path(__file__).resolve().parents[1]


def all_alignments(a, b):
    if not a and not b:
        yield "", ""
    if a and b:
        for x, y in all_alignments(a[1:], b[1:]):
            yield a[0] + x, b[0] + y
    if a:
        for x, y in all_alignments(a[1:], b):
            yield a[0] + x, "-" + y
    if b:
        for x, y in all_alignments(a, b[1:]):
            yield "-" + x, b[0] + y


class DifficultyTests(unittest.TestCase):
    def test_hand_calculated_examples(self):
        cases = [
            ("transkription", {"dna": "A" * 18, "strangtyp": "codierend", "richtung": "5->3"}, 0, "easy"),
            ("transkription", {"dna": "A" * 19, "strangtyp": "matrize", "richtung": "3->5"}, 2, "medium"),
            ("transkription", {"dna": "A" * 28, "strangtyp": "matrize", "richtung": "5->3"}, 4, "hard"),
            ("hamming", {"dna_1": "A" * 30, "dna_2": "C" * 4 + "A" * 26}, 4, "hard"),
            ("hamming", {"dna_1": "A" * 18, "dna_2": "A" * 18}, 0, "easy"),
            ("translation", {"rna": "AUGGCU", "leseraster": 1, "unvollstaendig": "fehler"}, 0, "easy"),
            ("translation", {"rna": "C" + "AUG" * 8 + "UAAG", "leseraster": 2, "unvollstaendig": "fehler"}, 5, "hard"),
            ("motivsuche", {"dna": "ACGT", "motiv": "TT"}, 1, "easy"),
            ("motivsuche", {"dna": "A" * 30, "motiv": "AAAA"}, 5, "hard"),
            ("alignment", {"dna_1": "AA", "dna_2": "A", "match": 1, "mismatch": -1, "luecke": -2}, 1, "easy"),
            ("alignment", {"dna_1": "A" * 9, "dna_2": "C" * 7, "match": 2, "mismatch": -3, "luecke": -1}, 6, "hard"),
            ("phylo_distanz", {"newick": "((A:1,B:1):1,(C:1,D:1):1);", "taxon_1": "A", "taxon_2": "B"}, 0, "easy"),
            ("phylo_distanz", {"newick": "(((((A:1,B:1):1,C:1):1,D:1):1,E:1):1,F:1);", "taxon_1": "A", "taxon_2": "F"}, 5, "hard"),
            ("phylo_verwandtschaft", {"newick": "(A,(B,C));", "a": "A", "b": "B", "c": "C"}, 1, "easy"),
            ("phylo_verwandtschaft", {"newick": "(((((A,B),C),D),E),F);", "a": "A", "b": "B", "c": "F"}, 4, "hard"),
        ]
        for kind, data, score, level in cases:
            with self.subTest(kind=kind, data=data):
                actual = classify(kind, data)
                self.assertEqual((actual["score"], actual["level"]), (score, level))
                self.assertEqual(sum(actual["components"].values()), score)
                self.assertEqual(actual, classify(kind, deepcopy(data)))

    def test_length_threshold_boundaries_and_orientation(self):
        for length, score in ((18, 0), (19, 1), (27, 1), (28, 2)):
            d = {"dna": "A" * length, "strangtyp": "codierend", "richtung": "5->3"}
            self.assertEqual(classify("transkription", d)["score"], score)
        for strand, direction, reverse_complement in (("codierend", "3->5", False),
                ("matrize", "3->5", False), ("matrize", "5->3", True)):
            f = classify("transkription", {"dna": "ACGT", "strangtyp": strand, "richtung": direction})["features"]
            self.assertEqual(f["reverse_complement_required"], reverse_complement)

    def test_translation_features_stop_tail_and_offset(self):
        data = {"rna": "CAUGUAAA", "leseraster": 2, "unvollstaendig": "fehler"}
        f = classify("translation", data)["features"]
        self.assertEqual((f["complete_codons_in_frame"], f["processed_codons"], f["first_stop_position"], f["first_stop_codon_index"]), (2, 2, 5, 2))
        self.assertTrue(f["terminates_early"])
        self.assertEqual(f["terminal_incomplete_length"], 1)
        self.assertFalse(f["incomplete_codon_relevant"])  # tail is beyond the stop
        f = classify("translation", {"rna": "AUGA", "leseraster": 1, "unvollstaendig": "ignorieren"})["features"]
        self.assertTrue(f["incomplete_codon_relevant"])
        self.assertIsNone(f["first_stop_position"])
        self.assertFalse(f["terminates_early"])

    def test_optimal_alignment_multiplicity_against_enumeration(self):
        strings = ["", "A", "C", "AA", "AC"]
        for a, b in itertools.product(strings, repeat=2):
            for match, mismatch, gap in ((1, -1, -2), (2, -3, -1), (0, 0, 0)):
                d = {"dna_1": a, "dna_2": b, "match": match, "mismatch": mismatch, "luecke": gap}
                scores = [sum(gap if "-" in (x, y) else match if x == y else mismatch for x, y in zip(first, second))
                          for first, second in all_alignments(a, b)]
                count = scores.count(max(scores))
                f = classify("alignment", d)["features"]
                self.assertEqual(f["optimal_alignment_count_capped"], min(2, count))
                self.assertEqual(f["multiple_optimal_alignments"], count > 1)

    def test_tree_properties_and_sibling_order_invariance(self):
        first = {"newick": "((A:1,B:2):3,(C:4,D:5):6);", "taxon_1": "A", "taxon_2": "C"}
        second = {**first, "newick": "((D:5,C:4):6,(B:2,A:1):3);"}
        self.assertEqual(classify("phylo_distanz", first), classify("phylo_distanz", second))
        f = classify("phylo_distanz", first)["features"]
        self.assertEqual((f["taxon_count"], f["internal_node_count"], f["tree_depth"], f["path_edge_count"], f["path_internal_node_count"]), (4, 3, 2, 4, 3))


class RubricTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = generate(20, 42)
        cls.catalog = load_catalog()

    def test_complete_catalog_exact_ids_and_categories(self):
        expected = {"transkription": ("T", 2, 4), "hamming": ("H", 2, 4), "translation": ("TR", 3, 5),
                    "motivsuche": ("M", 3, 5), "alignment": ("A", 4, 6), "phylo_distanz": ("PD", 3, 4), "phylo_verwandtschaft": ("PV", 3, 4)}
        all_ids = []
        for kind, (prefix, re_count, vc_count) in expected.items():
            criteria = self.catalog["catalogs"][kind]["criteria"]
            for category, tag, count in (("required_element", "RE", re_count), ("validity_constraint", "VC", vc_count)):
                self.assertEqual({c["id"] for c in criteria if c["category"] == category}, {f"{tag}-{prefix}{i}" for i in range(1, count + 1)})
            all_ids.extend(c["id"] for c in criteria)
        self.assertEqual(len(set(all_ids)), 52)
        self.assertEqual(self.catalog["binary_mapping"], {"Correct": True, "Insufficient": False, "Incorrect": False})
        self.assertEqual(self.catalog["classification_rules"][0]["label"], "Incorrect")
        self.assertEqual(self.catalog["empirical_validation"], "not_validated")

    def test_applicability_and_evidence_links_for_every_record(self):
        for r in self.records:
            criteria = self.catalog["catalogs"][r["task_type"]]["criteria"]
            binding = r["rubric"]
            self.assertTrue(binding["catalog"].endswith("/" + r["task_type"]))
            self.assertEqual(set(binding["criteria_applicability"]), {c["id"] for c in criteria})
            context = {"input": r["input"], "reference_evidence": binding["reference_evidence"], "features": r["difficulty"]["features"]}
            for c in criteria:
                for pointer in c["evidence_paths"]:
                    value = context
                    for segment in pointer.strip("/").split("/"):
                        value = value[segment]
            f, app = r["difficulty"]["features"], binding["criteria_applicability"]
            if r["task_type"] == "transkription":
                self.assertEqual(app["VC-T2"], r["input"]["strangtyp"] == "matrize")
            elif r["task_type"] == "translation":
                self.assertEqual(app["RE-TR3"], f["has_stop"] or f["incomplete_codon_relevant"])
                self.assertEqual(app["VC-TR4"], f["incomplete_codon_relevant"])
                self.assertTrue(app["VC-TR3"])  # invented stops remain invalid
            elif r["task_type"] == "motivsuche":
                self.assertEqual(app["RE-M3"], f["overlapping_occurrences"])
                self.assertEqual(app["VC-M3"], f["overlapping_occurrences"])
            elif r["task_type"] == "phylo_verwandtschaft":
                self.assertEqual(app["VC-PV4"], f["tie"])

    def test_future_annotation_starts_unassessed_and_acceptance_is_policy(self):
        for record in self.records:
            annotation = new_assessment(record)
            self.assertIsNone(annotation["label"])
            self.assertIsNone(annotation["successful_explanation"])
            self.assertIsNone(annotation["explanation"])
            for ident, item in annotation["criterion_assessments"].items():
                self.assertEqual(item["status"], "unassessed" if record["rubric"]["criteria_applicability"][ident] else "not_applicable")
        criteria = self.catalog["catalogs"]["alignment"]["criteria"]
        self.assertEqual(next(c for c in criteria if c["id"] == "VC-A6")["role"], "acceptance_policy")
        self.assertIn("full DP matrix is not required", " ".join(self.catalog["catalogs"]["alignment"]["accepted_alternatives"]))

    def test_tampered_metadata_rejected(self):
        for field in ("difficulty", "rubric"):
            records = deepcopy(self.records)
            records[0][field] = {}
            with self.assertRaises(ValueError):
                validate_records(records)
        catalog = deepcopy(self.catalog)
        catalog["catalogs"]["translation"]["criteria"].pop()
        with self.assertRaises(ValueError):
            validate_catalog(catalog)

    def test_original_140_ids_inputs_answers_and_nontranslation_questions_preserved(self):
        original = [json.loads(line) for line in (ROOT / "datasets/pilot_v1/dataset.jsonl").read_text().splitlines()]
        self.assertEqual(len(original), 140)
        for old, new in zip(original, self.records):
            for key in ("id", "task_type", "input", "gold_answer", "generation", "generation_stratum"):
                self.assertEqual(old[key], new[key], (old["id"], key))
            if old["task_type"] != "translation":
                self.assertEqual(old["question"], new["question"])
        manifest = json.loads((ROOT / "datasets/pilot_v1/manifest.json").read_text())
        for path, digest in manifest["code_sha256"].items():
            if path.startswith("reference_solvers/"):
                self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest)

    def test_translation_question_is_explicitly_computational(self):
        for r in self.records:
            if r["task_type"] != "translation":
                continue
            text = r["question"]
            for phrase in ("computationally", "groups of three", "standard genetic code (table 1)",
                           "Do not search for an AUG initiation codon", "first in-frame stop codon",
                           "codon-decoding exercise", "not a prediction of biological translation initiation"):
                self.assertIn(phrase, text)
            self.assertIn(f"nucleotide position {r['input']['leseraster']}", text)
            self.assertIn("Ignore any trailing incomplete codon." if r["input"]["unvollstaendig"] == "ignorieren" else "before termination is not allowed", text)
            self.assertEqual(r["template_version"], 2)

    def test_saved_dataset_migration_report_and_corruption(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "enriched"
            export(self.records, path, 42, 20)
            baseline = ROOT / "datasets/pilot_v1"
            report = validate_dataset(path, baseline)
            self.assertEqual(report["answers_recomputed_and_accepted"], 140)
            self.assertEqual(report["rubric_catalogs_complete"], 7)
            self.assertEqual(report["rubric_criteria_count"], 52)
            self.assertTrue(report["original_gold_answers_unchanged"])
            (path / "questions.jsonl").write_text("{}\n")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                validate_dataset(path, baseline)


if __name__ == "__main__":
    unittest.main()
