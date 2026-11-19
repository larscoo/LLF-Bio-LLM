"""Reproduce v1.1 from the reviewed Markdown table; preserve description text."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/rubrics_v1.1_criteria_corrected.md"
VERIFIABILITY = "An explanation must provide sufficient task-specific information for an independent reviewer to verify the reasoning. No particular presentation format, level of verbosity, or canonical sequence of intermediate steps is required when an equivalent scientifically valid justification is provided."
ACCEPTANCE = "Any valid equally optimal global alignment must be accepted. A candidate explanation must not be penalized for presenting an optimal alignment different from the reference traceback."


def source_rows(path=SOURCE):
    rows = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[1].startswith(("RE-", "VC-")):
            rows.append(dict(zip(("task_type", "id", "category", "description", "applicability"), cells)))
    if len(rows) != 46 or len({r["id"] for r in rows}) != 46:
        raise ValueError("Reviewed table must have exactly 46 unique criteria.")
    if sum(r["category"] == "RE" for r in rows) != 21 or sum(r["category"] == "VC" for r in rows) != 25:
        raise ValueError("Reviewed table must contain 21 RE and 25 VC.")
    return rows


def build():
    legacy = json.loads((Path(__file__).with_name("rubrics.v1.json")).read_text())
    catalog = deepcopy(legacy)
    catalog.update(version="1.1", general_verifiability_principle=VERIFIABILITY,
                   evaluator_acceptance_policy=ACCEPTANCE,
                   source={"path": str(SOURCE.relative_to(ROOT)),
                           "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                           "description_extraction": "Strip Markdown cell padding only; preserve all internal whitespace and Unicode verbatim."})
    catalog["applicability_conditions"] = {k: legacy["applicability_conditions"][k] for k in ("always", "stop_or_incomplete", "overlap")}
    contract = catalog["annotation_contract"]
    contract.pop("acceptance_policy_statuses")
    contract.update(required_element_statuses=["Correct", "Insufficient", "Incorrect", "Not assessable", "Not applicable"],
                    validity_constraint_statuses=["Correct", "Incorrect", "Not assessable", "Not applicable"],
                    unscored_status=None,
                    required_element_interpretation="Coverage/verifiability independently of correctness. An explicit but erroneous calculation can satisfy an RE. Use RE Incorrect only for a categorically inappropriate kind of reasoning; identify the substantive error separately.",
                    validity_constraint_interpretation="Assess explicit scientific claims. Missing or unverifiable VC statements are not automatic errors. Not assessable without material uncertainty does not imply failure.",
                    acceptance_policy=ACCEPTANCE,
                    final_answer_independence="Assess explanations independently of final-answer correctness. A wrong final answer does not automatically make the explanation incorrect; a correct final answer does not validate it. Do not infer an explanation error solely from a mismatch with a separate final-answer field. Explicit explanation claims remain assessable against reference evidence.",
                    uncertainty="Flag unresolved material uncertainty for manual adjudication; never convert it silently into Correct. Unscored criteria and Not assessable RE remain pending.")
    catalog["classification_rules"][1]["condition"] = {"all": ["no_demonstrated_error", "at_least_one_applicable_required_element_insufficient", "no_unresolved_material_uncertainty"]}
    catalog["classification_rules"][2]["condition"]["all"].append("no_unresolved_material_uncertainty")
    catalog["classification_rules"][2]["description"] = "All applicable RE are adequately covered, no demonstrated scientific errors exist, and no material uncertainty remains unresolved."
    for task in catalog["catalogs"].values():
        task["criteria"] = []
    for row in source_rows():
        kind, ident = row["task_type"], row["id"]
        # Evidence links concern actual solver structures, not wording identity.
        previous = next((c for c in legacy["catalogs"][kind]["criteria"] if c["id"] == ident), legacy["catalogs"][kind]["criteria"][0])
        evidence = list(previous["evidence_paths"])
        # New transcription element and merged criteria use the existing task
        # evidence plus the input so coding/template cases are independently checkable.
        evidence = list(dict.fromkeys(["/input", *evidence]))
        catalog["catalogs"][kind]["criteria"].append({
            "id": ident, "description": row["description"],
            "category": {"RE": "required_element", "VC": "validity_constraint"}[row["category"]],
            "role": "scientific_content", "applicability": row["applicability"],
            "evidence_paths": evidence})
    return catalog


def main():
    # Never touches the immutable v1.0 file.
    output = Path(__file__).with_name("rubrics.v1.1.json")
    output.write_text(json.dumps(build(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
