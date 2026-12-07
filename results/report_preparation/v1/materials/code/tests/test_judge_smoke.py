"""Technical smoke infrastructure only; synthetic input text/IDs for all ratings."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from llm_experiments import judge_smoke as smoke
from llm_experiments import judge_review_runtime as runtime
from llm_experiments import judge_import as importer
from llm_experiments import judge_standalone as builder
from llm_experiments.judge_smoke_acceptance import project_package
from tests.test_judge_standalone import synthetic_review

ROOT = smoke.ROOT
DISTRIBUTION = ROOT / "results/reviews/rubric_v2_smoke_test_v1_0"
MAIN = ROOT / "results/reviews/rubric_v2_standalone_v1_1"


def replace_json(path, value):
    Path(path).unlink(); runtime.write_json(path, value)


def synthetic_smoke_distribution(destination):
    """Temporary synthetic explanations and IDs; real candidate text never rated."""
    destination = Path(destination)
    destination.mkdir()
    shutil.copytree(DISTRIBUTION / "private", destination / "private")
    for slot in ("judge_a", "judge_b"):
        project_package(DISTRIBUTION / slot / "smoke_test", destination / slot / "smoke_test")
    experiment = runtime.read_json(destination / "private/experiment_manifest.json")
    package_meta = []
    for slot in ("judge_a", "judge_b"):
        p = destination / slot / "smoke_test"
        source = runtime.jsonl(p / "review_inputs/smoke_test.jsonl")
        refs = runtime.jsonl(p / "references/reference_information.jsonl")
        mapping = {r["task_id"]: "synthetic-smoke-" + r["task_type"] for r in source}
        candidates = [{**r, "task_id": mapping[r["task_id"]],
            "question": "Synthetic structural fixture, not a real candidate review.",
            "explanation": "Synthetic explicit claim for structural tests only."} for r in source]
        references = [{**r, "task_id": mapping[r["task_id"]]} for r in refs]
        (p / "review_inputs/smoke_test.jsonl").unlink();runtime.write_jsonl(p / "review_inputs/smoke_test.jsonl", candidates)
        (p / "references/reference_information.jsonl").unlink();runtime.write_jsonl(p / "references/reference_information.jsonl", references)
        # Spreadsheet is not used in these synthetic review-processing tests;
        # remove genuine text so no original public explanation is in the fixture.
        (p / "review_inputs/smoke_test.xlsx").unlink()
        (p / "review_inputs/smoke_test.xlsx.inspect.ndjson").unlink(missing_ok=True)
        pm = runtime.read_json(p / "package_manifest.json")
        pm["task_order"] = [r["task_id"] for r in candidates]
        pm["files_sha256"] = {str(f.relative_to(p)): runtime.digest(f) for f in p.rglob("*")
            if f.is_file() and f.name != "package_manifest.json" and f.relative_to(p).parts[0] != "review_outputs"}
        pm["package_content_sha256"] = runtime.value_hash(pm["files_sha256"])
        replace_json(p / "package_manifest.json", pm)
        package_meta.append({"path": str(p.relative_to(destination)), "package_id": pm["package_id"],
            "manifest_sha256": runtime.digest(p / "package_manifest.json"), "content_sha256": pm["package_content_sha256"]})
    ids = [r["task_id"] for r in candidates]
    experiment.update(purpose="synthetic_fixture_only", packages=package_meta, task_order=ids)
    experiment["dataset"]["task_ids"] = ids
    meta = experiment["candidates"]["smoke_test"]
    meta.update(model="synthetic-generator", experiment_id="synthetic-history", source_runs=[], eligible_task_ids=ids,
        stored_answer_correctness={ident: False for ident in ids})
    eligibility = runtime.jsonl(destination / "private/response_eligibility.jsonl")
    for row in eligibility:
        row["task_id"] = mapping[row["task_id"]]; row["candidate_model"] = "synthetic-generator"
        row["run_id"] = row["experiment_id"] = "synthetic-history"
    (destination / "private/response_eligibility.jsonl").unlink()
    runtime.write_jsonl(destination / "private/response_eligibility.jsonl", eligibility)
    experiment["eligibility_manifest_sha256"] = runtime.digest(destination / "private/response_eligibility.jsonl")
    replace_json(destination / "private/experiment_manifest.json", experiment)
    freeze = runtime.read_json(destination / "private/freeze.json")
    freeze["files_sha256"] = {rel: runtime.digest(destination / rel) for rel in freeze["files_sha256"]}
    replace_json(destination / "private/freeze.json", freeze)
    return destination


def next_batch(package):
    stdout = io.StringIO()
    with redirect_stdout(stdout):
        runtime.main(["next-batch", "--package", str(package)])
    return json.loads(stdout.getvalue())


class SmokePackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (DISTRIBUTION / "private/experiment_manifest.json").exists():
            raise unittest.SkipTest("Generate smoke packages first")
        cls.manifest = runtime.read_json(DISTRIBUTION / "private/experiment_manifest.json")
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.issued = Path(cls.temp.name)
        # Package-preparation tests use an empty issued-file view, not actual
        # returned scientific outputs. Original returns are never modified.
        for slot in ("judge_a", "judge_b"):
            project_package(DISTRIBUTION / slot / "smoke_test", cls.issued / slot / "smoke_test")

    def test_two_packages_seven_types_identical_data_tools_and_frozen_prompts(self):
        a = self.issued / "judge_a/smoke_test"; b = self.issued / "judge_b/smoke_test"
        ma, ca, refs, catalog = runtime.package_data(a); mb, cb, _, _ = runtime.package_data(b)
        self.assertEqual(ma["files_sha256"], mb["files_sha256"]); self.assertEqual(ca, cb)
        self.assertEqual(len(ca), 7); self.assertEqual(len(refs), 7)
        self.assertEqual([r["task_type"] for r in ca.values()], list(smoke.rubric.TASKS))
        self.assertEqual(ma["batch_size"], 3); self.assertEqual(ma["expected_batch_sizes"], [3, 3, 1])
        template = MAIN / "judge_review_packages/judge_a/candidate_01"
        for name in smoke.SCIENCE_FILES:
            self.assertEqual(runtime.digest(a / name), runtime.digest(template / name))
        for rel, sha in ma["files_sha256"].items():
            if rel.startswith("tools/"):
                self.assertEqual(runtime.digest(template / rel), sha)
        self.assertEqual(runtime.digest(a / "initial_prompt.txt"), runtime.digest(ROOT / "results/reviews/Initial Judge Prompt.txt"))
        builder.check_xlsx(a / "review_inputs/smoke_test.xlsx", list(ca.values()))
        self.assertEqual(catalog["version"], "2.0")

    def test_historical_selection_eligibility_exact_text_overlap_and_blinding(self):
        config = runtime.read_json(smoke.CONFIG)
        _, main = importer.experiment_data(MAIN)
        selected = smoke.select_historical(config, MAIN, main)
        package = self.issued / "judge_a/smoke_test"
        _, candidates, refs, _ = runtime.package_data(package)
        self.assertEqual(list(candidates.values()), selected["inputs"])
        self.assertTrue(all(r["evaluation_eligible"] for r in selected["eligibility"]))
        self.assertEqual(selected["overlap"]["main_response_overlap"], [])
        self.assertEqual(len(selected["overlap"]["main_task_id_overlap"]), 7)
        self.assertTrue(all(not v for v in selected["overlap"]["human_validation_task_id_overlap"].values()))
        for row in candidates.values():
            self.assertEqual(set(row), {"task_id", "task_type", "question", "input", "explanation"})
        self.assertTrue(selected["transcription_audit"]["both_strand_types_and_orientations_explicitly_supported"])
        for path in package.rglob("*"):
            if path.is_file() and path.suffix in (".txt", ".md", ".json", ".jsonl", ".py"):
                content = path.read_text()
                for forbidden in ("GPT-6.2 Astra", "GPT-6.2 Sol", selected["model"], config["expected_source_run_id"]):
                    self.assertNotIn(forbidden, content, str(path))
        self.assertEqual(list((package / "review_outputs").iterdir()), [])

    def test_isolated_utilities_for_both_judges_and_seven_reference_verifications(self):
        with tempfile.TemporaryDirectory() as tmp:
            for slot in ("judge_a", "judge_b"):
                package = Path(tmp) / slot
                shutil.copytree(self.issued / slot / "smoke_test", package)
                for command in ("verify-package", "next-batch", "completion"):
                    result = subprocess.run([sys.executable, "-I", str(package / "tools/validate_reviews.py"), command],
                        cwd=tmp, capture_output=True, text=True, check=True)
                    data = json.loads(result.stdout)
                    if command == "next-batch": self.assertEqual(len(data["task_ids"]), 3)
                    if command == "completion": self.assertEqual(data["expected_tasks"], 7)
                for ident in self.manifest["task_order"]:
                    result = subprocess.run([sys.executable, str(package / "tools/scientific_verification/verify.py"), ident],
                        cwd=tmp, capture_output=True, text=True, check=True)
                    self.assertTrue(json.loads(result.stdout)["reference_verified"])

    def test_intended_configuration_distinct_from_unverified_actual_settings(self):
        judges = self.manifest["intended_judge_configurations"]
        self.assertEqual([j["model"] for j in judges], ["GPT-6.2 Astra", "GPT-6.2 Sol"])
        self.assertTrue(all(j["reasoning_effort"] == "High" and not j["external_web_access_permitted"] for j in judges))
        for actual in self.manifest["judges"]:
            self.assertIsNone(actual["model"]); self.assertIsNone(actual["reasoning_configuration"])
            self.assertFalse(actual["actual_model_configuration_verified"])
        self.assertFalse(self.manifest["contributes_to_main_scientific_metrics"])
        self.assertFalse(self.manifest["readiness"]["actual_codex_sessions_run"])

    def test_ambiguous_initial_prompt_not_arbitrarily_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            with self.assertRaises(ValueError): smoke.locate_initial_prompt(path)
            shutil.copyfile(ROOT / "results/reviews/Initial Judge Prompt.txt", path / "initial.txt")
            self.assertEqual(smoke.locate_initial_prompt(path).name, "initial.txt")
            (path / "another.txt").write_text("Another plausible prompt")
            with self.assertRaisesRegex(ValueError, "Ambiguous"): smoke.locate_initial_prompt(path)

    def test_generation_reuses_source_artifacts_and_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "reproduction"
            result = smoke.build(output)
            self.assertTrue(result["tools_identical_to_main"])
            self.assertTrue(result["scientific_files_identical_to_main"])
            self.assertTrue(result["judge_material_identical"])
            self.assertEqual(result["changed_protected_files"], [])
            with self.assertRaises(FileExistsError): smoke.build(output)

    def test_protected_main_distribution_originals_and_masters_unchanged(self):
        protected = runtime.read_json(DISTRIBUTION / "private/source_preservation.json")
        for relative, sha in protected.items():
            current=ROOT/relative
            if runtime.digest(current)!=sha:
                from llm_experiments.review_consolidation import original_master
                current=original_master(ROOT,{'master_workbook':relative,'master_workbook_sha256':sha})
            self.assertEqual(runtime.digest(current), sha, relative)
        _, main = importer.experiment_data(MAIN)
        self.assertEqual(main["batch_size"], 10)
        self.assertEqual(main["planned_reviews"], 704)


class SyntheticSmokeWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DISTRIBUTION.exists(): raise unittest.SkipTest("Generate smoke packages first")

    def test_batches_three_three_one_unresolved_flags_import_aggregation_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            experiment = synthetic_smoke_distribution(Path(tmp) / "synthetic")
            for slot in ("judge_a", "judge_b"):
                package = experiment / slot / "smoke_test"
                _, candidates, refs, catalog = runtime.package_data(package)
                all_ids = list(candidates); saved_hashes = {}
                for number, size in enumerate((3, 3, 1), 1):
                    ids = next_batch(package)["task_ids"]
                    self.assertEqual(ids, all_ids[(number - 1) * 3: (number - 1) * 3 + size])
                    records = [synthetic_review(candidates[k], refs[k], catalog) for k in ids]
                    if number == 1:
                        records[0]["criterion_evaluations"][0].update(status=None, checked="nein", manual_review=True,
                            manual_review_reasons=["unresolved_assessment"])
                        records[1]["criterion_evaluations"][0].update(status="Incorrect", manual_review=True,
                            manual_review_reasons=["re_incorrect"])
                        records[2]["additional_scientific_errors"] = [{"evidence_quote":"Synthetic explicit claim",
                            "description":"Synthetic structural error fixture only.", "independent_verification":"Synthetic verification record.", "manual_review":True}]
                    submission = package / "review_outputs" / f"submission_{number:03}.jsonl"
                    runtime.write_jsonl(submission, records)
                    result = runtime.ingest(package, submission)
                    self.assertEqual(len(result["persisted_task_ids"]), size)
                    for path, sha in saved_hashes.items(): self.assertEqual(runtime.digest(path), sha)
                    saved_hashes = {p:runtime.digest(p) for p in runtime.accepted_paths(package)}
                self.assertEqual(next_batch(package)["task_ids"], [])
                _, final = runtime.inspect_reviews(runtime.accepted_paths(package), candidates, refs, catalog)
                self.assertEqual(final["structurally_valid_reviews"],7);self.assertEqual(final["incomplete_reviews"],1)
                self.assertEqual(final["complete_reviews"],6);self.assertEqual(final["missing_task_ids"],[])
                self.assertEqual(final["additional_scientific_errors"],1);self.assertGreaterEqual(final["manual_review_flags"],3)
                self.assertTrue(runtime.ingest(package, package/"review_outputs/submission_001.jsonl")["existing_record_conflicts"])
                for path, sha in saved_hashes.items(): self.assertEqual(runtime.digest(path),sha)
                output = experiment / "private/imports" / slot
                report = importer.import_reviews(experiment,slot+"_smoke_test",package,output)
                self.assertEqual(report["incomplete_reviews"],1)
                # Main metric post-processing starts with this provenance check;
                # smoke imports fail before entering main counts/calculations.
                with self.assertRaises(ValueError): importer.verified_import(MAIN,output)
                self.assertEqual((output/"raw_returned_outputs/submission_001.jsonl").read_bytes(),(package/"review_outputs/submission_001.jsonl").read_bytes())
                aggregates = importer.aggregate_import(experiment,output,output/"aggregation.jsonl")
                by_id={row["task_id"]:row for row in aggregates}
                self.assertEqual(by_id[all_ids[0]]["label"],"no status")
                self.assertEqual(by_id[all_ids[1]]["label"],"incorrect")
                self.assertEqual(by_id[all_ids[2]]["label"],"correct")  # Additional error stays outside aggregation.
                exported = output/"excel_ready"; importer.export_excel_intermediate(experiment,output,exported)
                self.assertEqual(len(runtime.read_json(exported/"worksheet_rows.json")["rows"]),46)
                self.assertIsNone(runtime.read_json(exported/"export_manifest.json")["master_workbook"])
                sidecars = runtime.jsonl(exported/"manual_review_and_verification.jsonl")
                self.assertEqual(sum(len(r["additional_scientific_errors"]) for r in sidecars),1)

    def test_invalid_records_missing_duplicate_status_quote_and_unassigned_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            experiment=synthetic_smoke_distribution(Path(tmp)/"synthetic")
            package=experiment/"judge_a/smoke_test";_,c,refs,catalog=runtime.package_data(package)
            ident=next(iter(c)); valid=synthetic_review(c[ident],refs[ident],catalog)
            for case in ("missing","duplicate","status","quote","unassigned","re_incorrect_flag"):
                value=deepcopy(valid)
                if case=="missing":value["criterion_evaluations"].pop()
                if case=="duplicate":value["criterion_evaluations"][-1]=deepcopy(value["criterion_evaluations"][0])
                if case=="status":next(r for r in value["criterion_evaluations"] if r["dimension"]=="VC")["status"]="Mostly correct"
                if case=="quote":value["criterion_evaluations"][0]["evidence_quote"]="Not an original quotation"
                if case=="unassigned":value["task_id"]="not-assigned"
                if case=="re_incorrect_flag":value["criterion_evaluations"][0]["status"]="Incorrect"
                p=package/"review_outputs"/(case+".json"); runtime.write_json(p,value)
                with self.subTest(case=case):
                    report=runtime.ingest(package,p);self.assertEqual(report["invalid_reviews"],1)
                    self.assertEqual(report["persisted_task_ids"],[])
            duplicate=package/"review_outputs/duplicate-task.jsonl";runtime.write_jsonl(duplicate,[valid,valid])
            self.assertEqual(runtime.ingest(package,duplicate)["duplicate_task_ids"],[ident])
            self.assertEqual(runtime.accepted_paths(package),[])
            self.assertEqual(len(list((package/"review_outputs/raw").glob("*.txt"))),7)

    def test_interrupted_batch_recovers_raw_without_replacing_persisted_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            experiment=synthetic_smoke_distribution(Path(tmp)/"synthetic")
            package=experiment/"judge_a/smoke_test";_,c,refs,catalog=runtime.package_data(package)
            ids=list(c)[:3];records=[synthetic_review(c[k],refs[k],catalog) for k in ids]
            submission=package/"review_outputs/batch.jsonl";runtime.write_jsonl(submission,records)
            original_writer=runtime.write_json; accepted_count=0
            def interrupted(path,value):
                nonlocal accepted_count
                if Path(path).parent.name=="accepted":
                    accepted_count+=1
                    if accepted_count==2:raise OSError("Synthetic interrupted accepted-file write")
                return original_writer(path,value)
            with patch.object(runtime,"write_json",side_effect=interrupted),self.assertRaises(OSError):runtime.ingest(package,submission)
            self.assertEqual(len(runtime.accepted_paths(package)),1)
            saved=runtime.accepted_paths(package)[0];before=runtime.digest(saved)
            self.assertNotIn(ids[0],next_batch(package)["task_ids"])
            archived=list((package/"review_outputs/raw").glob("*.txt"))[0]
            self.assertEqual(archived.read_bytes(),submission.read_bytes())
            recovery=runtime.ingest(package,submission)
            self.assertEqual(recovery["persisted_task_ids"],ids[1:]);self.assertEqual(runtime.digest(saved),before)
            self.assertEqual(next_batch(package)["task_ids"],list(c)[3:6])

    def test_smoke_package_cannot_be_imported_into_main_or_mixed_into_main_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                importer.import_reviews(MAIN,"judge_a_smoke_test",DISTRIBUTION/"judge_a/smoke_test",Path(tmp)/"bad-import")
            with self.assertRaises(ValueError):
                importer.import_reviews(MAIN,"judge_a_candidate_01",DISTRIBUTION/"judge_a/smoke_test",Path(tmp)/"bad-import-2")
            self.assertFalse((Path(tmp)/"bad-import").exists());self.assertFalse((Path(tmp)/"bad-import-2").exists())


if __name__=="__main__":unittest.main()
