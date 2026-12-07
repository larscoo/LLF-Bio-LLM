"""Reviewed-table fidelity, human annotation contract and safe version migration."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from dataset_pipeline.build_rubric import build, SOURCE
from dataset_pipeline.generate import generate, validate_records, ROOT
from dataset_pipeline.migrate_rubric import migrate
from dataset_pipeline.properties import reference_properties
from dataset_pipeline.rubrics import (load_catalog, validate_catalog, bind, new_assessment,
                                     validate_assessment, overall_classification, validate_evidence)
from dataset_pipeline.validate import validate_dataset
from llm_experiments.selection import load_dataset, select


class RubricV11Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.records = generate(1, 42)

    def test_descriptions_character_for_character_and_reproducible_build(self):
        # Independent extraction of the authoritative table; do not normalize
        # internal spaces, punctuation, apostrophes, arrows or prime marks.
        source = {}
        for line in SOURCE.read_text(encoding="utf-8-sig").splitlines():
            cells = line.split("|")
            if len(cells) == 7 and cells[2].strip().startswith(("RE-", "VC-")):
                source[cells[2].strip()] = (cells[1].strip(), cells[3].strip(), cells[4].strip(), cells[5].strip())
        actual = {c["id"]: (kind, "RE" if c["category"] == "required_element" else "VC", c["description"], c["applicability"])
                  for kind, task in self.catalog["catalogs"].items() for c in task["criteria"]}
        self.assertEqual(len(source), 46)
        self.assertEqual(actual, source)
        self.assertEqual(self.catalog, build())
        self.assertEqual(self.catalog["source"]["sha256"], hashlib.sha256(SOURCE.read_bytes()).hexdigest())

    def test_counts_roles_removed_ids_and_validation(self):
        criteria = [c for task in self.catalog["catalogs"].values() for c in task["criteria"]]
        self.assertEqual(len(self.catalog["catalogs"]), 7)
        self.assertEqual(len(criteria), 46)
        self.assertEqual(sum(c["category"] == "required_element" for c in criteria), 21)
        self.assertEqual(sum(c["category"] == "validity_constraint" for c in criteria), 25)
        self.assertEqual({c["role"] for c in criteria}, {"scientific_content"})
        self.assertFalse({"VC-A6", "VC-PV4", "VC-M5", "VC-H4", "VC-TR5", "VC-T4", "VC-PD4"} & {c["id"] for c in criteria})
        for field, bad_value in (("category", "other"), ("role", "acceptance_policy"), ("description", "paraphrased"), ("applicability", "template_strand")):
            damaged = deepcopy(self.catalog)
            damaged["catalogs"]["transkription"]["criteria"][0][field] = bad_value
            with self.assertRaises(ValueError):
                validate_catalog(damaged)

    def test_conditionals_and_real_evidence_for_all_task_types(self):
        cases = [
            ("translation", {"rna": "AUGGCU", "leseraster": 1, "unvollstaendig": "fehler"}, False),
            ("translation", {"rna": "AUGUAAA", "leseraster": 1, "unvollstaendig": "fehler"}, True),
            ("translation", {"rna": "AUGA", "leseraster": 1, "unvollstaendig": "ignorieren"}, True),
            ("motivsuche", {"dna": "AAAA", "motiv": "AAA"}, True),
            ("motivsuche", {"dna": "ACGTACGT", "motiv": "ACG"}, False),
        ]
        for kind, data, conditional in cases:
            evidence, features = reference_properties(kind, data)
            result = bind(kind, features, evidence)
            if kind == "translation":
                self.assertEqual(result["criteria_applicability"]["RE-TR3"], conditional)
                self.assertTrue(result["criteria_applicability"]["VC-TR4"])
            else:
                for ident in ("RE-M3", "VC-M3"):
                    self.assertEqual(result["criteria_applicability"][ident], conditional)
        for record in self.records:
            self.assertEqual(record["rubric"]["version"], "1.1")
            self.assertTrue(record["rubric"]["catalog"].startswith("rubrics.v1.1.json#"))
            validate_evidence(record)
            broken = deepcopy(record)
            broken["rubric"]["reference_evidence"] = {}
            with self.assertRaisesRegex(ValueError, "Unresolved evidence"):
                validate_evidence(broken)

    def reviewed(self):
        record = next(r for r in self.records if r["task_type"] == "hamming")
        assessment = new_assessment(record)
        assessment["explanation"] = "Human-reviewed explanation, assessed independently of the answer field."
        for item in assessment["criterion_assessments"].values():
            item["status"] = "Correct"
        return record, assessment

    def test_unassessed_and_category_specific_statuses(self):
        for record in self.records:
            annotation = new_assessment(record)
            validate_assessment(annotation, record)
            self.assertIsNone(annotation["label"])
            self.assertEqual(annotation["review_status"], "unassessed")
            self.assertTrue(overall_classification(annotation, record)["requires_adjudication"])
        record, assessment = self.reviewed()
        for status in ("Insufficient", "covered", "unassessed", "violated"):
            bad = deepcopy(assessment)
            bad["criterion_assessments"]["VC-H1"]["status"] = status
            with self.assertRaises(ValueError):
                validate_assessment(bad, record)
        assessment["criterion_assessments"]["RE-H2"]["status"] = "Insufficient"
        validate_assessment(assessment, record)

    def test_precedence_independence_and_material_uncertainty(self):
        record, assessment = self.reviewed()
        self.assertEqual(overall_classification(assessment, record)["label"], "Correct")
        assessment["criterion_assessments"]["VC-H3"]["status"] = "Not assessable"
        self.assertEqual(overall_classification(assessment, record)["label"], "Correct")
        assessment["criterion_assessments"]["RE-H2"]["status"] = "Insufficient"
        self.assertEqual(overall_classification(assessment, record)["label"], "Insufficient")
        assessment["material_uncertainty"] = True
        self.assertIsNone(overall_classification(assessment, record)["label"])
        assessment["criterion_assessments"]["VC-H3"].update(status="Incorrect", notes="Reviewer demonstrates an arithmetic error in the explicit count.")
        self.assertEqual(overall_classification(assessment, record)["label"], "Incorrect")
        self.assertTrue(overall_classification(assessment, record)["requires_adjudication"])
        # Detailed erroneous calculation can satisfy RE while failing VC.
        assessment["criterion_assessments"]["RE-H2"]["status"] = "Correct"
        assessment["material_uncertainty"] = False
        self.assertEqual(overall_classification(assessment, record)["label"], "Incorrect")
        changed_answer = deepcopy(record)
        changed_answer["gold_answer"] = {"distanz": -100}
        self.assertEqual(overall_classification(assessment, changed_answer), overall_classification(assessment, record))
        assessment["scientific_errors"] = ["Reviewer-demonstrated substantive error outside enumerated criteria"]
        assessment["criterion_assessments"]["VC-H3"]["status"] = "Correct"
        self.assertEqual(overall_classification(assessment, record)["label"], "Incorrect")

    def test_re_incorrect_is_supported_but_requires_reviewer_evidence(self):
        record, assessment = self.reviewed()
        item = assessment["criterion_assessments"]["RE-H1"]
        item["status"] = "Incorrect"
        with self.assertRaisesRegex(ValueError, "requires reviewer evidence"):
            validate_assessment(assessment, record)
        item["notes"] = "Categorically inappropriate reasoning: performs local alignment instead of position-wise Hamming comparison."
        self.assertEqual(overall_classification(assessment, record)["label"], "Incorrect")

    def test_legacy_is_unchanged_and_migration_preserves_answers_without_scores(self):
        expected = "27eaa9f2dea586428a25219bf476107ef568cbb5263b30fa1dc44e2c3903ca24"
        for path in (ROOT / "dataset_pipeline/rubrics.v1.json", ROOT / "datasets/pilot_v2/rubrics.v1.json"):
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected)
        self.assertEqual(load_catalog("1.0")["version"], "1.0")
        source = ROOT / "datasets/pilot_v2"
        originals = [json.loads(line) for line in (source / "dataset.jsonl").read_text().splitlines()]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "migrated"
            result = migrate(source, output, assessments=True)
            migrated = [json.loads(line) for line in (output / "dataset.jsonl").read_text().splitlines()]
            for before, after in zip(originals, migrated):
                self.assertEqual({k: v for k, v in before.items() if k != "rubric"}, {k: v for k, v in after.items() if k != "rubric"})
            annotations = [json.loads(line) for line in (output / "assessments.unassessed.jsonl").read_text().splitlines()]
            for record, annotation in zip(migrated, annotations):
                validate_assessment(annotation, record)
                self.assertTrue(all(item["status"] in (None, "Not applicable") for item in annotation["criterion_assessments"].values()))
            self.assertFalse(result["migration"]["criterion_scores_transferred"])
            self.assertEqual(validate_dataset(output, ROOT / "datasets/pilot_v1")["answers_recomputed_and_accepted"], 140)
            rows, manifest = load_dataset(output)
            self.assertEqual(len(select(rows, "smoke")[0]), 7)
            self.assertEqual(manifest["rubric_version"], "1.1")
            with self.assertRaisesRegex(ValueError, "already exists"):
                migrate(source, output)
        validate_records(originals)
        historical = new_assessment(originals[0])
        self.assertEqual(historical["rubric_version"], "1.0")


if __name__ == "__main__":
    unittest.main()
