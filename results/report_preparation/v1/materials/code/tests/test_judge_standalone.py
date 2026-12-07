"""Offline contract/provenance tests. All review decisions below are synthetic."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import judge_review_runtime as runtime
from llm_experiments import judge_standalone as builder
from llm_experiments import judge_import as importer
from llm_experiments.judge_reference import export_references
from dataset_pipeline.properties import reference_properties
from reference_solvers.alignment import align, check_alignment

ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "results/reviews/rubric_v2_standalone_v1_1"


def synthetic_candidate(kind="hamming"):
    inputs = {"hamming": {"dna_1": "AC", "dna_2": "AT"},
              "motivsuche": {"dna": "AAAA", "motiv": "AA"},
              "translation": {"rna": "AUGUAAA", "leseraster": 1, "unvollstaendig": "ignorieren"}}
    return {"task_id": "synthetic-"+kind, "task_type": kind, "question": "Synthetic test question, not a scientific review.",
            "input": inputs[kind], "explanation": "Synthetic explicit claim for structural tests only."}


def synthetic_reference(candidate):
    _, features = reference_properties(candidate["task_type"], candidate["input"])
    return {"task_id": candidate["task_id"], "task_type": candidate["task_type"], "input": candidate["input"],
            "task_applicability": rubric.applicability(candidate["task_type"], features)}


def synthetic_review(candidate, reference, catalog):
    items = []
    for c in catalog["catalogs"][candidate["task_type"]]["criteria"]:
        applies = reference["task_applicability"][c["id"]]
        items.append({"criterion_id": c["id"], "dimension": c["dimension"], "description": c["description"],
            "applicability": c["applicability"], "task_level_applicable": applies,
            "vc_claim_applicability": None if c["dimension"] == "RE" else "present" if applies else "not_task_applicable",
            "status": "Correct" if applies else "Not applicable", "justification": "Synthetic validation fixture; no scientific judgment was performed.",
            "evidence_quote": "Synthetic explicit claim", "checked": "ja", "reviewer_note": "",
            "manual_review": False, "manual_review_reasons": []})
    return {"review_schema_version": runtime.SCHEMA_VERSION, "rubric_version": "2.0", "task_id": candidate["task_id"],
            "task_type": candidate["task_type"], "criterion_evaluations": items,
            "additional_scientific_errors": [], "verification_calculations": []}


def fixture_experiment(root):
    """Small fake experiment, no real task IDs or stored candidate ratings."""
    root = Path(root); private = root / "private"; private.mkdir()
    catalog = builder.standalone_catalog(rubric.load_catalog())
    candidate = synthetic_candidate(); ref = synthetic_reference(candidate)
    package = root / "judge_review_packages/judge_a/candidate_01"
    (package / "review_inputs").mkdir(parents=True); (package / "references").mkdir()
    (package / "review_outputs/accepted").mkdir(parents=True)
    runtime.write_jsonl(package / "review_inputs/candidate_01.jsonl", [candidate])
    runtime.write_jsonl(package / "references/reference_information.jsonl", [ref])
    runtime.write_json(package / "rubric.v2.0.json", catalog)
    files = {str(p.relative_to(package)): runtime.digest(p) for p in package.rglob("*") if p.is_file()}
    pm = {"package_schema_version": "1.0", "package_id": "judge_a_candidate_01", "judge_slot": "judge_a",
          "candidate_alias": "candidate_01", "candidate_input": "review_inputs/candidate_01.jsonl",
          "expected_tasks": 1, "task_order": [candidate["task_id"]], "batch_size": 10,
          "files_sha256": files, "package_content_sha256": runtime.value_hash(files)}
    runtime.write_json(package / "package_manifest.json", pm)
    runtime.write_json(private / "human_validation_sampling.json", {"fixture": True})
    manifest = {"experiment_schema_version": "1.0",
        "packages": [{"package_id": pm["package_id"], "path": str(package.relative_to(root)),
                      "manifest_sha256": runtime.digest(package / "package_manifest.json")}],
        "sampling_manifest_sha256": runtime.digest(private / "human_validation_sampling.json"),
        "implementation_sha256": {"llm_experiments/judge_review_runtime.py": runtime.digest(Path(runtime.__file__))},
        "aggregation": {"source_sha256": runtime.digest(ROOT / "dataset_pipeline/rubric_v20.py")},
        "authoritative_template_sha256": runtime.digest(rubric.TEMPLATE),
        "candidates": {"candidate_01": {"model": "synthetic-candidate", "experiment_id": "synthetic-run",
            "master_workbook": "synthetic-master-never-written.xlsm", "source_runs": [],
            "stored_answer_correctness": {candidate["task_id"]: True}}},
        "judges": [{"judge_slot": "judge_a", "model": None, "review_session_id": None, "started_at": None}]}
    runtime.write_json(private / "experiment_manifest.json", manifest)
    return package, candidate, ref, catalog


class PortableReviewContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = builder.standalone_catalog(rubric.load_catalog())

    def setUp(self):
        self.c = synthetic_candidate(); self.r = synthetic_reference(self.c)
        self.v = synthetic_review(self.c, self.r, self.catalog)

    def validate(self, value=None):
        return runtime.validate_review(self.v if value is None else value, self.c, self.r, self.catalog)

    def test_complete_review_schema_and_legacy_names(self):
        result = self.validate(); self.assertTrue(result["complete"])
        schema = runtime.output_schema(self.catalog)
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(schema["properties"]["review_schema_version"]["const"], "2.1")
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            return  # Core validator is standard-library-only, not dependent on jsonschema.
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(self.v)

    def test_all_bad_identity_criterion_fields_and_quotes_rejected(self):
        changes = [("criterion_id", "VC-UNKNOWN"), ("dimension", "VC"), ("description", "Paraphrase"),
                   ("applicability", "overlap"), ("status", "Insufficient"), ("status", True),
                   ("evidence_quote", "not in explanation"), ("justification", " "),
                   ("checked", "in progress"), ("reviewer_note", "As an AI model I checked this."),
                   ("manual_review", "false"), ("task_level_applicable", "true")]
        for field, value in changes:
            v = deepcopy(self.v); v["criterion_evaluations"][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError): self.validate(v)
        for field in ("overall", "binary_label", "score", "judge_identity"):
            v = deepcopy(self.v); v[field] = "prohibited"
            with self.subTest(field=field), self.assertRaises(ValueError): self.validate(v)
        for field, value in (("task_id", "wrong"), ("task_type", "alignment"), ("rubric_version", "1.1")):
            v = deepcopy(self.v); v[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError): self.validate(v)

    def test_missing_duplicate_and_unknown_criteria(self):
        for action in ("missing", "duplicate", "unknown"):
            v = deepcopy(self.v)
            if action == "missing": v["criterion_evaluations"].pop()
            if action == "duplicate": v["criterion_evaluations"][-1] = v["criterion_evaluations"][0]
            if action == "unknown": v["criterion_evaluations"][-1]["criterion_id"] = "RE-X0"
            with self.subTest(action=action), self.assertRaises(ValueError): self.validate(v)

    def test_valid_negative_re_requires_manual_flag(self):
        first = self.v["criterion_evaluations"][0]; first["status"] = "Incorrect"
        with self.assertRaises(ValueError): self.validate()
        first.update(manual_review=True, manual_review_reasons=["re_incorrect"])
        result = self.validate(); self.assertTrue(result["complete"]); self.assertEqual(result["manual_review_flags"], 1)
        first["evidence_quote"] = ""
        with self.assertRaises(ValueError): self.validate()

    def test_vc_absence_and_dimension_specific_statuses(self):
        vc = next(c for c in self.v["criterion_evaluations"] if c["dimension"] == "VC")
        for status in ("Mostly correct", "Mostly incorrect", "Missing"):
            vc["status"] = status
            with self.subTest(status=status), self.assertRaises(ValueError): self.validate()
        vc.update(status="Not applicable", vc_claim_applicability="absent", evidence_quote="")
        self.assertTrue(self.validate()["complete"])
        vc["vc_claim_applicability"] = "present"
        with self.assertRaises(ValueError): self.validate()
        vc.update(status="Incorrect", evidence_quote="Synthetic explicit claim")
        self.assertTrue(self.validate()["complete"])

    def test_unresolved_valid_retained_and_incomplete(self):
        item = self.v["criterion_evaluations"][0]
        item.update(status=None, checked="in progress", manual_review=True,
                    manual_review_reasons=["unresolved_assessment", "rubric_conflict"])
        result = self.validate(); self.assertFalse(result["complete"])
        self.assertEqual(result["incomplete_criterion_ids"], [item["criterion_id"]])
        item["checked"] = "ja"
        with self.assertRaises(ValueError): self.validate()
        item.update(checked="nein", task_level_applicable=None,
                    manual_review_reasons=["unresolved_assessment", "unresolved_applicability"])
        self.validate()
        item["manual_review_reasons"] = ["unresolved_assessment"]
        with self.assertRaises(ValueError): self.validate()

    def test_additional_errors_and_calculation_provenance(self):
        self.v["additional_scientific_errors"] = [{"evidence_quote": "Synthetic explicit claim", "description": "Synthetic error record.",
            "independent_verification": "Synthetic independently checked calculation fixture.", "manual_review": True}]
        self.v["verification_calculations"] = [{"tool": "python", "calculation": "synthetic arithmetic fixture", "input": "1+1", "result": "2"}]
        result = self.validate(); self.assertTrue(result["complete"]); self.assertEqual(result["additional_scientific_errors"], 1)
        self.v["additional_scientific_errors"][0]["evidence_quote"] = "invented"
        with self.assertRaises(ValueError): self.validate()

    def test_task_conditions_re_na_and_unresolved_vc(self):
        c = synthetic_candidate("motivsuche"); c["input"]["motiv"] = "C"
        r = synthetic_reference(c); v = synthetic_review(c, r, self.catalog)
        runtime.validate_review(v, c, r, self.catalog)
        item = next(i for i in v["criterion_evaluations"] if i["criterion_id"] == "RE-M3")
        item["status"] = "Correct"
        with self.assertRaises(ValueError): runtime.validate_review(v, c, r, self.catalog)
        item["status"] = "Not applicable"
        vc = next(i for i in v["criterion_evaluations"] if i["dimension"] == "VC")
        vc.update(status=None, checked="nein", vc_claim_applicability="unresolved", manual_review=True,
                  manual_review_reasons=["unresolved_assessment", "reference_conflict"])
        self.assertFalse(runtime.validate_review(v, c, r, self.catalog)["complete"])
        self.v["criterion_evaluations"][0]["status"] = "Not applicable"
        with self.assertRaises(ValueError): self.validate()

    def test_strict_json_and_incomplete_report(self):
        for raw in ('{', '{"x":1,"x":2}', '{"x":NaN}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): runtime.strict_json(raw)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"batch.jsonl"
            path.write_text(runtime.canonical(self.v)+"\n{malformed\n")
            entries, report = runtime.inspect_reviews([path], {self.c["task_id"]:self.c}, {self.r["task_id"]:self.r}, self.catalog)
            self.assertEqual(report["structurally_valid_reviews"],1); self.assertEqual(report["invalid_reviews"],1)


class PersistenceImportTests(unittest.TestCase):
    def test_round_trip_raw_preservation_incomplete_aggregation_and_safe_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            exp = Path(tmp)/"experiment"; exp.mkdir()
            pkg, c, r, catalog = fixture_experiment(exp)
            v = synthetic_review(c, r, catalog)
            v["criterion_evaluations"][0].update(status=None, checked="in progress", manual_review=True,
                manual_review_reasons=["unresolved_assessment"])
            next(i for i in v["criterion_evaluations"] if i["dimension"] == "VC")["status"] = "Incorrect"
            submission = pkg/"review_outputs/submission.jsonl"; runtime.write_jsonl(submission,[v])
            original = submission.read_bytes()
            report = runtime.ingest(pkg,submission)
            self.assertEqual(report["incomplete_reviews"],1)
            self.assertTrue(runtime.ingest(pkg,submission)["existing_record_conflicts"])
            imported = Path(tmp)/"imported"
            result = importer.import_reviews(exp,"judge_a_candidate_01",pkg,imported)
            self.assertEqual(result["incomplete_reviews"],1)
            self.assertEqual((imported/"raw_returned_outputs/submission.jsonl").read_bytes(),original)
            self.assertEqual(runtime.read_json(imported/"import_manifest.json")["candidate_model"],"synthetic-candidate")
            with self.assertRaises(FileExistsError): importer.import_reviews(exp,"judge_a_candidate_01",pkg,imported)
            with self.assertRaisesRegex(ValueError,"Duplicate import"):
                importer.import_reviews(exp,"judge_a_candidate_01",pkg,Path(tmp)/"duplicate-import-new-name")
            rows = importer.aggregate_import(exp,imported,Path(tmp)/"aggregate.jsonl")
            self.assertEqual(rows[0]["label"],"no status"); self.assertIsNone(rows[0]["binary_label"])
            output = Path(tmp)/"excel"; before = {p:runtime.digest(p) for p in pkg.rglob("*") if p.is_file()}
            importer.export_excel_intermediate(exp,imported,output)
            self.assertFalse(runtime.read_json(output/"export_manifest.json")["native_excel_export_verified"])
            self.assertEqual(runtime.read_json(output/"worksheet_rows.json")["rows"][0][6],None)
            self.assertEqual(before,{p:runtime.digest(p) for p in pkg.rglob("*") if p.is_file()})

    def test_duplicate_rejected_raw_retained_and_explicit_incomplete_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            exp = Path(tmp); pkg,c,r,catalog=fixture_experiment(exp); v=synthetic_review(c,r,catalog)
            dup=pkg/"review_outputs/duplicate.jsonl"; runtime.write_jsonl(dup,[v,v])
            result=runtime.ingest(pkg,dup)
            self.assertEqual(result["duplicate_task_ids"],[c["task_id"]]); self.assertEqual(runtime.accepted_paths(pkg),[])
            incomplete=deepcopy(v); incomplete["criterion_evaluations"][0].update(status=None,checked="nein",manual_review=True,manual_review_reasons=["unresolved_assessment"])
            first=pkg/"review_outputs/incomplete.json"; runtime.write_json(first,incomplete); runtime.ingest(pkg,first)
            prior=runtime.accepted_paths(pkg)[0]; old_hash=runtime.digest(prior)
            new=pkg/"review_outputs/revision.json"; runtime.write_json(new,v)
            self.assertTrue(runtime.ingest(pkg,new)["existing_record_conflicts"])
            self.assertEqual(runtime.digest(prior),old_hash)
            self.assertEqual(runtime.ingest(pkg,new,supersedes=old_hash)["persisted_task_ids"],[c["task_id"]])
            self.assertTrue((pkg/"review_outputs/revisions"/(old_hash+".json")).exists())

    def test_returned_package_and_import_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            exp=Path(tmp)/"exp"; exp.mkdir(); pkg,c,r,catalog=fixture_experiment(exp)
            returned=Path(tmp)/"returned"; shutil.copytree(pkg,returned)
            (returned/"rubric.v2.0.json").write_text("{}")
            with self.assertRaises(ValueError): importer.import_reviews(exp,"judge_a_candidate_01",returned,Path(tmp)/"import")
            with self.assertRaises(ValueError): importer.trusted_package(exp,"wrong")

    def test_aggregation_matrix_flags_and_additional_errors_are_neutral(self):
        base={c["id"]:"Correct" for c in rubric.task_criteria("hamming")}
        cases=[({"VC-H1":None,"VC-H2":"Incorrect"},"no status"),({"RE-H1":"Missing"},"incorrect"),
               ({"VC-H1":"Incorrect"},"incorrect"),({"RE-H1":"Incorrect"},"incorrect"),
               ({"RE-H1":"Mostly incorrect","RE-H2":"Mostly correct"},"mostly incorrect"),
               ({"RE-H1":"Mostly correct"},"mostly correct"),({},"correct")]
        for changes,label in cases:
            with self.subTest(changes=changes):self.assertEqual(rubric.aggregate({**base,**changes},"hamming")["label"],label)
        self.assertEqual(rubric.aggregate(dict.fromkeys(base,"Not applicable"),"hamming")["label"],"no status")
        # Only statuses reach the shared aggregator; flags/additional errors have no branch.
        self.assertEqual(rubric.binary_label("mostly correct"),"correct")
        self.assertEqual(rubric.binary_label("mostly incorrect"),"incorrect")


class ScientificEvidenceAndSamplingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records=runtime.jsonl(ROOT/"datasets/pilot_v3/dataset.jsonl")

    def test_reference_coverage_verified_solver_inputs_and_no_candidate_fields(self):
        refs=export_references(self.records,ROOT)
        self.assertEqual(len(refs),140); self.assertEqual(len({r["task_id"] for r in refs}),140)
        self.assertEqual(Counter(r["task_type"] for r in refs),Counter({k:20 for k in rubric.TASKS}))
        for ref in refs:
            ev,f=reference_properties(ref["task_type"],ref["input"])
            self.assertEqual(ev,ref["reference_evidence"]);self.assertEqual(f,ref["applicability_features"])
            self.assertEqual(ref["input_sha256"],runtime.value_hash(ref["input"]))
            self.assertEqual(ref["task_applicability"],rubric.applicability(ref["task_type"],f))
        serialized=runtime.canonical(refs)
        for key in ('"answer_correct"','"candidate_model"','"criterion_evaluations"','"explanation_label"'):
            self.assertNotIn(key,serialized)

    def test_transcription_four_cases_use_existing_solver_and_revised_criteria(self):
        audit=builder.transcription_audit(rubric.load_catalog(),self.records)
        self.assertTrue(audit["both_strand_types_and_orientations_explicitly_supported"])
        self.assertEqual(sorted(x["tasks"] for x in audit["strata"]),[5,5,5,5])
        for r in self.records:
            if r["task_type"]=="transkription":
                self.assertTrue(all(rubric.applicability(r["task_type"],r["difficulty"]["features"]).values()))

    def test_alternative_optimal_alignment_accepted_by_unchanged_solver(self):
        result=align("AA","A",1,-1,-1)
        checks=[check_alignment("AA","A","AA",v,result["score"],1,-1,-1) for v in ("A-","-A")]
        self.assertEqual(checks[0]["score"],checks[1]["score"])
        self.assertTrue(all(c["optimal"] for c in checks))
        self.assertTrue(all(c["akzeptiert"] for c in checks))

    def test_nested_stratified_sampling_reproducible_and_outcome_independent(self):
        one=builder.nested_sample(self.records,42);two=builder.nested_sample(list(reversed(self.records)),42)
        self.assertEqual(one,two)
        a,b=one["subsets"]["10_percent"],one["subsets"]["15_percent"]
        self.assertEqual(len(a),14); self.assertEqual(len(b),21);self.assertTrue(set(a)<=set(b))
        lookup={r["id"]:r["task_type"] for r in self.records}
        self.assertEqual(Counter(lookup[k] for k in a),Counter({k:2 for k in rubric.TASKS}))
        self.assertEqual(Counter(lookup[k] for k in b),Counter({k:3 for k in rubric.TASKS}))
        changed=[{**r,"answer_correct":False,"judge_rating":"Incorrect"} for r in self.records]
        self.assertEqual(one,builder.nested_sample(changed,42))

    def test_ambiguous_run_selection_fails_before_publication(self):
        e={"experiment_id":"synthetic","directory":"unused"}
        with patch.object(builder,"discover",return_value=([e,e],[])),patch.object(builder,"source_pairs",return_value=([({}, {"model":"synthetic"})],{})):
            with self.assertRaises(ValueError):builder.select_sources(["synthetic"])


class GeneratedPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (GENERATED/"private/experiment_manifest.json").exists():
            raise unittest.SkipTest("Generate standalone packages to run distribution integration checks")
        cls.manifest=runtime.read_json(GENERATED/"private/experiment_manifest.json")

    def test_six_packages_identical_scientific_files_and_exact_blinded_inputs(self):
        self.assertEqual(len(self.manifest["packages"]),6)
        task_sets=[]
        for alias in self.manifest["candidates"]:
            a=GENERATED/"judge_review_packages/judge_a"/alias;b=GENERATED/"judge_review_packages/judge_b"/alias
            ma,ca,refs,catalog=runtime.package_data(a);mb,cb,_,_=runtime.package_data(b)
            self.assertEqual(ma["files_sha256"],mb["files_sha256"])
            self.assertEqual(ca,cb)
            self.assertEqual(list(ca),self.manifest["candidates"][alias]["eligible_task_ids"])
            self.assertEqual(len(ca),ma["expected_tasks"]);task_sets.append(set(ca))
            self.assertEqual(runtime.digest(a/"judge_prompt.txt"),runtime.digest(builder.PROMPT))
            self.assertEqual(runtime.digest(a/"references/reference_information.jsonl"),self.manifest["reference_sha256"])
            builder.check_xlsx(a/"review_inputs"/(alias+".xlsx"),list(ca.values()))
            for row in ca.values():self.assertEqual(set(row),{"task_id","task_type","question","input","explanation"})
            source=self.manifest["candidates"][alias]
            pairs={t["id"]:(t,r) for t,r in builder.source_pairs({"source_runs":source["source_runs"],"selected":140})[0]}
            for ident,row in ca.items():
                self.assertEqual(row["question"],pairs[ident][0]["question"])
                self.assertEqual(row["explanation"],pairs[ident][1].get("explanation"))
        # Eligibility is candidate-specific; matched underlying task IDs remain
        # in the private inventory, not as missing reviews in smaller packages.
        self.assertTrue(all(ids <= set(self.manifest["dataset"]["task_ids"]) for ids in task_sets))

    def test_standalone_utilities_run_in_isolated_directory_without_repository(self):
        source=GENERATED/"judge_review_packages/judge_a/candidate_01"
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"assigned";shutil.copytree(source,p)
            commands=[[sys.executable,"-I",str(p/"tools/validate_reviews.py"),"verify-package"],
                      [sys.executable,str(p/"tools/validate_reviews.py"),"next-batch"],
                      [sys.executable,str(p/"tools/validate_reviews.py"),"completion"]]
            # -I excludes the script directory from sys.path; validator has no imports from outside stdlib.
            for cmd in commands:
                result=subprocess.run(cmd,cwd=tmp,capture_output=True,text=True,check=True)
                self.assertIsInstance(json.loads(result.stdout),dict)
            _,c,refs,_=runtime.package_data(p)
            for kind in rubric.TASKS:
                ident=next(k for k,r in c.items() if r["task_type"]==kind)
                result=subprocess.run([sys.executable,str(p/"tools/scientific_verification/verify.py"),ident],cwd=tmp,capture_output=True,text=True,check=True)
                self.assertTrue(json.loads(result.stdout)["reference_verified"])

    def test_preserved_sources_and_existing_outputs_unchanged_by_validation(self):
        for relative,sha in runtime.read_json(GENERATED/"private/source_preservation.json").items():
            current=ROOT/relative
            if runtime.digest(current)!=sha:
                from llm_experiments.review_consolidation import original_master
                current=original_master(ROOT,{'master_workbook':relative,'master_workbook_sha256':sha})
            self.assertEqual(runtime.digest(current),sha,relative)
        # Issuance was empty; completed main evaluations now legitimately have
        # outputs. Validation must preserve the current stage, not erase it.
        inventory=lambda path:{str(p.relative_to(path)):runtime.digest(p) for p in path.rglob('*') if p.is_file()}
        before={p['package_id']:inventory(GENERATED/p['path']/'review_outputs') for p in self.manifest['packages']}
        with self.assertRaises(FileExistsError):builder.build(GENERATED)
        for p in self.manifest["packages"]:
            runtime.package_data(GENERATED/p['path'])
            self.assertEqual(inventory(GENERATED/p['path']/'review_outputs'),before[p['package_id']])
        with tempfile.TemporaryDirectory() as tmp:
            fake,_,_,_=fixture_experiment(Path(tmp))
            output=fake/'review_outputs'
            self.assertFalse(any(p.is_file() for p in output.rglob('*')))
            runtime.package_data(output.parent)
            self.assertFalse(any(p.is_file() for p in output.rglob('*')))


if __name__=="__main__":unittest.main()
