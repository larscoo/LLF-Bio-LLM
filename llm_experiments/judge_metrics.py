"""Eligibility-conditioned descriptive metrics; no new scientific assessments.

CAEER/Strict CAEER reuse the existing workbook denominator and numerator rules.
Input labels remain explicit external reviewer results; missing labels never
become negative, positive, or excluded response decisions.
"""
from collections import Counter

from dataset_pipeline import rubric_v20 as rubric


def fraction(numerator, denominator, excluded, **extra):
    return {"numerator": numerator, "denominator": denominator,
        "value": numerator / denominator if denominator else None,
        "excluded_response_count": excluded, **extra}


def scientific_metrics(manifest, eligibility, classifications=(), *, task_ids=None):
    """Filter response eligibility first; preserve unresolved assessment semantics.

    task_ids optionally restricts the already assigned human subset without
    resampling. Four-way completed labels are the existing caeer() contract.
    Reviewer labels are reported separately by judge slot, never pooled as if
    multiple reviewers represented independent candidate responses.
    """
    selected = set(task_ids) if task_ids is not None else None
    rows = [r for r in eligibility if selected is None or r["task_id"] in selected]
    by_key = {(r["candidate_alias"], r["task_id"]): r for r in rows}
    if len(by_key) != len(rows):
        raise ValueError("Duplicate eligibility record")
    candidates = manifest["candidates"]; labels = {}; ignored = 0
    slots = {j["judge_slot"] for j in manifest["judges"]}
    allowed_labels = {"correct", "mostly correct", "mostly incorrect", "incorrect", "no status"}
    for row in classifications:
        key = (row["candidate_alias"], row["task_id"])
        if key not in by_key or not by_key[key]["evaluation_eligible"]:
            ignored += 1
            continue
        slot = row["judge_slot"]
        if slot not in slots or row["label"] not in allowed_labels:
            raise ValueError("Unknown judge slot or explanation label")
        label_key = (*key, slot)
        if label_key in labels:
            raise ValueError("Duplicate classification for candidate/task/judge")
        if row["label"] != "no status" and row.get("complete") is not True:
            raise ValueError("An incomplete assessment cannot have a completed classification")
        labels[label_key] = row
    result = {}
    for alias, metadata in candidates.items():
        scope = [r for r in rows if r["candidate_alias"] == alias]
        eligible = [r for r in scope if r["evaluation_eligible"]]
        ids = {r["task_id"] for r in eligible}; excluded = len(scope) - len(eligible)
        answers = metadata["stored_answer_correctness"]
        if any(type(answers[k]) is not bool for k in ids):
            raise ValueError("Eligible response lacks established final-answer correctness")
        correct = sum(answers[k] is True for k in ids)
        metrics = {"model": metadata["model"], "attempted": len(scope), "eligible": len(ids), "excluded": excluded,
            "response_completion_rate": fraction(len(ids), len(scope), excluded,
                denominator_population="all attempted candidate tasks", denominator_excluded_responses=0),
            "answer_accuracy": fraction(correct, len(ids), excluded,
                denominator_population="eligible responses only", incorrect_eligible_responses=len(ids) - correct),
            "explanation_metrics_by_judge": {}}
        for slot in sorted(slots):
            scored = [labels[(alias, k, slot)] for k in ids if (alias, k, slot) in labels
                      and labels[(alias, k, slot)]["label"] != "no status"]
            # Exactly the existing four-way-label denominator, no inferred labels.
            caeer_rows = [{"answer_correctness": answers[r["task_id"]], "explanation_label": r["label"]} for r in scored]
            caeer = rubric.caeer(caeer_rows); strict = rubric.caeer(caeer_rows, strict=True)
            completed_ids = {r["task_id"] for r in scored}
            pending_correct = sum(answers[k] is True for k in ids - completed_ids)
            shared = {"excluded_response_count": excluded,
                "denominator_population": "eligible answer-correct responses with a completed four-way explanation classification",
                "eligible_answer_correct_pending_classification": pending_correct}
            metrics["explanation_metrics_by_judge"][slot] = {
                "caeer": {**caeer, **shared}, "strict_caeer": {**strict, **shared},
                "classification_counts": dict(Counter(r["label"] for r in scored)),
                "completed_classifications": len(scored), "eligible_without_completed_classification": len(ids) - len(scored),
                "excluded_response_count": excluded,
                "classification_basis": "completed deterministic reviewer classifications; researcher confirmation/adjudication remains separate"}
        result[alias] = metrics
    return {"metrics_schema_version": "1.0", "eligibility_policy_version": "1.0",
        "population": "scientific quality conditional on successful response completion",
        "selection_bias": "Conditioning on response completion may change task difficulty and response composition differently across models. These metrics are not historical benchmark accuracy.",
        "ignored_out_of_scope_or_excluded_classifications": ignored, "by_candidate": result}
