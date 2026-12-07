"""Read-only checks of persisted smoke results and trusted derivative artifacts."""
from pathlib import Path
import tempfile
import unittest

from llm_experiments import judge_review_runtime as runtime
from llm_experiments import judge_import as importer
from llm_experiments import judge_smoke_acceptance as acceptance
from llm_experiments import smoke_archive

ROOT = acceptance.ROOT
VERIFICATION = ROOT / "results/reports/smoke_final_acceptance/verification"


class FinalSmokeAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (VERIFICATION / "technical_acceptance.json").exists():
            raise unittest.SkipTest("Run final technical acceptance first")
        cls.report = runtime.read_json(VERIFICATION / "technical_acceptance.json")

    def test_actual_persisted_results_and_all_criterion_records_retained(self):
        total = flags = errors = criteria = 0
        for slot in acceptance.FINAL_MODELS:
            source = VERIFICATION / "evidence/original_smoke_distribution" / slot / "smoke_test"
            package = VERIFICATION / "returned_projection" / slot
            with tempfile.TemporaryDirectory(prefix='hs_') as temporary:
                canonical=Path(temporary)/slot
                smoke_archive.canonical_copy(ROOT,slot,canonical)
                audit = acceptance.review_audit(canonical, package)
            summary = audit["summary"]
            self.assertEqual(summary["structurally_valid_reviews"], 7)
            self.assertEqual(summary["complete_reviews"], 6); self.assertEqual(summary["incomplete_reviews"], 1)
            self.assertEqual(summary["invalid_reviews"], 0); self.assertEqual(summary["missing_task_ids"], [])
            self.assertEqual(summary["duplicate_task_ids"], [])
            imported = VERIFICATION / "imports" / slot
            records = runtime.jsonl(imported / "validated_reviews.jsonl")
            self.assertEqual(len(records),7)
            accepted = {runtime.read_json(p)["task_id"]:runtime.read_json(p) for p in runtime.accepted_paths(source)}
            self.assertEqual({r["task_id"]:r for r in records},accepted)
            total += len(records); flags += summary["manual_review_flags"]
            errors += summary["additional_scientific_errors"]; criteria += audit["criterion_assessments"]
        self.assertEqual((total,flags,errors,criteria),(14,5,2,92))

    def test_configuration_amendment_preserves_history_and_reports_unknowns(self):
        p=VERIFICATION/"acceptance_experiment/private"
        current=runtime.read_json(p/"experiment_manifest.json")
        historical=runtime.read_json(p/"historical_issuance/experiment_manifest.json")
        self.assertEqual({j["judge_slot"]:j["model"] for j in current["judges"]},acceptance.FINAL_MODELS)
        self.assertEqual({j["judge_slot"]:j["model"] for j in historical["intended_judge_configurations"]},
            {"judge_a":"GPT-6.2 Astra","judge_b":"GPT-6.2 Sol"})
        for j in current["judges"]:
            self.assertFalse(j["actual_model_configuration_verified"])
            self.assertIsNone(j["model_version"]);self.assertIsNone(j["review_session_id"])
        for slot, model in acceptance.FINAL_MODELS.items():
            meta=runtime.read_json(VERIFICATION/"imports"/slot/"import_manifest.json")
            self.assertEqual(meta["execution_metadata"]["model"],model)
            self.assertEqual(meta["execution_metadata"]["reasoning_configuration"]["effort"],"High")
            self.assertFalse(meta["execution_metadata_complete"])
        self.assertEqual(runtime.digest(p/"historical_issuance/experiment_manifest.json"),
            runtime.digest(acceptance.SMOKE/"private/experiment_manifest.json"))

    def test_aggregation_and_excel_intermediate_exact_without_adjudication(self):
        no_status=0
        for slot in acceptance.FINAL_MODELS:
            imported=VERIFICATION/"imports"/slot
            rows=runtime.jsonl(imported/"aggregation.jsonl")
            checked=acceptance.verify_export(imported,rows,imported/"excel_ready")
            self.assertEqual(checked["criterion_rows"],46)
            self.assertTrue(checked["fields_preserved_exactly"])
            self.assertFalse(checked["native_excel_import_verified"])
            self.assertEqual(sum(r["label"]=="no status" for r in rows),1)
            no_status += sum(r["label"]=="no status" for r in rows)
            for row in rows:
                if not row["complete"]:
                    self.assertEqual(row["label"],"no status");self.assertIsNone(row["binary_label"])
                self.assertFalse(row["confirmed_by_researcher"])
        self.assertEqual(no_status,2)

    def test_duplicate_import_rejected_safely(self):
        experiment=VERIFICATION/"acceptance_experiment"
        with tempfile.TemporaryDirectory() as tmp:
            for slot in acceptance.FINAL_MODELS:
                output=Path(tmp)/slot
                with self.assertRaisesRegex(ValueError,"Duplicate import"):
                    importer.import_reviews(experiment,slot+"_smoke_test",VERIFICATION/"returned_projection"/slot,output)
                self.assertFalse(output.exists())

    def test_exact_projection_and_transport_extras_are_explicit_not_silently_repaired(self):
        for slot in acceptance.FINAL_MODELS:
            source=acceptance.SMOKE/slot/"smoke_test"
            projected=VERIFICATION/"returned_projection"/slot
            info=self.report["projection"][slot]
            self.assertTrue(info["transport_extras_outside_review_outputs"])
            self.assertFalse(info["scientific_or_review_records_modified"])
            runtime.verify_package(projected)
            self.assertEqual(runtime.digest(source/"package_manifest.json"),runtime.digest(projected/"package_manifest.json"))
            self.assertEqual(acceptance.inventory(source/"review_outputs"),acceptance.inventory(projected/"review_outputs"))
            archived=VERIFICATION/"evidence/original_smoke_distribution"/slot/"smoke_test"
            snapshot=runtime.read_json(VERIFICATION/"original_smoke_file_hashes.json")
            prefix=slot+"/smoke_test/"
            resolved,report=smoke_archive.resolve(ROOT,slot)
            self.assertEqual({k[len(prefix):]:v for k,v in snapshot.items() if k.startswith(prefix)},
                             {name:runtime.digest(path) for name,path in resolved.items()})
            self.assertTrue(report['all_snapshot_bytes_match'])

    def test_main_distribution_and_original_sources_unchanged(self):
        baseline=runtime.read_json(ROOT/"results/reports/smoke_final_acceptance/source_baseline.json")
        for path, sha in baseline.items():
            current=ROOT/path
            if current.is_file():
                if runtime.digest(current)!=sha:
                    # Approved master consolidation retains the exact historical
                    # source and separately binds its published replacement.
                    # All non-master changes still fail the original assertion.
                    from llm_experiments.review_consolidation import original_master
                    current=original_master(ROOT,{'master_workbook':path,'master_workbook_sha256':sha})
                self.assertEqual(runtime.digest(current),sha,path)
            else:
                # Source-folder transport copies were removed concurrently after
                # the original acceptance snapshot. Never restore user changes;
                # require exact preserved evidence and keep canonical/frozen files.
                self.assertTrue(current.is_relative_to(acceptance.SMOKE),path)
                relative=current.relative_to(acceptance.SMOKE)
                self.assertEqual(len(relative.parts),3)
                self.assertIn(relative.parts[0],("judge_a","judge_b"))
                self.assertEqual(relative.parts[1],"smoke_test")
                self.assertIn(relative.name,("submission_001.jsonl","submission_002.jsonl","check_001.json",
                    "check_002.json","check_cumulative.json","completion.json"))
                archived=VERIFICATION/"evidence/original_smoke_distribution"/relative
                self.assertEqual(runtime.digest(archived),sha,path)
        self.assertEqual(self.report["main_packages"]["eligibility_records_checked"],420)
        self.assertEqual(len(self.report["main_packages"]["packages"]),6)
        self.assertEqual([p["eligible_tasks"] for p in self.report["main_packages"]["packages"]],[140,140,133,133,79,79])
        self.assertTrue(all(p["review_outputs_empty"] for p in self.report["main_packages"]["packages"]))
        self.assertFalse(self.report["experiment_declared_frozen"])
        self.assertFalse(self.report["main_evaluation_started"])


if __name__=="__main__":unittest.main()
