"""Read existing immutable dataset files and choose deterministic subsets."""
import hashlib
from pathlib import Path
import random

from benchmark.evaluate import load_document
from dataset_pipeline.generate import TASK_TYPES
from dataset_pipeline.rubrics import CATALOG_FILES
from .schema import strict_json

LEVELS = ("easy", "medium", "hard")


def load_dataset(directory):
    directory = Path(directory)
    manifest, _ = load_document(directory / "manifest.json")
    for name, digest in manifest["files_sha256"].items():
        if Path(name).name != name or hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Dataset file hash mismatch or invalid filename: {name}")
    rows = [strict_json(line) for line in (directory / "dataset.jsonl").read_text(encoding="utf-8").splitlines()]
    questions = [strict_json(line) for line in (directory / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
    tasks, _ = load_document(directory / "tasks.json")
    def indexed(values, key):
        result = {r[key]: r for r in values}
        if len(result) != len(values):
            raise ValueError("Duplicate dataset ID.")
        return result
    qmap, tmap = indexed(questions, "id"), indexed(tasks["aufgaben"], "id")
    rmap = indexed(rows, "id")
    if not rows or set(rmap) != set(qmap) or set(rmap) != set(tmap):
        raise ValueError("Dataset/question/task ID sets disagree.")
    for r in rows:
        q, t = qmap[r["id"]], tmap[r["id"]]
        if (q["question"] != r["question"] or q["task_type"] != r["task_type"] or t["typ"] != r["task_type"] or t["eingabe"] != r["input"]):
            raise ValueError("Dataset/question/task contents disagree.")
        if r["difficulty"]["version"] != "1.0" or r["difficulty"]["level"] not in LEVELS or r["rubric"]["version"] not in CATALOG_FILES or r["rubric"]["version"] != manifest["rubric_version"]:
            raise ValueError("Expected Difficulty v1.0 and a supported, manifest-consistent rubric version.")
    # Small offline snapshot; gold answers and reference evidence are not needed.
    selected_rows = [{"id": r["id"], "task_type": r["task_type"], "question": qmap[r["id"]]["question"],
                      "input": r["input"], "difficulty": r["difficulty"], "rubric_version": r["rubric"]["version"]} for r in rows]
    return selected_rows, manifest


def select(rows, mode="smoke", seed=42, task_ids=None):
    rng = random.Random(seed)
    by_id = {r["id"]: r for r in rows}
    chosen, events = [], []
    if mode == "ids":
        if not task_ids or len(set(task_ids)) != len(task_ids) or set(task_ids) - by_id.keys():
            raise ValueError("Explicit IDs must be known, nonempty and unique.")
        chosen = [by_id[i] for i in task_ids]
    elif mode == "full":
        chosen = sorted(rows, key=lambda r: (TASK_TYPES.index(r["task_type"]), r["id"]))
    elif mode in ("smoke", "stratified"):
        for kind in TASK_TYPES:
            available = sorted((r for r in rows if r["task_type"] == kind), key=lambda r: r["id"])
            if len(available) < (1 if mode == "smoke" else 3):
                raise ValueError(f"Not enough distinct questions for {kind} in {mode} mode.")
            for requested in ((None,) if mode == "smoke" else LEVELS):
                pool = [r for r in available if requested is None or r["difficulty"]["level"] == requested]
                substitution = not pool
                if substitution:
                    distance = min(abs(LEVELS.index(r["difficulty"]["level"]) - LEVELS.index(requested)) for r in available)
                    pool = [r for r in available if abs(LEVELS.index(r["difficulty"]["level"]) - LEVELS.index(requested)) == distance]
                row = rng.choice(pool)
                available.remove(row)
                chosen.append(row)
                events.append({"task_id": row["id"], "task_type": kind, "requested_level": requested,
                               "selected_level": row["difficulty"]["level"], "substitution": substitution,
                               "reason": "Requested level unavailable among remaining questions; nearest level chosen with seeded tie-break." if substitution else None})
    else:
        raise ValueError(f"Unknown selection mode: {mode}")
    return chosen, {"mode": mode, "seed": seed, "task_ids": [r["id"] for r in chosen], "events": events,
                    "procedure_version": "1.0", "procedure": "Canonical type/ID ordering; seeded uniform choice. Stratification chooses easy/medium/hard without replacement; nearest-level fallback is logged."}
