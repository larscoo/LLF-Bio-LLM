"""Offline Ollama truncation review; preserve originals and never call a model."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
import fcntl
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from .run import now, read_json, summarize, write_json

REVIEW_NAME = "ollama_truncation_v1"
INPUTS = ("config.json", "selected_tasks.json", "responses.jsonl", "summary.json")


def sha(data):
    return hashlib.sha256(data).hexdigest()


@contextmanager
def existing_run_lock(directory):
    """Share the runner's existing lock without creating/modifying input files."""
    path = directory / "run.lock"
    if not path.exists():
        yield
        return
    with path.open("rb") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("Run is currently locked; review it after execution finishes.") from error
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def reviewed_record(record):
    """Require a completed saved Ollama response with an explicit length stop."""
    api = record.get("api_response")
    if (record.get("status") == "request_failed" or not record.get("request_completed")
            or not isinstance(api, dict) or api.get("done") is not True
            or api.get("done_reason") != "length"):
        return record, False
    item = deepcopy(record)
    item.update(status="output_truncated", answer_correct=None, answer_evaluation=None)
    item["technical_review"] = {
        "original_status": record["status"], "basis": "ollama_done_reason_length",
        "note": "Explicit server length stop. Original content, reasoning, parsing diagnostics and usage are preserved; no answer is reconstructed or scored."}
    return item, item != record


def review(directory):
    directory = Path(directory).resolve()
    with existing_run_lock(directory):
        if any((directory / name).exists() for name in ("active_request.json", "active_retry_request.json")):
            raise ValueError("Active/interrupted request marker exists; inspect the run first.")
        snapshots = {name: (directory / name).read_bytes() for name in INPUTS}
        hashes = {name: sha(data) for name, data in snapshots.items()}
        config = json.loads(snapshots["config.json"])
        if config["parameters"].get("backend") != "ollama":
            raise ValueError("This review supports Ollama runs only.")
        selected = json.loads(snapshots["selected_tasks.json"])["tasks"]
        lines = snapshots["responses.jsonl"].splitlines(keepends=True)
        records = [json.loads(line) for line in lines]
        ids = [r["task_id"] for r in records]
        selected_ids = [r["id"] for r in selected]
        if (len(set(selected_ids)) != len(selected_ids) or len(set(ids)) != len(ids)
                or set(ids) != set(selected_ids)):
            raise ValueError("Review requires exactly one terminal result per selected task.")
        destination = directory / "technical_reviews" / REVIEW_NAME
        reviewer_hash = sha(Path(__file__).read_bytes())
        if destination.exists():
            manifest = read_json(destination / "manifest.json")
            if manifest["input_sha256"] != hashes or manifest["reviewer_sha256"] != reviewer_hash:
                raise ValueError("Existing review has different inputs/reviewer; refusing to overwrite it.")
            for name, expected in manifest["output_sha256"].items():
                if sha((destination / name).read_bytes()) != expected:
                    raise ValueError("Existing review output hash mismatch: " + name)
            return read_json(destination / "review.json")
        outputs, reviewed, changes = [], [], []
        for line, record in zip(lines, records):
            item, changed = reviewed_record(record)
            reviewed.append(item)
            outputs.append((json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n").encode() if changed else line)
            if changed:
                changes.append({"task_id": record["task_id"], "old_status": record["status"],
                                "new_status": item["status"], "basis": "ollama_done_reason_length"})
        original_summary = json.loads(snapshots["summary.json"])
        summary = summarize(selected, reviewed, "finished")
        report = {"review_version": "1.0", "created_at": now(), "source_run": str(directory),
                  "changes": changes, "input_sha256": hashes,
                  "original_overall": original_summary["overall"], "reviewed_overall": summary["overall"],
                  "inference_requests": 0, "originals_modified": False,
                  "policy": "Only explicit completed Ollama length stops are classified as truncation. Timeouts and other errors remain unchanged. No JSON repair, resampling or explanation assessment."}
        destination.parent.mkdir(exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=".ollama-review-", dir=destination.parent))
        try:
            (staging / "responses.reviewed.jsonl").write_bytes(b"".join(outputs))
            write_json(staging / "summary.reviewed.json", summary)
            write_json(staging / "review.json", report)
            for name, expected in hashes.items():
                if sha((directory / name).read_bytes()) != expected:
                    raise ValueError("Run changed during review; no review published.")
            write_json(staging / "manifest.json", {"input_sha256": hashes, "reviewer_sha256": reviewer_hash,
                "output_sha256": {p.name: sha(p.read_bytes()) for p in staging.iterdir() if p.is_file()}})
            staging.rename(destination)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
        return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="*", type=Path)
    parser.add_argument("--runs-root", type=Path, help="Review immediate Ollama run directories only.")
    args = parser.parse_args(argv)
    if bool(args.directories) == bool(args.runs_root):
        parser.error("Specify directories or --runs-root, exclusively.")
    directories = args.directories
    if args.runs_root:
        directories = [p for p in sorted(args.runs_root.iterdir()) if p.is_dir() and (p / "config.json").is_file()
                       and read_json(p / "config.json")["parameters"].get("backend") == "ollama"]
    failed = False
    for directory in directories:
        try:
            report = review(directory)
            print(json.dumps({"run": str(directory), "changes": len(report["changes"]),
                              "overall": report["reviewed_overall"]}, ensure_ascii=False))
        except (ValueError, OSError) as error:
            print(json.dumps({"run": str(directory), "error": str(error)}))
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
