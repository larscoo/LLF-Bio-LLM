"""Shared Rubric v1.0, instance applicability and empty future annotation records."""
from copy import deepcopy
import json
from pathlib import Path

VERSION = "1.0"
CATALOG_FILE = Path(__file__).with_name("rubrics.v1.json")
EXPECTED_COUNTS = {"transkription": ("T", 2, 4), "hamming": ("H", 2, 4),
                   "translation": ("TR", 3, 5), "motivsuche": ("M", 3, 5),
                   "alignment": ("A", 4, 6), "phylo_distanz": ("PD", 3, 4),
                   "phylo_verwandtschaft": ("PV", 3, 4)}


def load_catalog():
    catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    validate_catalog(catalog)
    return catalog


def validate_catalog(catalog):
    if catalog.get("version") != VERSION or set(catalog.get("catalogs", {})) != set(EXPECTED_COUNTS):
        raise ValueError("Rubric version or task catalog set is invalid.")
    seen = set()
    for kind, (prefix, re_count, vc_count) in EXPECTED_COUNTS.items():
        criteria = catalog["catalogs"][kind]["criteria"]
        expected = {f"RE-{prefix}{i}" for i in range(1, re_count + 1)} | {f"VC-{prefix}{i}" for i in range(1, vc_count + 1)}
        if {c["id"] for c in criteria} != expected or len(criteria) != len(expected):
            raise ValueError(f"Incomplete or duplicate rubric criteria: {kind}")
        for c in criteria:
            if c["id"] in seen or not c["description"].strip() or not c["evidence_paths"]:
                raise ValueError("Rubric criterion ID, description or evidence links invalid.")
            seen.add(c["id"])
            category = "required_element" if c["id"].startswith("RE-") else "validity_constraint"
            if c["category"] != category or c["applicability"] not in catalog["applicability_conditions"]:
                raise ValueError("Rubric category or applicability is invalid.")
            role = "acceptance_policy" if c["id"] == "VC-A6" else "scientific_content"
            if c["role"] != role:
                raise ValueError("Invalid rubric criterion role.")


def bind(kind, features, evidence, catalog=None):
    catalog = load_catalog() if catalog is None else catalog
    conditions = {"always": True, "template_strand": features.get("complement_required", False),
                  "stop_or_incomplete": features.get("has_stop", False) or features.get("incomplete_codon_relevant", False),
                  "incomplete_codon_relevant": features.get("incomplete_codon_relevant", False),
                  "overlap": features.get("overlapping_occurrences", False), "tie": features.get("tie", False)}
    return {"version": VERSION, "catalog": f"rubrics.v1.json#/catalogs/{kind}",
            "criteria_applicability": {c["id"]: bool(conditions[c["applicability"]]) for c in catalog["catalogs"][kind]["criteria"]},
            "reference_evidence": deepcopy(evidence)}


def new_assessment(record):
    """Prepare an unscored annotation; no explanation text is evaluated here."""
    return {"task_id": record["id"], "rubric_version": VERSION, "explanation": None,
            "review_status": "unassessed", "label": None, "successful_explanation": None,
            "scientific_errors": [], "adjudication_notes": "",
            "criterion_assessments": {
                ident: {"status": "unassessed" if applicable else "not_applicable", "evidence_spans": [], "notes": ""}
                for ident, applicable in record["rubric"]["criteria_applicability"].items()}}
