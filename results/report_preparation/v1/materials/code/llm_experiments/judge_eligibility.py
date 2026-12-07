"""Trusted response availability policy, independent of scientific prose quality.

Read stored parsing/evaluation metadata only. Never repair, reparse, rescore or
regenerate a model response. This module is NOT shipped to scientific judges.
"""
from collections import Counter
from copy import deepcopy

POLICY_VERSION = "1.0"
REASONS = ("final_answer_unavailable_or_not_evaluable", "final_answer_correctness_unavailable",
           "public_explanation_unavailable_or_empty")


def response_eligibility(response):
    answer_available = (isinstance(response.get("answer"), dict)
        and all(response.get(k) is True for k in ("json_valid", "format_valid", "answer_schema_valid")))
    correctness_available = type(response.get("answer_correct")) is bool
    evaluation = response.get("answer_evaluation")
    if isinstance(evaluation, dict) and isinstance(evaluation.get("case"), dict):
        case = evaluation["case"]
        correctness_available = (correctness_available and case.get("status") in ("korrekt", "falsch")
            and type(case.get("endantwort_korrekt")) is bool
            and case["endantwort_korrekt"] == response["answer_correct"]
            and case.get("aufgabe_id") == response.get("task_id")
            and case.get("typ") == response.get("task_type"))
        # A conclusive 'falsch'/False result may include a diagnostic explaining
        # why an alignment is invalid. That is established incorrectness, not
        # unavailable correctness; keep the complete response eligible.
    explanation_available = isinstance(response.get("explanation"), str) and bool(response["explanation"].strip())
    flags = (answer_available, correctness_available, explanation_available)
    reasons = [reason for reason, available in zip(REASONS, flags) if not available]
    observed = {k: deepcopy(response[k]) for k in ("status", "request_completed", "errors", "json_valid",
        "format_valid", "answer_schema_valid", "explanation_schema_valid", "response_schema_valid") if k in response}
    usage = response.get("usage")
    if isinstance(usage, dict):
        observed["usage"] = {k: deepcopy(usage[k]) for k in ("done_reason", "finish_reason", "output_tokens", "eval_count") if k in usage}
    return {"eligibility_policy_version": POLICY_VERSION, "final_answer_available": answer_available,
        "final_answer_correctness_available": correctness_available, "public_explanation_available": explanation_available,
        "evaluation_eligible": all(flags), "exclusion_reasons": reasons, "observed_response_metadata": observed}


def eligibility_record(alias, model, experiment_id, run_id, response):
    return {"candidate_alias": alias, "candidate_model": model, "experiment_id": experiment_id,
        "run_id": run_id, "task_id": response["task_id"], "task_type": response["task_type"],
        "attempted": True, **response_eligibility(response)}


def count_group(rows):
    eligible = sum(row["evaluation_eligible"] for row in rows)
    reasons = Counter(reason for row in rows for reason in row["exclusion_reasons"])
    patterns = Counter(" + ".join(row["exclusion_reasons"]) for row in rows if row["exclusion_reasons"])
    return {"attempted": len(rows), "eligible": eligible, "excluded": len(rows) - eligible,
        "expected_reviews_per_judge": eligible, "expected_llm_reviews": 2 * eligible,
        "exclusion_reasons": dict(reasons), "exclusion_reason_combinations": dict(patterns),
        "observed_excluded_status_counts": dict(Counter(r["observed_response_metadata"]["status"] for r in rows
            if not r["evaluation_eligible"] and "status" in r["observed_response_metadata"])),
        "excluded_without_recorded_status": sum(not r["evaluation_eligible"] and "status" not in r["observed_response_metadata"] for r in rows)}


def inventory_summary(rows):
    aliases = sorted({r["candidate_alias"] for r in rows})
    return {"eligibility_policy_version": POLICY_VERSION, "total": count_group(rows),
        "by_candidate": {alias: {"model": next(r["candidate_model"] for r in rows if r["candidate_alias"] == alias),
            **count_group([r for r in rows if r["candidate_alias"] == alias]),
            "by_task_type": {kind: count_group([r for r in rows if r["candidate_alias"] == alias and r["task_type"] == kind])
                for kind in sorted({r["task_type"] for r in rows})}} for alias in aliases},
        "note": "Exclusion reasons overlap; reason counts must not be summed as response counts."}


def filter_validation_sample(sample, eligibility, candidate_rows):
    """Filter responses under existing ID assignments; never redraw task IDs."""
    lookup = {(r["candidate_alias"], r["task_id"]): r for r in eligibility}
    inputs = {}; workloads = {}
    for name, ids in sample["subsets"].items():
        chosen = set(ids); inputs[name] = []; workloads[name] = {}
        for alias, rows in candidate_rows.items():
            selected = [lookup[(alias, ident)] for ident in ids]
            workloads[name][alias] = {"assigned_task_ids": list(ids), **count_group(selected),
                "eligible_task_ids": [r["task_id"] for r in selected if r["evaluation_eligible"]],
                "excluded_task_ids": [r["task_id"] for r in selected if not r["evaluation_eligible"]],
                "by_task_type": {kind: count_group([r for r in selected if r["task_type"] == kind])
                    for kind in sorted({r["task_type"] for r in selected})}}
            inputs[name].extend({"candidate_alias": alias, **row} for row in rows
                                if row["task_id"] in chosen and lookup[(alias, row["task_id"])]["evaluation_eligible"])
    return inputs, workloads
