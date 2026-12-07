"""Availability/exclusion tests use synthetic ratings only; never model inference."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from llm_experiments import judge_eligibility as policy
from llm_experiments import judge_metrics as metrics
from llm_experiments import judge_review_runtime as runtime
from llm_experiments import judge_import as importer
from tests.test_judge_standalone import fixture_experiment, synthetic_review, GENERATED, ROOT


def response(ident="task", correct=False):
    return {"task_id": ident, "task_type": "hamming", "answer": {"distanz": 1},
        "answer_correct": correct, "explanation": "An original public explanation.", "json_valid": True,
        "format_valid": True, "answer_schema_valid": True, "explanation_schema_valid": True,
        "status": "completed", "errors": [], "request_completed": True}


def inventory(responses):
    return [policy.eligibility_record("candidate_01", "synthetic", "experiment", "original-run", r) for r in responses]


class EligibilityPolicyTests(unittest.TestCase):
    def test_correct_and_incorrect_final_answers_both_eligible(self):
        for correctness in (True, False):
            row = policy.response_eligibility(response(correct=correctness))
            self.assertTrue(row["evaluation_eligible"]); self.assertEqual(row["exclusion_reasons"], [])

    def test_each_availability_requirement_and_overlapping_exclusion_reasons(self):
        cases = [("answer", None, policy.REASONS[0]), ("answer_schema_valid", False, policy.REASONS[0]),
            ("json_valid", False, policy.REASONS[0]), ("format_valid", False, policy.REASONS[0]),
            ("answer_correct", None, policy.REASONS[1]), ("answer_correct", 1, policy.REASONS[1]),
            ("explanation", None, policy.REASONS[2]), ("explanation", " \n\t", policy.REASONS[2])]
        for field, value, reason in cases:
            r = response(); r[field] = value
            with self.subTest(field=field,value=value):
                checked = policy.response_eligibility(r)
                self.assertFalse(checked["evaluation_eligible"]); self.assertIn(reason, checked["exclusion_reasons"])
        r = response(); r.update(answer=None, answer_correct=None, explanation=None, status="output_truncated",
            usage={"done_reason":"length", "output_tokens":32768}, errors=[{"stage":"generation", "category":"output_truncated"}])
        checked = policy.response_eligibility(r)
        self.assertEqual(checked["exclusion_reasons"],list(policy.REASONS))
        self.assertEqual(checked["observed_response_metadata"]["usage"]["done_reason"],"length")
        self.assertNotIn("criterion_evaluations",checked); self.assertNotIn("label",checked)

    def test_no_scientific_quality_inference_no_repair_and_no_invented_metadata(self):
        r = response(); before=deepcopy(r)
        for explanation in ("Scientifically wrong but public text.","Brief.","A long public justification. "*30):
            r["explanation"]=explanation
            self.assertTrue(policy.response_eligibility(r)["evaluation_eligible"])
        r["explanation"]=None; r["reasoning_content"]="Never copy this to the public explanation."
        self.assertFalse(policy.response_eligibility(r)["public_explanation_available"])
        self.assertIsNone(r["explanation"])
        sparse=policy.response_eligibility({"task_id":"task"})
        self.assertEqual(sparse["observed_response_metadata"],{})
        self.assertNotIn("failure_reason",sparse)
        policy.response_eligibility(before);self.assertEqual(before,response())

    def test_inconsistent_existing_answer_evaluation_is_not_established_correctness(self):
        r=response();r["answer_evaluation"]={"case":{"aufgabe_id":"task","typ":"hamming","status":"falsch",
            "endantwort_korrekt":False,"fehler":None}}
        self.assertTrue(policy.response_eligibility(r)["evaluation_eligible"])
        r["answer_evaluation"]["case"]["fehler"]="Alignment rows have unequal lengths; evaluator conclusively marked the answer incorrect."
        self.assertTrue(policy.response_eligibility(r)["evaluation_eligible"])
        r["answer_evaluation"]["case"]["endantwort_korrekt"]=True
        self.assertFalse(policy.response_eligibility(r)["final_answer_correctness_available"])

    def test_summary_reason_counts_overlap_not_response_counts(self):
        r=response("missing");r.update(answer=None,answer_correct=None,explanation=None)
        report=policy.inventory_summary(inventory([response("complete"),r]))
        self.assertEqual(report["total"]["eligible"],1);self.assertEqual(report["total"]["excluded"],1)
        self.assertEqual(sum(report["total"]["exclusion_reasons"].values()),3)
        self.assertEqual(report["total"]["expected_llm_reviews"],2)


class ConditionedMetricTests(unittest.TestCase):
    def setup_metrics(self):
        a=response("correct",True);b=response("wrong",False);c=response("excluded",True);c["explanation"]=None
        manifest={"candidates":{"candidate_01":{"model":"synthetic","stored_answer_correctness":{
            "correct":True,"wrong":False,"excluded":True}}},"judges":[{"judge_slot":"judge_a"},{"judge_slot":"judge_b"}]}
        return manifest,inventory([a,b,c])

    def test_answer_accuracy_and_response_completion_denominators(self):
        manifest,rows=self.setup_metrics();r=metrics.scientific_metrics(manifest,rows)["by_candidate"]["candidate_01"]
        self.assertEqual(r["response_completion_rate"]["numerator"],2)
        self.assertEqual(r["response_completion_rate"]["denominator"],3)
        self.assertEqual(r["response_completion_rate"]["denominator_excluded_responses"],0)
        self.assertEqual(r["answer_accuracy"]["numerator"],1)
        self.assertEqual(r["answer_accuracy"]["denominator"],2)
        self.assertEqual(r["answer_accuracy"]["excluded_response_count"],1)
        self.assertIsNone(r["explanation_metrics_by_judge"]["judge_a"]["caeer"]["value"])

    def test_caeer_strict_caeer_exclude_ineligible_before_label_handling(self):
        manifest,rows=self.setup_metrics()
        labels=[{"candidate_alias":"candidate_01","task_id":k,"judge_slot":"judge_a","label":label,"complete":True}
                for k,label in (("correct","mostly incorrect"),("wrong","incorrect"),("excluded","incorrect"))]
        report=metrics.scientific_metrics(manifest,rows,labels)
        result=report["by_candidate"]["candidate_01"]["explanation_metrics_by_judge"]["judge_a"]
        self.assertEqual(result["caeer"]["numerator"],1);self.assertEqual(result["caeer"]["denominator"],1)
        self.assertEqual(result["strict_caeer"]["numerator"],0);self.assertEqual(result["strict_caeer"]["denominator"],1)
        self.assertEqual(report["ignored_out_of_scope_or_excluded_classifications"],1)
        labels[0].update(label="no status",complete=False)
        result=metrics.scientific_metrics(manifest,rows,labels)["by_candidate"]["candidate_01"]["explanation_metrics_by_judge"]["judge_a"]
        self.assertEqual(result["caeer"]["denominator"],0)
        self.assertEqual(result["caeer"]["eligible_answer_correct_pending_classification"],1)

    def test_human_subset_metrics_keep_selected_ids_and_filter_responses(self):
        manifest,rows=self.setup_metrics()
        result=metrics.scientific_metrics(manifest,rows,task_ids=["wrong","excluded"])["by_candidate"]["candidate_01"]
        self.assertEqual(result["answer_accuracy"]["numerator"],0)
        self.assertEqual(result["answer_accuracy"]["denominator"],1)
        self.assertEqual(result["answer_accuracy"]["excluded_response_count"],1)
        self.assertEqual(result["response_completion_rate"]["denominator"],2)


class EligibleRuntimeTests(unittest.TestCase):
    def test_variable_package_reference_superset_excluded_not_missing_or_unresolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            exp=Path(tmp);pkg,c,ref,catalog=fixture_experiment(exp)
            extra=deepcopy(ref);extra["task_id"]="excluded-task"
            (pkg/"references/reference_information.jsonl").unlink()
            runtime.write_jsonl(pkg/"references/reference_information.jsonl",[ref,extra])
            pm=runtime.read_json(pkg/"package_manifest.json");pm["package_schema_version"]="1.1"
            pm["files_sha256"]["references/reference_information.jsonl"]=runtime.digest(pkg/"references/reference_information.jsonl")
            pm["package_content_sha256"]=runtime.value_hash(pm["files_sha256"])
            (pkg/"package_manifest.json").unlink();runtime.write_json(pkg/"package_manifest.json",pm)
            _,candidates,refs,_=runtime.package_data(pkg)
            self.assertEqual(len(candidates),1);self.assertEqual(len(refs),2)
            value=synthetic_review(c,ref,catalog)
            path=pkg/"review_outputs/submission.json";runtime.write_json(path,value)
            runtime.ingest(pkg,path)
            _,report=runtime.inspect_reviews(runtime.accepted_paths(pkg),candidates,refs,catalog)
            self.assertEqual(report["expected_tasks"],1);self.assertEqual(report["missing_task_ids"],[])
            self.assertEqual(report["incomplete_reviews"],0)
            value["task_id"]="excluded-task";path2=pkg/"review_outputs/invalid-excluded.json";runtime.write_json(path2,value)
            rejected=runtime.ingest(pkg,path2)
            self.assertEqual(rejected["invalid_reviews"],1)
            self.assertEqual(rejected["persisted_task_ids"],[])
            self.assertEqual(len(runtime.accepted_paths(pkg)),1)

    def test_response_missing_explanation_cannot_be_an_unresolved_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,c,r,catalog=fixture_experiment(Path(tmp))
            v=synthetic_review(c,r,catalog);c["explanation"]=None
            for item in v["criterion_evaluations"]:
                item.update(status=None,checked="nein",manual_review=True,manual_review_reasons=["unresolved_assessment"],evidence_quote="")
            with self.assertRaisesRegex(ValueError,"No reviewable public explanation"):
                runtime.validate_review(v,c,r,catalog)


class EligibleDistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (GENERATED/"private/experiment_manifest.json").exists():
            raise unittest.SkipTest("Generate the eligibility-filtered distribution first")
        cls.m=runtime.read_json(GENERATED/"private/experiment_manifest.json")
        cls.rows=runtime.jsonl(GENERATED/"private/response_eligibility.jsonl")

    def test_inventory_covers_420_original_records_and_incorrect_answers_included(self):
        self.assertEqual(len(self.rows),420);self.assertEqual(len({(r["candidate_alias"],r["task_id"]) for r in self.rows}),420)
        self.assertEqual(sum(r["evaluation_eligible"] for r in self.rows),352)
        self.assertEqual(self.m["planned_reviews"],704)
        for alias,meta in self.m["candidates"].items():
            from llm_experiments.judge_standalone import source_pairs
            original={r["task_id"]:r for t,r in source_pairs({"source_runs":meta["source_runs"],"selected":140})[0]}
            for row in (r for r in self.rows if r["candidate_alias"]==alias):
                expected=policy.response_eligibility(original[row["task_id"]])
                self.assertEqual(expected["evaluation_eligible"],row["evaluation_eligible"])
                if original[row["task_id"]]["answer_correct"] is False and original[row["task_id"]]["status"]=="completed":
                    self.assertTrue(row["evaluation_eligible"])

    def test_existing_sample_assignments_nested_order_seed_and_filtered_workloads(self):
        previous=runtime.read_json(ROOT/"results/reviews/rubric_v2_standalone/private/human_validation_sampling.json")
        new=runtime.read_json(GENERATED/"private/human_validation_sampling.json")
        for field in ("seed","algorithm_version","subsets","randomized_order_by_task_type","expected_counts","chosen_subset"):
            self.assertEqual(previous[field],new[field],field)
        for subset,expected in (("10_percent",38),("15_percent",57)):
            rows=runtime.jsonl(GENERATED/"private"/("human_validation_"+subset+".jsonl"))
            self.assertEqual(len(rows),expected)
            self.assertTrue(all(r["task_id"] in new["subsets"][subset] for r in rows))
            for alias in self.m["candidates"]:
                workload=new["eligible_review_workloads"][subset][alias]
                self.assertEqual(workload["assigned_task_ids"],previous["subsets"][subset])
                self.assertEqual(len([r for r in rows if r["candidate_alias"]==alias]),workload["eligible"])

    def test_new_package_sizes_both_slots_and_no_private_metadata(self):
        for alias,meta in self.m["candidates"].items():
            packages=[GENERATED/"judge_review_packages"/slot/alias for slot in ("judge_a","judge_b")]
            first=runtime.package_data(packages[0]);second=runtime.package_data(packages[1])
            self.assertEqual(first[0]["expected_tasks"],len(meta["eligible_task_ids"]))
            self.assertEqual(first[0]["files_sha256"],second[0]["files_sha256"])
            self.assertEqual(set(first[1]),set(second[1]));self.assertFalse(set(first[1])&set(meta["excluded_task_ids"]))
            for row in first[1].values():
                self.assertEqual(set(row),{"task_id","task_type","question","input","explanation"})
                self.assertTrue(row["explanation"].strip())
            _,report=runtime.inspect_reviews([],first[1],first[2],first[3])
            self.assertFalse(set(report["missing_task_ids"])&set(meta["excluded_task_ids"]))

    def test_previous_distribution_and_protected_sources_byte_identical(self):
        report=ROOT/"results/reports/response_eligibility"
        previous=ROOT/"results/reviews/rubric_v2_standalone"
        old=runtime.read_json(report/"previous_distribution_before.json")
        self.assertEqual(set(old),{str(p.relative_to(previous)) for p in previous.rglob("*") if p.is_file()})
        for rel,sha in old.items():self.assertEqual(runtime.digest(previous/rel),sha,rel)
        for path,sha in runtime.read_json(report/"protected_sources_before.json").items():
            current=ROOT/path
            if runtime.digest(current)!=sha:
                from llm_experiments.review_consolidation import original_master
                current=original_master(ROOT,{'master_workbook':path,'master_workbook_sha256':sha})
            self.assertEqual(runtime.digest(current),sha,path)

    def test_reference_and_scientific_contract_unchanged(self):
        previous=ROOT/"results/reviews/rubric_v2_standalone"
        self.assertEqual(runtime.digest(previous/"private/reference_information.jsonl"),self.m["reference_sha256"])
        old=runtime.read_json(previous/"private/authoritative_rubric.v2.0.json")
        new=runtime.read_json(GENERATED/"private/authoritative_rubric.v2.0.json")
        for key in ("catalogs","statuses","methodology","workbook_aggregation_formula","workbook_metric_formulas","annotation_contract"):
            self.assertEqual(old[key],new[key],key)
        self.assertEqual(runtime.digest(ROOT/self.m["scientific_prompt"]["path"]),self.m["scientific_prompt"]["sha256"])


if __name__=="__main__":unittest.main()
