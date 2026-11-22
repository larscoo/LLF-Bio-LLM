"""Independent exploratory screening; reuse inference, parsing and answer validators.

Runs the authorized 14B configurations. Bounded Thinking is gated on stored
empirical verification for this installed GGUF runtime, never inferred from acceptance.
"""
from .paths import run_directory
import argparse
from pathlib import Path

from .backends import LMStudioBackend
from .lmstudio import LMStudioClient
from .run import (ROOT, append_json, digest, evaluate_answer, execute, now, prepare,
                  read_json, write_json)
from .schema import parse_response
from .selection import load_dataset

BASELINE = run_directory("20261015T091903Z-b6a13494")
RUN_ID = "qwen3_14b_screening_no_thinking"
STATUSES = ("Complete", "Incomplete", "Invalid format", "Timeout", "API error")


def completion_status(record):
    """Transport/truncation take precedence over retained, possibly partial JSON."""
    errors = record.get("errors", [])
    if any(e.get("category") == "timeout" for e in errors):
        return "Timeout"
    if record.get("status") == "request_failed" or not record.get("request_completed"):
        return "API error"
    diagnostics = record.get("backend_diagnostics") or {}
    if (record.get("status") == "output_truncated" or
            diagnostics.get("finish_reason") == "length" or
            (record.get("api_response") or {}).get("finish_reason") == "length"):
        return "Incomplete"
    if not (record.get("raw_response") or "").strip():
        return "Incomplete"
    if record.get("status") == "ambiguous_reasoning_output":
        return "Incomplete"
    parsed = parse_response(record["raw_response"], record["task_type"])
    return "Complete" if parsed["response_schema_valid"] else "Invalid format"


def screening_summary(rows, records):
    by_id = {r["id"]: r for r in rows}
    ids = [r["task_id"] for r in records]
    if len(set(ids)) != len(ids) or set(ids) - by_id.keys():
        raise ValueError("Duplicate/unknown screening task IDs; no retry pooling permitted.")
    tasks = []
    for record in records:
        status = completion_status(record)
        correctness, evaluation, error = "Not evaluated", None, None
        if status == "Complete":
            parsed = parse_response(record["raw_response"], record["task_type"])
            try:
                evaluation = evaluate_answer(by_id[record["task_id"]], parsed["parsed_response"]["answer"])
                result = evaluation["case"]["endantwort_korrekt"]
                correctness = "Correct" if result is True else "Incorrect" if result is False else "Not assessable"
            except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
                correctness, error = "Not assessable", str(exc)
        usage = record.get("usage") or {}
        tasks.append({"task_id": record["task_id"], "task_type": record["task_type"],
                      "attempt": 1, "completion_status": status, "answer_correctness": correctness,
                      "answer_evaluation": evaluation, "evaluation_error": error,
                      "output_tokens": usage.get("output_tokens", usage.get("total_output_tokens")),
                      "reasoning_tokens": usage.get("reasoning_tokens", usage.get("reasoning_output_tokens")),
                      "duration_seconds": record.get("response_seconds"),
                      "requested_thinking": record.get("requested_thinking"),
                      "effective_thinking": record.get("effective_thinking"),
                      "thinking_verification": record.get("thinking_verification"),
                      "explanation_assessment": "not_performed"})
    attempted = len(tasks)
    complete = sum(t["completion_status"] == "Complete" for t in tasks)
    correct = sum(t["answer_correctness"] == "Correct" for t in tasks)
    unassessable = sum(t["answer_correctness"] == "Not assessable" for t in tasks)
    def mean(key):
        values = [t[key] for t in tasks if isinstance(t[key], (int, float))]
        return {"value": sum(values) / len(values) if values else None, "observed_n": len(values)}
    completion = {"selected": len(rows), "attempted": attempted, "pending": len(rows)-attempted,
                  "complete": complete, "completion_rate": complete / attempted if attempted else None,
                  "status_counts": {s: sum(t["completion_status"] == s for t in tasks) for s in STATUSES},
                  "mean_output_tokens": mean("output_tokens"), "mean_duration_seconds": mean("duration_seconds")}
    accuracy = {"correct": correct, "attempted": attempted, "complete": complete,
                "unconditional_answer_accuracy": correct / attempted if attempted else None,
                "conditional_answer_accuracy": correct / complete if complete else None,
                "not_assessable_complete": unassessable, "assessable_complete": complete-unassessable,
                "denominator_note": "Unconditional: all attempted. Conditional: all Complete; Not assessable counted separately, not scientifically incorrect.",
                "explanation_assessment": "not_performed", "tasks": tasks}
    return completion, accuracy


class RecordingClient(LMStudioClient):
    """Journal exact submitted native payload before dispatch; never retry."""
    def __init__(self, directory, rows, **kwargs):
        super().__init__(**kwargs)
        self.directory = Path(directory)
        self.by_question = {r["question"]: r for r in rows}
        if len(self.by_question) != len(rows):
            raise ValueError("Questions must uniquely identify screening tasks.")
        journal = self.directory / "requests.jsonl"
        self.sent = set()
        if journal.exists():
            from .schema import strict_json
            self.sent = {strict_json(line)["task_id"] for line in journal.read_text().splitlines()}

    def request(self, path, payload=None, *, origin=False):
        if payload is not None:
            if path != "/api/v1/chat" or not origin:
                raise ValueError("Screening permits only native stateless chat inference.")
            row = self.by_question[payload["input"]]
            if row["id"] in self.sent:
                raise ValueError("Screening forbids another attempt for an already dispatched task.")
            append_json(self.directory / "requests.jsonl", {"task_id": row["id"], "attempt": 1,
                        "timestamp": now(), "url": self.origin + path, "timeout_seconds": self.timeout,
                        "payload": payload, "request_body": __import__("json").dumps(payload, allow_nan=False)})
            self.sent.add(row["id"])
        return super().request(path, payload, origin=origin)


def verified_budget_evidence(metadata, evidence_dir=None):
    evidence_dir = Path(evidence_dir or ROOT / "results/reports/model_screening")
    native = metadata.get("backend_specific", {}).get("model", {})
    if metadata.get("model") != "qwen3-14b" or native.get("format") != "gguf" or metadata.get("quantization") != "Q4_K_M":
        raise ValueError("Budget verification is scoped to the installed 14B GGUF Q4_K_M model.")
    if native.get("size_bytes") != 9001753376 or native.get("max_context_length", 0) < 16384:
        raise ValueError("Model identity/capabilities differ from budget verification.")
    source = read_json(evidence_dir / "installed_budget_evidence.json")
    for evidence in source.values():
        if digest(evidence["path"]) != evidence["sha256"]:
            raise ValueError("Installed API/SDK changed since budget verification.")
    proofs = []
    for name, cap, context in (("budget_probe_14b.json",16,8192), ("budget_probe_14b_32.json",32,16384)):
        path = evidence_dir / name
        probe = read_json(path)
        request, api = probe["request"], probe.get("api_response", {})
        stats, output = api.get("stats", {}), api.get("output", [])
        if (request.get("model") != "qwen3-14b" or request.get("reasoning_budget") != cap or
                request.get("context_length") != context or request.get("max_output_tokens") != 256 or
                request.get("reasoning") != "on" or
                stats.get("reasoning_output_tokens") != cap-1 or
                not any(o.get("type") == "message" and o.get("content", "").strip() for o in output)):
            raise ValueError("Separate budget behavior not verified by the stored probes.")
        proofs.append({"file": str(path), "sha256": digest(path), "budget": cap,
                       "observed_reasoning_tokens": stats["reasoning_output_tokens"]})
    return {"status": "supported_installed_api_and_empirically_verified_runtime",
            "scope": "qwen3-14b GGUF Q4_K_M on the currently inspected installation",
            "proofs": proofs, "effective_limit_echoed_by_api": False,
            "mechanism": "Backend-native reasoning-section cap; runtime closes the reasoning section at exhaustion. Single request, no custom prompt or client two-stage procedure."}


class VerifiedBudgetBackend(LMStudioBackend):
    def configuration(self, parameters, metadata):
        evidence = verified_budget_evidence(metadata)
        if parameters["thinking"] != "true" or parameters.get("reasoning_budget") != 2048 or parameters["max_tokens"] != 4096:
            raise ValueError("Only the verified screening design is permitted.")
        effective = super().configuration(parameters, metadata)
        effective["submitted_options"].update(reasoning_budget=2048, top_p=.95, top_k=20)
        effective["reasoning_budget"] = {"requested": 2048, "submitted": 2048, **evidence}
        return effective

    def generate(self, messages, parameters, effective, task_type):
        reply = super().generate(messages, parameters, effective, task_type)
        count = reply.usage.get("reasoning_tokens")
        reply.diagnostics["reasoning_budget"] = {**effective["reasoning_budget"],
            "observed_reasoning_tokens": count,
            "response_consistency": "within_submitted_cap" if type(count) is int and count <= 2048 else "unverified_or_violated",
            "note": "Observed count is not an echo of the effective limit; cap support established separately by paired probes."}
        return reply


def prepare_off(runs_dir=None, bounded=False):
    baseline = read_json(BASELINE / "config.json")
    original = read_json(BASELINE / "selected_tasks.json")["tasks"]
    dataset = ROOT / "datasets/pilot_v3"
    current, _ = load_dataset(dataset)
    by_id = {r["id"]: r for r in current}
    for old in original:
        if any(old[k] != by_id[old["id"]][k] for k in ("id", "task_type", "question", "input", "difficulty")):
            raise ValueError("Original pilot task changed.")
    parameters = {**baseline["parameters"], "model": "qwen3-14b"}
    run_id = RUN_ID
    if bounded:
        run_id = "qwen3_14b_screening_thinking_bounded"
        parameters.update(thinking="true", temperature=.6, top_p=.95, top_k=20,
                          reasoning_budget=2048, max_tokens=4096, context_size=16384, timeout=300)
    directory = prepare(dataset, runs_dir or ROOT / "results/archives/runs", run_id, "ids", 42,
                        [r["id"] for r in original], parameters, prompt_version=baseline["prompt"]["version"])
    config = read_json(directory / "config.json")
    if config["prompt"] != baseline["prompt"] or digest(directory / "response_schemas.json") != baseline["response_schemas_sha256"]:
        raise ValueError("Screening prompt/schema differs from historical baseline.")
    write_json(directory / "screening_design.json", {"configuration": "Screening C" if bounded else "Screening B", "attempts_per_task": 1,
               "baseline_run": str(BASELINE.relative_to(ROOT)), "baseline_config_sha256": digest(BASELINE / "config.json"),
               "task_content_identical_to_baseline": True, "prompt_identical_to_baseline": True,
               "response_schemas_identical_to_baseline": True, "rubric_binding_note": "v1.1 metadata only; no explanation assessment.",
               "no_retries": True, "reasoning_budget": "2048; requires paired native GGUF runtime verification" if bounded else "not applicable: Thinking OFF"})
    (directory / "requests.jsonl").touch(exist_ok=False)
    return directory


def export_summary(directory):
    from .schema import strict_json
    directory = Path(directory)
    rows = read_json(directory / "selected_tasks.json")["tasks"]
    records = [strict_json(line) for line in (directory / "responses.jsonl").read_text().splitlines()]
    completion, accuracy = screening_summary(rows, records)
    write_json(directory / "completion_summary.json", completion)
    write_json(directory / "answer_accuracy.json", accuracy)
    bounded = read_json(directory / "config.json")["parameters"]["thinking"] == "true"
    title = "Screening C: Qwen3-14B bounded Thinking ON" if bounded else "Screening B: Qwen3-14B Thinking OFF"
    sampling_note = ("Native separate reasoning_budget=2048, total output=4096, context=16384, temperature=.6, top_p=.95, top_k=20, timeout=300; seed omitted. Cap support established by separate paired probes; per-response consistency is retained." if bounded else "Native seed unsupported and omitted; top-p/top-k/repetition options omitted as in Run 2, with effective defaults unknown.")
    lines = ["# " + title, "", "One request per original pilot task. No retries or explanation assessment.", "",
             f"Completion: {completion['complete']}/{completion['attempted']}; correct/all attempted: {accuracy['correct']}/{accuracy['attempted']}; correct/Complete: {accuracy['correct']}/{accuracy['complete']}.", "",
             "Exact prompts and payloads: requests.jsonl. Original API bodies, reasoning, final messages, parsing and validator evidence: responses.jsonl.", "",
             "Configured output/context limits are submitted settings; confirmed_effective_parameters remains empty unless the API echoes them. Model metadata captures observed loaded instances separately.", "",
             sampling_note, "",
             "| Task | Completion | Answer | Output tokens | Reasoning tokens | Seconds |", "| --- | --- | --- | ---: | ---: | ---: |"]
    for t in accuracy["tasks"]:
        lines.append(f"| {t['task_type']} | {t['completion_status']} | {t['answer_correctness']} | {t['output_tokens']} | {t['reasoning_tokens']} | {t['duration_seconds']:.2f} |")
    (directory / "diagnostic_report.md").write_text("\n".join(lines) + "\n")
    return completion, accuracy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute-off", action="store_true")
    parser.add_argument("--execute-14b-bounded", action="store_true")
    parser.add_argument("--summarize", type=Path)
    args = parser.parse_args()
    if args.summarize:
        export_summary(args.summarize)
    elif args.execute_off or args.execute_14b_bounded:
        if args.execute_off and args.execute_14b_bounded:
            parser.error("Choose one configuration.")
        # Verification precedes preparing a bounded experiment or any inference.
        if args.execute_14b_bounded:
            client = LMStudioClient(timeout=300)
            verified_budget_evidence(client.metadata("qwen3-14b"))
        directory = prepare_off(bounded=args.execute_14b_bounded)
        rows = read_json(directory / "selected_tasks.json")["tasks"]
        client = RecordingClient(directory, rows, timeout=300 if args.execute_14b_bounded else 120)
        execute(directory, VerifiedBudgetBackend(client) if args.execute_14b_bounded else client)
        export_summary(directory)
        print(directory)
    else:
        parser.error("Choose --execute-off (new run only) or --summarize (offline).")


if __name__ == "__main__":
    main()
