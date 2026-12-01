"""Portable, standard-library-only scientific review contract and batch tools.

This exact file is copied into standalone packages and reused by the trusted
importer. It checks structure and provenance, never generates scientific ratings
or derives explanation classifications in the reviewing environment.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import shutil

SCHEMA_VERSION = "2.1"
MANUAL_REASONS = ("re_incorrect", "unresolved_assessment", "unresolved_applicability",
                  "rubric_conflict", "reference_conflict", "additional_scientific_error")
TOP_FIELDS = ("review_schema_version", "rubric_version", "task_id", "task_type",
              "criterion_evaluations", "additional_scientific_errors", "verification_calculations")
ITEM_FIELDS = ("criterion_id", "dimension", "description", "applicability",
               "task_level_applicable", "vc_claim_applicability", "status", "justification",
               "evidence_quote", "checked", "reviewer_note", "manual_review", "manual_review_reasons")
ERROR_FIELDS = ("evidence_quote", "description", "independent_verification", "manual_review")
CALC_FIELDS = ("tool", "calculation", "input", "result")
IDENTITY = re.compile(r"\b(?:as an? (?:AI|language model)|I am (?:an? (?:AI|language model)|(?:GPT|Codex|Qwen|Claude))|"
                      r"(?:my|reviewer|judge) (?:model|provider|identity)\s*(?:is|:)|OpenAI|Anthropic)\b", re.I)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def value_hash(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON key: " + key)
            result[key] = value
        return result
    def constant(value):
        raise ValueError("Non-finite JSON number: " + value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)


def read_json(path):
    return strict_json(Path(path).read_text(encoding="utf-8"))


def jsonl(path):
    return [strict_json(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8") as f:
        f.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def write_jsonl(path, rows):
    with Path(path).open("x", encoding="utf-8") as f:
        for row in rows:
            f.write(canonical(row) + "\n")


def exact_fields(value, fields, where):
    if not isinstance(value, dict) or set(value) != set(fields):
        raise ValueError(where + ": unexpected or missing fields")


def text(value, where, required=False):
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(where + ": expected " + ("nonempty " if required else "") + "text")


def output_schema(catalog):
    """One versioned schema, criterion constants derived from the frozen rubric.

    Cross-record identity, conditional completion, quotes and applicability also
    require validate_review; JSON Schema alone is deliberately not sufficient.
    """
    variants = []
    for kind, task in catalog["catalogs"].items():
        for c in task["criteria"]:
            properties = {"criterion_id": {"const": c["id"]}, "dimension": {"const": c["dimension"]},
                "description": {"const": c["description"]}, "applicability": {"const": c["applicability"]},
                "task_level_applicable": {"type": ["boolean", "null"]},
                "vc_claim_applicability": {"enum": [None] if c["dimension"] == "RE" else
                    ["present", "absent", "not_task_applicable", "unresolved"]},
                "status": {"enum": [None] + catalog["statuses"][c["dimension"]]},
                "justification": {"type": "string", "minLength": 1, "pattern": "\\S"},
                "evidence_quote": {"type": "string"}, "checked": {"enum": ["ja", "in progress", "nein"]},
                "reviewer_note": {"type": "string"}, "manual_review": {"type": "boolean"},
                "manual_review_reasons": {"type": "array", "uniqueItems": True,
                    "items": {"enum": list(MANUAL_REASONS)}}}
            variants.append({"type": "object", "additionalProperties": False,
                "required": list(ITEM_FIELDS), "properties": properties})
    def object_array(fields, props):
        return {"type": "array", "items": {"type": "object", "additionalProperties": False,
                 "required": list(fields), "properties": props}}
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "urn:bioinformatics:scientific-review:" + SCHEMA_VERSION,
        "type": "object", "additionalProperties": False, "required": list(TOP_FIELDS),
        "properties": {"review_schema_version": {"const": SCHEMA_VERSION}, "rubric_version": {"const": "2.0"},
            "task_id": {"type": "string", "minLength": 1}, "task_type": {"enum": list(catalog["catalogs"])},
            "criterion_evaluations": {"type": "array", "items": {"oneOf": variants}},
            "additional_scientific_errors": object_array(ERROR_FIELDS, {
                "evidence_quote": {"type": "string", "minLength": 1, "pattern": "\\S"},
                "description": {"type": "string", "minLength": 1, "pattern": "\\S"},
                "independent_verification": {"type": "string", "minLength": 1, "pattern": "\\S"},
                "manual_review": {"const": True}}),
            "verification_calculations": object_array(CALC_FIELDS, {
                k: {"type": "string", "minLength": 1, "pattern": "\\S"} for k in CALC_FIELDS})}}


def validate_review(raw, candidate, reference, catalog, forbidden_identity_terms=()):
    """Validate an explicit assessment without judging its scientific truth."""
    value = strict_json(raw) if isinstance(raw, str) else deepcopy(raw)
    exact_fields(value, TOP_FIELDS, "review")
    if (value["review_schema_version"], value["rubric_version"], value["task_id"], value["task_type"]) != (
            SCHEMA_VERSION, "2.0", candidate["task_id"], candidate["task_type"]):
        raise ValueError("Wrong review version or task identity")
    if (reference["task_id"], reference["task_type"], reference["input"]) != (
            candidate["task_id"], candidate["task_type"], candidate["input"]):
        raise ValueError("Reference/candidate mismatch")
    criteria = {c["id"]: c for c in catalog["catalogs"][value["task_type"]]["criteria"]}
    items = value["criterion_evaluations"]
    if not isinstance(items, list) or len(items) != len(criteria):
        raise ValueError("Exactly one assessment per expected criterion is required")
    explanation = candidate["explanation"]
    if not isinstance(explanation, str) or not explanation.strip():
        raise ValueError("No reviewable public explanation in assigned input")
    seen = set(); incomplete = []; flags = 0
    authored = []
    def quote_check(quote, required=False):
        text(quote, "evidence_quote", required)
        if quote and (explanation is None or quote not in explanation):
            raise ValueError("Evidence quotation is not verbatim candidate text")
    for item in items:
        exact_fields(item, ITEM_FIELDS, "criterion")
        ident = item["criterion_id"]
        if not isinstance(ident, str) or ident not in criteria or ident in seen:
            raise ValueError("Unknown or duplicate criterion ID")
        seen.add(ident); c = criteria[ident]
        if any(item[k] != c[k] for k in ("dimension", "description", "applicability")):
            raise ValueError("Criterion dimension, exact description or condition changed: " + ident)
        for key in ("justification", "reviewer_note"):
            text(item[key], key, key == "justification")
            authored.append(item[key])
        quote_check(item["evidence_quote"], item["status"] == "Incorrect")
        if type(item["manual_review"]) is not bool:
            raise ValueError("manual_review must be boolean")
        reasons = item["manual_review_reasons"]
        if (not isinstance(reasons, list) or any(not isinstance(r, str) or r not in MANUAL_REASONS for r in reasons)
                or len(set(reasons)) != len(reasons) or bool(reasons) != item["manual_review"]):
            raise ValueError("Invalid or inconsistent manual review reasons")
        status = item["status"]; task_app = item["task_level_applicable"]
        expected = reference["task_applicability"][ident]
        if task_app is not None and type(task_app) is not bool:
            raise ValueError("Task applicability must be boolean or null")
        if task_app is not None and task_app != expected:
            raise ValueError("Task applicability contradicts the frozen task evidence")
        if task_app is None and (status is not None or "unresolved_applicability" not in reasons):
            raise ValueError("Unresolved applicability requires null status and manual flag")
        if status is None:
            if item["checked"] not in ("in progress", "nein") or "unresolved_assessment" not in reasons:
                raise ValueError("Unresolved criterion needs incomplete indicator and manual flag")
            incomplete.append(ident)
        else:
            if not isinstance(status, str) or status not in catalog["statuses"][c["dimension"]]:
                raise ValueError("Invalid dimension-specific status")
            if item["checked"] != "ja":
                raise ValueError("Resolved status must have checked=ja")
            if not expected and status != "Not applicable":
                raise ValueError("Task-inapplicable criterion must be Not applicable")
            if c["dimension"] == "RE" and expected and status == "Not applicable":
                raise ValueError("Applicable RE cannot be dismissed for missing content")
        if c["dimension"] == "RE":
            if item["vc_claim_applicability"] is not None:
                raise ValueError("VC claim applicability is null for RE")
            if status == "Incorrect" and "re_incorrect" not in reasons:
                raise ValueError("RE Incorrect requires manual review")
        else:
            claim = item["vc_claim_applicability"]
            if claim not in ("present", "absent", "not_task_applicable", "unresolved"):
                raise ValueError("Invalid explanation-dependent VC applicability")
            if status is None:
                if claim != "unresolved":
                    raise ValueError("Unresolved VC must record unresolved claim assessment")
            elif not expected and claim != "not_task_applicable":
                raise ValueError("Task-inapplicable VC claim representation mismatch")
            elif expected and ((status == "Not applicable" and claim != "absent") or
                               (status != "Not applicable" and claim != "present")):
                raise ValueError("VC claim applicability/status mismatch")
        flags += int(item["manual_review"])
    if seen != set(criteria):
        raise ValueError("Criterion set mismatch")
    errors = value["additional_scientific_errors"]
    calculations = value["verification_calculations"]
    if not isinstance(errors, list) or not isinstance(calculations, list):
        raise ValueError("Additional errors and calculations must be arrays")
    for error in errors:
        exact_fields(error, ERROR_FIELDS, "additional error")
        quote_check(error["evidence_quote"], True)
        for key in ("description", "independent_verification"):
            text(error[key], key, True); authored.append(error[key])
        if error["manual_review"] is not True:
            raise ValueError("Additional scientific error requires manual review")
        flags += 1
    for calc in calculations:
        exact_fields(calc, CALC_FIELDS, "verification calculation")
        for key in CALC_FIELDS:
            text(calc[key], key, True)
        # Inputs/results may legitimately quote identity-bearing candidate data.
        authored.extend(calc[key] for key in ("tool", "calculation"))
    prose = "\n".join(authored)
    if IDENTITY.search(prose) or any(t and t.casefold() in prose.casefold() for t in forbidden_identity_terms):
        raise ValueError("Reviewer identity statements are prohibited in scientific content")
    return {"review": value, "structurally_valid": True, "complete": not incomplete,
            "incomplete_criterion_ids": incomplete, "manual_review_flags": flags,
            "additional_scientific_errors": len(errors)}


def verify_package(root):
    """Check the exact frozen file inventory, including utilities and inputs."""
    root = Path(root).resolve()
    manifest = read_json(root / "package_manifest.json")
    if manifest.get("package_schema_version") not in ("1.0", "1.1"):
        raise ValueError("Unsupported package manifest")
    for relative, expected in manifest["files_sha256"].items():
        p = root / relative
        if p.is_symlink() or not p.resolve().is_relative_to(root) or not p.is_file() or digest(p) != expected:
            raise ValueError("Package hash mismatch or unsafe file: " + relative)
    for p in root.rglob("*"):
        if p.is_symlink():
            raise ValueError("Symbolic link in package")
        rel = p.relative_to(root)
        if (p.is_file() and rel.parts[0] != "review_outputs" and "__pycache__" not in rel.parts
                and str(rel) != "package_manifest.json" and str(rel) not in manifest["files_sha256"]):
            raise ValueError("Unexpected file in frozen package: " + str(rel))
    if manifest["package_content_sha256"] != value_hash(manifest["files_sha256"]):
        raise ValueError("Package inventory hash mismatch")
    return manifest


def package_data(root, verify=True):
    root = Path(root)
    manifest = verify_package(root) if verify else read_json(root / "package_manifest.json")
    candidates = jsonl(root / manifest["candidate_input"])
    references = jsonl(root / "references/reference_information.jsonl")
    c = {r["task_id"]: r for r in candidates}; r = {v["task_id"]: v for v in references}
    if (len(c) != len(candidates) or len(r) != len(references) or not set(c).issubset(r)
            or len(c) != manifest["expected_tasks"] or list(c) != manifest["task_order"]):
        raise ValueError("Candidate/reference/task order mismatch")
    if manifest.get("package_schema_version") == "1.1":
        for row in candidates:
            if (set(row) != {"task_id", "task_type", "question", "input", "explanation"}
                    or not isinstance(row["explanation"], str) or not row["explanation"].strip()
                    or (row["task_type"], row["input"]) != (r[row["task_id"]]["task_type"], r[row["task_id"]]["input"])):
                raise ValueError("Invalid supplied scientific input")
    return manifest, c, r, read_json(root / "rubric.v2.0.json")


def parse_review_file(path):
    """Retain malformed lines with their positions; support JSON object/array/JSONL."""
    raw = Path(path).read_text(encoding="utf-8")
    try:
        whole = strict_json(raw)
    except (ValueError, TypeError):
        entries = []
        for line, content in enumerate(raw.splitlines(), 1):
            if not content.strip():
                continue
            try:
                entries.append((line, strict_json(content), None))
            except (ValueError, TypeError) as e:
                entries.append((line, None, str(e)))
        return entries
    return [(i, record, None) for i, record in enumerate(whole if isinstance(whole, list) else [whole], 1)]


def inspect_reviews(paths, candidates, references, catalog, forbidden_identity_terms=()):
    entries = []; counts = Counter()
    for path in paths:
        for line, value, error in parse_review_file(path):
            ident = value.get("task_id") if isinstance(value, dict) else None
            entry = {"source": str(path), "line": line, "task_id": ident, "raw_record": value}
            if isinstance(ident, str):
                counts[ident] += 1
            try:
                if error:
                    raise ValueError(error)
                if ident not in candidates:
                    raise ValueError("Unknown task ID")
                checked = validate_review(value, candidates[ident], references[ident], catalog, forbidden_identity_terms)
                entry.update(validation=checked)
            except (ValueError, TypeError, KeyError) as e:
                entry.update(error=str(e))
            entries.append(entry)
    duplicates = sorted(k for k, n in counts.items() if n > 1)
    valid = [e for e in entries if "validation" in e]
    present = {e["task_id"] for e in valid if e["task_id"] not in duplicates}
    report = {"expected_tasks": len(candidates), "structurally_valid_reviews": len(valid),
        "complete_reviews": sum(e["validation"]["complete"] for e in valid),
        "incomplete_reviews": sum(not e["validation"]["complete"] for e in valid),
        "invalid_reviews": len(entries) - len(valid), "missing_task_ids": sorted(set(candidates) - present),
        "duplicate_task_ids": duplicates,
        "manual_review_flags": sum(e["validation"]["manual_review_flags"] for e in valid),
        "additional_scientific_errors": sum(e["validation"]["additional_scientific_errors"] for e in valid),
        "unavailable_input_ids": sorted(k for k, v in candidates.items() if v["explanation"] is None),
        "errors": [{k: v for k, v in e.items() if k != "raw_record"} for e in entries if "error" in e]}
    return entries, report


def accepted_paths(root):
    return sorted((Path(root) / "review_outputs/accepted").glob("*.json"))


def ingest(root, path, supersedes=None):
    """Persist raw batches first, then exclusively save each valid task record.

    No auto-repair or auto-review. An explicit supersedes hash is needed for a
    manual revision of an incomplete review; completed reviews are immutable.
    """
    root = Path(root); _, candidates, references, catalog = package_data(root)
    out = root / "review_outputs"; out.mkdir(exist_ok=True)
    lock = out / ".ingest-lock"
    lock.mkdir()  # Exclusive writer; crash recovery is an explicit operator step.
    try:
        raw_dir = out / "raw"; raw_dir.mkdir(exist_ok=True)
        raw_copy = raw_dir / (digest(path) + ".txt")
        if not raw_copy.exists():
            with raw_copy.open("xb") as f:
                f.write(Path(path).read_bytes())
        entries, report = inspect_reviews([raw_copy], candidates, references, catalog)
        accepted = out / "accepted"; accepted.mkdir(exist_ok=True)
        persisted = []; conflicts = []
        for entry in entries:
            if "error" in entry or entry["task_id"] in report["duplicate_task_ids"]:
                continue
            review = entry["validation"]["review"]
            dest = accepted / (value_hash(entry["task_id"]) + ".json")
            if dest.exists():
                previous = read_json(dest)
                if previous == review:
                    conflicts.append({"task_id": entry["task_id"], "reason": "already persisted; unchanged"})
                    continue
                prior = validate_review(previous, candidates[entry["task_id"]], references[entry["task_id"]], catalog)
                if prior["complete"] or supersedes != digest(dest) or len(entries) != 1:
                    conflicts.append({"task_id": entry["task_id"], "reason": "existing review preserved; explicit incomplete revision required"})
                    continue
                history = out / "revisions"; history.mkdir(exist_ok=True)
                backup = history / (digest(dest) + ".json")
                if not backup.exists():
                    shutil.copyfile(dest, backup)
                dest.unlink()  # Only explicit revision after immutable history is retained.
            write_json(dest, review); persisted.append(entry["task_id"])
        report.update(persisted_task_ids=persisted, existing_record_conflicts=conflicts)
        report_path = out / ("batch_" + digest(path) + ".json")
        # Immutable first report; repeat submissions receive a fresh report name.
        if report_path.exists():
            report_path = out / ("batch_" + value_hash(report) + ".json")
        if not report_path.exists():
            write_json(report_path, report)
        return report
    finally:
        lock.rmdir()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("verify-package", "validate", "ingest", "next-batch", "completion"))
    p.add_argument("--package", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--reviews", type=Path, nargs="+")
    p.add_argument("--report", type=Path)
    p.add_argument("--supersedes")
    args = p.parse_args(argv)
    manifest, candidates, references, catalog = package_data(args.package)
    if args.command == "verify-package":
        result = {"verified": True, "package_content_sha256": manifest["package_content_sha256"], "tasks": len(candidates)}
    elif args.command == "ingest":
        if not args.reviews or len(args.reviews) != 1:
            p.error("ingest requires exactly one --reviews file")
        result = ingest(args.package, args.reviews[0], args.supersedes)
    elif args.command == "next-batch":
        entries, report = inspect_reviews(accepted_paths(args.package), candidates, references, catalog)
        present = {e["task_id"] for e in entries if "validation" in e}
        pending = [k for k in manifest["task_order"] if k not in present and candidates[k]["explanation"] is not None]
        result = {"task_ids": pending[:manifest["batch_size"]], "batch_size": manifest["batch_size"],
                  "unresolved_saved_ids": [e["task_id"] for e in entries if "validation" in e and not e["validation"]["complete"]],
                  "unavailable_input_ids": report["unavailable_input_ids"]}
    else:
        if args.command == "validate" and not args.reviews:
            p.error("validate requires --reviews")
        paths = args.reviews if args.command == "validate" else accepted_paths(args.package)
        _, result = inspect_reviews(paths, candidates, references, catalog)
        if args.command == "completion":
            raw_paths = sorted((args.package / "review_outputs/raw").glob("*.txt"))
            _, raw_report = inspect_reviews(raw_paths, candidates, references, catalog)
            result["retained_raw_invalid_reviews"] = raw_report["invalid_reviews"]
            result["retained_raw_duplicate_task_ids"] = raw_report["duplicate_task_ids"]
    if args.report:
        write_json(args.report, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get("invalid_reviews") or result.get("duplicate_task_ids") or result.get("existing_record_conflicts"):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
