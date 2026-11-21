"""Offline technical review of native token-boundary truncation; no generation."""
from copy import deepcopy
import json
from pathlib import Path

from .run import read_json, write_json, summarize, digest, now


def review(directory):
    directory = Path(directory)
    if (directory / "repair_manifest.json").exists():
        raise ValueError("This run has per-attempt repair settings. The original uniform-budget review must not overwrite repaired artifacts; use active_revision.json and repair_manifest.json.")
    config = read_json(directory / "config.json")
    original = [json.loads(line) for line in (directory / "responses.jsonl").read_text().splitlines()]
    if len(original) != 7 or len({r["task_id"] for r in original}) != 7:
        raise ValueError("Review requires seven terminal samples; it never generates missing results.")
    maximum = config["parameters"]["max_tokens"]
    reviewed, changes = [], []
    for record in original:
        item = deepcopy(record)
        item["model_quantization"] = (config.get("model_metadata") or {}).get("quantization")
        item["generation_parameters"] = {
            "requested": config["parameters"],
            "submitted": (config.get("effective_configuration") or {}).get("submitted_options"),
            "confirmed_effective": (config.get("effective_configuration") or {}).get("confirmed_effective_parameters"),
            "verification_note": "Submitted settings are not claimed as independently confirmed runtime settings; per-response Thinking evidence is recorded separately."}
        usage = record.get("usage") or {}
        if (usage.get("output_tokens") == maximum - 1 and not (record.get("raw_response") or "").strip()
                and isinstance(usage.get("reasoning_tokens"), (int, float)) and usage["reasoning_tokens"] > 0
                and not (record.get("backend_diagnostics") or {}).get("finish_reason")):
            item.update(status="output_truncated", answer_correct=None, answer_evaluation=None)
            item["technical_review"] = {"original_status": record["status"], "basis": "empty_final_at_budget_minus_one",
                "note": "Conservative inference: native MLX reserved one token at the output boundary; no final JSON. Not a demonstrated scientific error."}
            changes.append({"task_id": item["task_id"], **item["technical_review"]})
        reviewed.append(item)
    (directory / "responses.reviewed.jsonl").write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in reviewed), encoding="utf-8")
    selected = read_json(directory / "selected_tasks.json")["tasks"]
    write_json(directory / "summary.reviewed.json", summarize(selected, reviewed, "finished"))
    report = read_json(directory / "comparison.json")
    results = {r["task_id"]: r for r in reviewed}
    for row in report["comparison"]:
        item = results[row["task_id"]]
        row["run3"]["original_status"] = row["run3"]["status"]
        row["run3"]["status"] = item["status"]
        row["run3"]["technical_review"] = item.get("technical_review")
    report["technical_review"] = {"timestamp": now(), "changes": changes,
        "original_responses_sha256": digest(directory / "responses.jsonl"),
        "reviewed_responses_sha256": digest(directory / "responses.reviewed.jsonl"),
        "reason": "Observed native output count can be budget minus one when final output is absent. Raw outcomes and original classifications remain unchanged; revised statuses are explicit.",
        "inference_code_snapshot": "inference_source_snapshot/", "inference_requests": 0}
    templates = [json.loads(line) for line in (directory / "run3_assessments.v1.1.jsonl").read_text().splitlines()]
    for annotation in templates:
        item = results[annotation["task_id"]]
        annotation["source_response_status"] = item["status"]
        annotation["candidate_requires_inspection"] = item["status"] != "completed"
        annotation["source_response_file"] = "responses.reviewed.jsonl"
    (directory / "run3_assessments.v1.1.reviewed.jsonl").write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in templates), encoding="utf-8")
    write_json(directory / "comparison.reviewed.json", report)
    lines = ["# Run 3 comparison after offline technical truncation review", "",
             "No model calls or scientific explanation assessments were performed by this review. Original responses and comparison are preserved.", "",
             "| Task ID | Run 2 answer | Run 3 answer | Run 3 status | Reasoning tokens |", "| --- | --- | --- | --- | --- |"]
    label = lambda value: "Correct" if value is True else "Incorrect" if value is False else "Not evaluable"
    for row in report["comparison"]:
        new = row["run3"]
        lines.append(f"| {row['task_id']} | {label(row['run2']['answer_correct'])} | {label(new['answer_correct'])} | {new['status']} | {new['usage'].get('reasoning_tokens')} |")
    lines += ["", "The 4096-token budget was fixed before the diagnostic and pilot. Samples were not retried. Empty final output at 4095 reported tokens is conservatively classified as truncation; no native finish reason is fabricated.",
              "", "All configuration changes, sampling/weights limitations and explanation-annotation caveats in `comparison.md` still apply. Complete explanations and timings are in `comparison.reviewed.json`. Fresh v1.1 templates contain final explanations only and remain unscored."]
    (directory / "comparison.reviewed.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    review(args.directory)
