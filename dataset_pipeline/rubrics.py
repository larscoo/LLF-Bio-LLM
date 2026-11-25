"""Versioned rubric bindings and validation of human-authored assessments.

No scientific explanation is automatically assessed. Aggregation only consumes
explicit reviewer decisions and never reads the separate final-answer field.
"""
from copy import deepcopy
import json
from pathlib import Path

VERSION = "1.1"
CATALOG_FILES = {"1.0": Path(__file__).with_name("rubrics.v1.json"),
                 "1.1": Path(__file__).with_name("rubrics.v1.1.json"),
                 "2.0": Path(__file__).with_name("rubrics.v2.0.json")}
# VERSION remains the historical dataset-generation default. New review and
# judge workflows explicitly select 2.0; no old record is silently rebound.
CATALOG_FILE = CATALOG_FILES[VERSION]
EXPECTED_COUNTS = {"transkription": ("T", 3, 3), "hamming": ("H", 2, 3),
                   "translation": ("TR", 3, 4), "motivsuche": ("M", 3, 4),
                   "alignment": ("A", 4, 5), "phylo_distanz": ("PD", 3, 3),
                   "phylo_verwandtschaft": ("PV", 3, 3)}


def catalog_file(version=VERSION):
    if version not in CATALOG_FILES:
        raise ValueError(f"Unsupported rubric version: {version}")
    return CATALOG_FILES[version]


def load_catalog(version=VERSION):
    catalog = json.loads(catalog_file(version).read_text(encoding="utf-8"))
    validate_catalog(catalog)
    return catalog


def validate_catalog(catalog):
    version = catalog.get("version")
    catalog_file(version)
    if version == "2.0":
        from .rubric_v20 import validate_catalog as validate_v20
        validate_v20(catalog)
        return
    if set(catalog.get("catalogs", {})) != set(EXPECTED_COUNTS):
        raise ValueError("Rubric task catalog set is invalid.")
    # Immutable v1.0 remains an explicitly selectable legacy specification.
    legacy = json.loads(CATALOG_FILES["1.0"].read_text(encoding="utf-8")) if version == "1.0" else None
    seen = set()
    for kind, (prefix, re_count, vc_count) in EXPECTED_COUNTS.items():
        criteria = catalog["catalogs"][kind]["criteria"]
        expected = ({c["id"] for c in legacy["catalogs"][kind]["criteria"]} if legacy else
                    {f"RE-{prefix}{i}" for i in range(1, re_count + 1)} | {f"VC-{prefix}{i}" for i in range(1, vc_count + 1)})
        if {c["id"] for c in criteria} != expected or len(criteria) != len(expected):
            raise ValueError(f"Incomplete or duplicate rubric criteria: {kind}")
        for c in criteria:
            if c["id"] in seen or not isinstance(c["description"], str) or not c["description"].strip() or not c["evidence_paths"]:
                raise ValueError("Rubric criterion ID, description or evidence links invalid.")
            seen.add(c["id"])
            category = "required_element" if c["id"].startswith("RE-") else "validity_constraint"
            roles = ("scientific_content", "acceptance_policy") if legacy else ("scientific_content",)
            if c["category"] != category or c["applicability"] not in catalog["applicability_conditions"] or c["role"] not in roles:
                raise ValueError("Rubric category, role or applicability is invalid.")
            if any(not isinstance(p, str) or not p.startswith("/") for p in c["evidence_paths"]):
                raise ValueError("Invalid evidence pointer.")
    if not legacy:
        # The reviewed source is authoritative for descriptions and applicability,
        # not a second, manually maintained list of criterion definitions.
        from .build_rubric import source_rows, build
        source = {r["id"]: r for r in source_rows()}
        for task in catalog["catalogs"].values():
            for c in task["criteria"]:
                row = source[c["id"]]
                if c["description"] != row["description"] or c["applicability"] != row["applicability"]:
                    raise ValueError("Criterion differs from reviewed source.")
        if catalog != build():
            raise ValueError("Rubric metadata or annotation contract differs from the reviewed reproducible specification.")


def bind(kind, features, evidence, catalog=None):
    catalog = load_catalog() if catalog is None else catalog
    conditions = {"always": True, "template_strand": features.get("complement_required", False),
                  "stop_or_incomplete": features.get("has_stop", False) or features.get("incomplete_codon_relevant", False),
                  "incomplete_codon_relevant": features.get("incomplete_codon_relevant", False),
                  "overlap": features.get("overlapping_occurrences", False), "tie": features.get("tie", False)}
    version = catalog["version"]
    return {"version": version, "catalog": f"{catalog_file(version).name}#/catalogs/{kind}",
            "criteria_applicability": {c["id"]: bool(conditions[c["applicability"]]) for c in catalog["catalogs"][kind]["criteria"]},
            "reference_evidence": deepcopy(evidence)}


def validate_evidence(record, catalog=None):
    catalog = load_catalog(record["rubric"]["version"]) if catalog is None else catalog
    context = {"input": record["input"], "reference_evidence": record["rubric"]["reference_evidence"],
               "features": record["difficulty"]["features"]}
    for criterion in catalog["catalogs"][record["task_type"]]["criteria"]:
        for pointer in criterion["evidence_paths"]:
            value = context
            try:
                for segment in pointer[1:].split("/"):
                    segment = segment.replace("~1", "/").replace("~0", "~")
                    value = value[int(segment)] if isinstance(value, list) else value[segment]
            except (KeyError, IndexError, ValueError, TypeError) as error:
                raise ValueError(f"Unresolved evidence pointer {criterion['id']}: {pointer}") from error


def new_assessment(record):
    """Prepare unscored records under their bound version; never transfer scores."""
    version = record["rubric"]["version"]
    catalog = load_catalog(version)
    expected = bind(record["task_type"], record["difficulty"]["features"], record["rubric"]["reference_evidence"], catalog)
    if record["rubric"] != expected:
        raise ValueError("Invalid versioned rubric binding.")
    annotation = {"task_id": record["id"], "rubric_version": version, "explanation": None,
                  "review_status": "unassessed", "label": None, "successful_explanation": None,
                  "scientific_errors": [], "adjudication_notes": "",
                  "criterion_assessments": {}}
    if version in ("1.1", "2.0"):
        annotation.update(task_type=record["task_type"], material_uncertainty=False)
    for ident, applicable in expected["criteria_applicability"].items():
        status = (None if applicable else "Not applicable") if version in ("1.1", "2.0") else ("unassessed" if applicable else "not_applicable")
        annotation["criterion_assessments"][ident] = {"status": status, "evidence_spans": [], "notes": ""}
    return annotation


def validate_assessment(assessment, record):
    """Validate v1.1 human annotation status/evidence contract, without scoring text."""
    if record["rubric"]["version"] == "2.0":
        from .rubric_v20 import validate_statuses
        if assessment.get("rubric_version") != "2.0" or assessment.get("task_id") != record["id"] or assessment.get("task_type") != record["task_type"]:
            raise ValueError("Assessment version/task identity mismatch.")
        items = assessment["criterion_assessments"]
        validate_statuses({ident: item["status"] for ident, item in items.items()}, record["task_type"], record["rubric"]["criteria_applicability"])
        for item in items.values():
            if not isinstance(item.get("evidence_spans"), list) or not isinstance(item.get("notes"), str):
                raise ValueError("Criterion evidence and notes required.")
            if item["status"] == "Incorrect" and not item["evidence_spans"] and not item["notes"].strip():
                raise ValueError("Incorrect requires reviewer evidence or notes demonstrating the error.")
        if assessment.get("scientific_errors"):
            raise ValueError("v2.0 errors must be represented in criterion assessments, not a separate aggregation override.")
        if assessment.get("label") not in (None, *load_catalog("2.0")["annotation_contract"]["final_labels"]):
            raise ValueError("Invalid v2.0 explanation label.")
        return
    if assessment.get("rubric_version") != VERSION or record["rubric"]["version"] != VERSION:
        raise ValueError("Assessment validation requires v1.1; legacy annotations must not be relabelled.")
    if assessment.get("task_id") != record["id"] or assessment.get("task_type") != record["task_type"]:
        raise ValueError("Assessment task identity mismatch.")
    catalog = load_catalog()
    items = assessment["criterion_assessments"]
    if set(items) != set(record["rubric"]["criteria_applicability"]):
        raise ValueError("Assessment criterion set mismatch.")
    contract = catalog["annotation_contract"]
    if type(assessment.get("material_uncertainty")) is not bool or not isinstance(assessment.get("scientific_errors"), list):
        raise ValueError("Explicit material uncertainty and scientific-error list required.")
    if any(not isinstance(error, str) or not error.strip() for error in assessment["scientific_errors"]):
        raise ValueError("Scientific errors must contain explicit reviewer descriptions.")
    for c in catalog["catalogs"][record["task_type"]]["criteria"]:
        item = items[c["id"]]
        status = item["status"]
        allowed = contract[c["category"] + "_statuses"]
        if status is not None and status not in allowed:
            raise ValueError(f"Invalid {c['category']} status: {status}")
        applicable = record["rubric"]["criteria_applicability"][c["id"]]
        if (not applicable and status != "Not applicable") or (applicable and status == "Not applicable"):
            raise ValueError("Status conflicts with criterion applicability.")
        if not isinstance(item.get("evidence_spans"), list) or not isinstance(item.get("notes"), str):
            raise ValueError("Criterion evidence and notes required.")
        if status == "Incorrect" and not item["evidence_spans"] and not item["notes"].strip():
            raise ValueError("Incorrect requires reviewer evidence or notes demonstrating the error.")
    if assessment.get("label") not in (None, *contract["final_labels"]):
        raise ValueError("Invalid final explanation label.")


def overall_classification(assessment, record):
    """Aggregate explicit human decisions; never infer claims or correctness."""
    validate_assessment(assessment, record)
    if record["rubric"]["version"] == "2.0":
        from .rubric_v20 import aggregate
        result = aggregate({ident: item["status"] for ident, item in assessment["criterion_assessments"].items()},
                           record["task_type"], record["rubric"]["criteria_applicability"])
        pending = result["requires_adjudication"]
        return {"label": None if pending else result["label"], "binary_label": result["binary_label"],
                "successful_explanation": None if pending else result["binary_label"] == "correct",
                "requires_adjudication": pending, "review_status": "adjudication_required" if pending else "reviewed"}
    criteria = load_catalog()["catalogs"][record["task_type"]]["criteria"]
    items = assessment["criterion_assessments"]
    active = [c for c in criteria if record["rubric"]["criteria_applicability"][c["id"]]]
    unresolved = not isinstance(assessment.get("explanation"), str) or not assessment["explanation"].strip() or assessment["material_uncertainty"] or any(
        items[c["id"]]["status"] is None or (c["category"] == "required_element" and items[c["id"]]["status"] == "Not assessable") for c in active)
    error = bool(assessment["scientific_errors"]) or any(items[c["id"]]["status"] == "Incorrect" for c in active)
    if error:
        label = "Incorrect"
    elif unresolved:
        label = None
    elif any(c["category"] == "required_element" and items[c["id"]]["status"] == "Insufficient" for c in active):
        label = "Insufficient"
    else:
        label = "Correct"
    return {"label": label, "successful_explanation": None if label is None else label == "Correct",
            "requires_adjudication": bool(unresolved), "review_status": "adjudication_required" if unresolved else "reviewed"}
