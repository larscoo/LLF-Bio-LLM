"""Rubric v2.0 extracted from the authoritative Excel template.

No prose is automatically assessed. These helpers validate explicit reviewer
statuses and reproduce the saved workbook formula behavior, including its
blank-first precedence. Historical v1.x datasets are not migrated implicitly.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "2.0"
TEMPLATE = ROOT / "docs/Review_Template_Rubric_v2_0_Macro.xlsm"
CATALOG_FILE = Path(__file__).with_name("rubrics.v2.0.json")
TASKS = ("transkription", "hamming", "translation", "motivsuche", "alignment", "phylo_distanz", "phylo_verwandtschaft")


def workbook_source(path=TEMPLATE):
    """Read all sheet cells/validations without evaluating formulas or VBA."""
    with zipfile.ZipFile(path) as archive:
        shared = ["".join(t.text or "" for t in item.findall(".//{*}t"))
                  for item in ET.fromstring(archive.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in archive.namelist() else []
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))}
        result = {}
        for sheet in ET.fromstring(archive.read("xl/workbook.xml")).find("{*}sheets"):
            rid = sheet.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            target = rels[rid]
            target = target.lstrip("/") if target.startswith("/") else "xl/" + target
            xml = ET.fromstring(archive.read(target))
            cells, formulas = {}, {}
            for cell in xml.findall(".//{*}sheetData/{*}row/{*}c"):
                address = cell.get("r")
                value = cell.findtext("{*}v")
                if cell.get("t") == "s" and value is not None:
                    value = shared[int(value)]
                elif cell.get("t") == "inlineStr":
                    value = "".join(n.text or "" for n in cell.findall(".//{*}t"))
                if value is not None:
                    cells[address] = value
                formula = cell.find("{*}f")
                if formula is not None:
                    formulas[address] = {"text": formula.text or "", "attributes": dict(formula.attrib)}
            validations = [{"range": v.get("sqref"), "type": v.get("type"),
                            "formula1": v.findtext("{*}formula1")}
                           for v in xml.findall(".//{*}dataValidation")]
            result[sheet.get("name")] = {"cells": cells, "formulas": formulas,
                                         "state": sheet.get("state", "visible"), "validations": validations,
                                         "conditional_formats": [{"range": cf.get("sqref"), "rules": [
                                             {"attributes": dict(rule.attrib), "formulas": [f.text or "" for f in rule.findall("{*}formula")]}
                                             for rule in cf]} for cf in xml.findall("{*}conditionalFormatting")]}
        return result


def _range_rows(area, column):
    bounds = area.split(":")
    a = re.fullmatch(r"([A-Z]+)([0-9]+)", bounds[0])
    b = re.fullmatch(r"([A-Z]+)([0-9]+)", bounds[-1])
    if a and b and a[1] <= column <= b[1]:
        return int(a[2]), int(b[2])
    return None


def _validation_coverage(sheet, column, allowed, first=2, last=1048576):
    intervals = []
    for dv in sheet["validations"]:
        formula = dv["formula1"] or ""
        if dv["type"] != "list" or not formula.startswith('"'):
            continue
        if [item.strip() for item in formula.strip('"').split(",")] != allowed:
            continue
        for area in dv["range"].split():
            span = _range_rows(area, column)
            if span:
                intervals.append(span)
    end = first - 1
    for a, b in sorted(intervals):
        if a > end + 1:
            break
        end = max(end, b)
    return end >= last


def verify_template(sheets=None):
    """Verify current source evidence; retain unresolved findings, not stale claims.

    Text checks recognize the explicitly approved wording. Novel wording that
    cannot be recognized is reported for review, never interpreted as approval.
    Structural validations and colour rules are inspected from actual XML.
    """
    sheets = workbook_source() if sheets is None else sheets
    hidden = sheets["_Kriterien_Vorlage"]["cells"]
    method = sheets["Methodik"]["cells"]
    by_id = {hidden[k]: k[1:] for k in hidden if re.fullmatch(r"C[0-9]+", k) and k != "C1"}
    checks = []
    def check(ident, ok, cells, resolved, unresolved):
        checks.append({"id": ident, "status": "resolved" if ok else "unresolved", "cells": cells,
                       "finding": resolved if ok else unresolved})
    rem1 = hidden.get("E" + by_id.get("RE-M1", ""), "")
    vcm1 = hidden.get("E" + by_id.get("VC-M1", ""), "")
    check("RE_M1_SCOPE", all(word in rem1.casefold() for word in ("describe", "comparing", "windows")) and "must be exact matches" not in rem1.casefold(),
          ["_Kriterien_Vorlage!E" + by_id.get("RE-M1", ""), "Methodik!B4"],
          "RE-M1 describes the motif-window comparison procedure; scientific validity is not assigned to RE.",
          "RE-M1 coverage-only scope is not established by the current authoritative wording; requires review.")
    check("VC_NO_EXPLICIT_CLAIM", "explanation does not contain an explicit, independently verifiable claim" in method.get("B13", "") and "assessed separately under RE" in method.get("B13", ""),
          ["Methodik!B13", "Methodik!B10"],
          "Not applicable explicitly includes absent checkable VC claims; missing explanatory content remains RE.",
          "The methodology does not explicitly establish explanation-dependent VC Not applicable semantics.")
    formula = sheets["Aufgaben & Antworten"]["formulas"].get("G2", {}).get("text", "")
    blank = formula.find('IF(OR(_xlpm.total=0,_xlpm.empty>0)')
    error = formula.find('IF(OR(_xlpm.bad>0,_xlpm.missing>0)')
    check("UNRATED_PRECEDENCE", 0 <= blank < error and "regardless of the ratings already assigned" in method.get("B21", ""),
          ["Methodik!B21", "Aufgaben & Antworten!G2"],
          "Both saved formula and methodology give unrated criteria priority over assigned errors.",
          "Formula/prose do not both establish any-unrated-first aggregation.")
    tr = by_id.get("VC-TR4", "")
    check("TERMINATION_CONDITION", hidden.get("F"+tr) == "always", ["_Kriterien_Vorlage!F"+tr],
          "VC-TR4 is always task-applicable.", "VC-TR4 remains conditionally task-applicable.")
    metric = method.get("B24", "")
    check("CAEER_LEGACY_TEXT", "Insufficient" not in metric and "mostly incorrect" in metric.casefold(),
          ["Methodik!B24", "Übersicht!B10"],
          "Metric prose uses the current binary-negative explanation labels.",
          "Methodik B24 still uses obsolete Insufficient/Incorrect terminology; saved metric formula uses incorrect/mostly incorrect.")
    version = re.match(r"(\d+\.\d+)\s*;", method.get("B28", ""))
    check("STALE_HIDDEN_HEADER", bool(version and ("v"+version[1]) in hidden.get("E1", "")),
          ["_Kriterien_Vorlage!E1", "Methodik!B28"],
          "Hidden criterion header agrees with the explicit workbook rubric version.",
          "Hidden criterion header does not agree with the explicit rubric version.")
    main = sheets["Aufgaben & Antworten"]
    requirements = {"F": ["correct", "incorrect"], "N": ["correct", "mostly correct", "mostly incorrect", "incorrect"],
                    "H": ["open", "in progress", "reviewed"], "K": ["open", "in progress", "reviewed"]}
    reviewer_values = next(((dv["formula1"] or "").strip('"').split(",") for dv in main["validations"]
                            if any(area.startswith("I") for area in dv["range"].split())), [])
    requirements.update(I=reviewer_values, L=reviewer_values)
    uncovered = [column for column, allowed in requirements.items() if not allowed or not _validation_coverage(main, column, allowed)]
    check("FULL_RUN_DROPDOWNS", not uncovered,
          [f"Aufgaben & Antworten!{column}2:{column}1048576" for column in requirements],
          "All applicable task/reviewer input columns have continuous, consistent dropdown coverage.",
          "Task/reviewer dropdown coverage remains inconsistent in columns " + ", ".join(uncovered) + "; row-10 holes and binary-only confirmed labels must be reviewed against the stored ranges.")
    obsolete = []
    missing = []
    for name in ("Kriterienbewertung A", "Kriterienbewertung B", "_Kriterien_Vorlage", "Aufgaben & Antworten"):
        sheet = sheets[name]
        for cf in sheet.get("conditional_formats", []):
            for rule in cf["rules"]:
                if any(re.search(r'"(?:Insufficient|Not assessable)"', f, re.I) for f in rule["formulas"]):
                    obsolete.append(name+"!"+cf["range"])
        if name != "Aufgaben & Antworten":
            for ident, row in by_id.items():
                dimension = hidden["D"+row]
                required = {"Correct", "Incorrect"} | ({"Mostly correct", "Mostly incorrect", "Missing"} if dimension == "RE" else set())
                found = set()
                for cf in sheet.get("conditional_formats", []):
                    if any((span := _range_rows(area, "G")) and span[0] <= int(row) <= span[1] for area in cf["range"].split()):
                        for rule in cf["rules"]:
                            for f in rule["formulas"]:
                                found.update(re.findall(r'"([^"]+)"', f))
                if required - found:
                    missing.append(name+"!G"+row)
    check("LEGACY_CONDITIONAL_FORMATTING", not obsolete and not missing,
          sorted(set(obsolete+missing)),
          "Colour rules cover current dimension-specific statuses without obsolete labels.",
          "Stored colour rules still test obsolete statuses and/or omit current RE states. Existing rules are preserved; colour feedback requires review.")
    motif_vcs = [hidden.get("E"+row, "") for ident, row in by_id.items() if ident.startswith("VC-M")]
    coverage = any(re.search(r"completeness|all occurrences|all (?:relevant )?(?:exact )?matches|complete set", text, re.I) and "overlap" not in text.casefold() for text in motif_vcs)
    check("MOTIF_COMPLETENESS_COVERAGE", coverage,
          ["_Kriterien_Vorlage!E"+by_id.get(ident, "") for ident in ("RE-M1", "VC-M1", "VC-M2", "VC-M3", "VC-M4")],
          "A motif VC explicitly covers exhaustive occurrence-completeness claims.",
          "RE-M1 now covers procedure, but motif VC wording does not explicitly cover a false claim that all non-overlapping occurrences were found. VC-M1 tests validity of identified occurrences; VC-M3 addresses overlap only. Clarify which VC covers completeness; no criterion is added or rewritten.")
    return checks


def build_catalog(template=TEMPLATE):
    sheets = workbook_source(template)
    hidden = sheets["_Kriterien_Vorlage"]["cells"]
    reviewer = sheets["Kriterienbewertung A"]
    methodology = sheets["Methodik"]["cells"]
    version_match = re.match(r"(\d+\.\d+)\s*;", methodology.get("B28", ""))
    if version_match is None or version_match[1] != VERSION:
        raise ValueError("The authoritative workbook version does not match this versioned integration.")
    version = version_match[1]
    legacy = json.loads(Path(__file__).with_name("rubrics.v1.1.json").read_text())
    catalogs = {task: {"criteria": []} for task in TASKS}
    criterion_rows = sorted(int(address[1:]) for address in hidden
                            if re.fullmatch(r"C[0-9]+", address) and address != "C1")
    for row in criterion_rows:
        kind, ident, dimension = hidden[f"A{row}"], hidden[f"C{row}"], hidden[f"D{row}"]
        previous = next((c for c in legacy["catalogs"][kind]["criteria"] if c["id"] == ident), None)
        criterion = {"id": ident, "task_type": kind, "dimension": dimension,
                     "category": {"RE": "required_element", "VC": "validity_constraint"}[dimension],
                     "role": "scientific_content", "description": hidden[f"E{row}"],
                     "applicability": hidden[f"F{row}"], "evidence_paths": previous["evidence_paths"] if previous else ["/input", "/reference_evidence"],
                     "source_cells": {"description": f"_Kriterien_Vorlage!E{row}", "applicability": f"_Kriterien_Vorlage!F{row}"}}
        # Existing populated reviewer rows must agree with the hidden catalog.
        for name in ("Kriterienbewertung A", "Kriterienbewertung B"):
            cells = sheets[name]["cells"]
            for column in ("A", "C", "D", "E", "F"):
                if cells.get(f"{column}{row}") != hidden.get(f"{column}{row}"):
                    raise ValueError(f"Template criterion copies disagree: {name}!{column}{row}")
        catalogs[kind]["criteria"].append(criterion)
    statuses = {}
    for validation in reviewer["validations"]:
        formula = validation["formula1"] or ""
        if validation["type"] == "list" and formula.startswith('"Correct,'):
            items = formula.strip('"').split(",")
            statuses["RE" if "Missing" in items else "VC"] = items
    if set(statuses) != {"RE", "VC"}:
        raise ValueError("Cannot identify the authoritative RE/VC dropdowns.")
    methods = [{"topic": methodology.get(f"A{r}", ""), "text": methodology[f"B{r}"], "source_cell": f"Methodik!B{r}"}
               for r in sorted(int(k[1:]) for k in methodology if re.fullmatch(r"B[0-9]+", k) and k != "B1")]
    return {
        "version": version,
        "source": {"path": str(Path(template).relative_to(ROOT)) if Path(template).is_relative_to(ROOT) else str(template),
                   "sha256": hashlib.sha256(Path(template).read_bytes()).hexdigest(),
                   "authority": "Workbook content, including hidden criterion sheet, methodology, dropdowns and saved formulas; no VBA executed."},
        "catalogs": catalogs,
        "applicability_conditions": {key: legacy["applicability_conditions"].get(key, key) for key in sorted({c["applicability"] for task in catalogs.values() for c in task["criteria"]})},
        "statuses": statuses, "methodology": methods,
        "annotation_contract": {"required_element_statuses": statuses["RE"], "validity_constraint_statuses": statuses["VC"],
                                "unscored_status": None, "final_labels": ["correct", "mostly correct", "mostly incorrect", "incorrect"],
                                "binary_groups": {"correct": ["correct", "mostly correct"], "incorrect": ["mostly incorrect", "incorrect"]}},
        "workbook_columns": {name: {k[:-1]: v for k, v in sheets[name]["cells"].items() if k.endswith("1") and k[:-1].isalpha()}
                             for name in ("Kriterienbewertung A", "Kriterienbewertung B", "Aufgaben & Antworten")},
        "workbook_aggregation_formula": sheets["Aufgaben & Antworten"]["formulas"]["G2"]["text"],
        "workbook_metric_formulas": {k: sheets["Übersicht"]["formulas"][k]["text"] for k in ("B10", "B11")},
        "aggregation_basis": "Match saved workbook formulas: any unrated criterion or no matching rows yields no status before error precedence. Incorrect/Missing > Mostly incorrect > Mostly correct > Correct. Not applicable is neutral.",
        "criterion_counts": {"total": len(criterion_rows),
                             "by_dimension": dict(Counter(c["dimension"] for t in catalogs.values() for c in t["criteria"])),
                             "by_task": {kind: len(task["criteria"]) for kind, task in catalogs.items()}},
        "template_verification": verify_template(sheets),
        "ambiguities": [{"id": check["id"], "cells": check["cells"], "issue": check["finding"]}
                        for check in verify_template(sheets) if check["status"] != "resolved"]}



def load_catalog():
    catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    validate_catalog(catalog)
    return catalog


def validate_catalog(catalog):
    if catalog != build_catalog():
        raise ValueError("Rubric v2.0 differs from the authoritative workbook; rebuild/audit before use.")
    criteria = [c for task in catalog["catalogs"].values() for c in task["criteria"]]
    if not criteria or len(criteria) != len({c["id"] for c in criteria}):
        raise ValueError("Expected unique nonempty template criterion IDs.")
    if len(criteria) != catalog["criterion_counts"]["total"] or dict(Counter(c["dimension"] for c in criteria)) != catalog["criterion_counts"]["by_dimension"]:
        raise ValueError("Criterion counts differ from the authoritative template.")
    for criterion in criteria:
        if not criterion["id"].startswith(criterion["dimension"] + "-") or not criterion["description"].strip():
            raise ValueError("Invalid criterion identity/dimension/description.")


def task_criteria(task_type):
    return deepcopy(load_catalog()["catalogs"][task_type]["criteria"])


def applicability(task_type, features):
    conditions = {"always": True, "template_strand": features.get("complement_required", False),
                  "stop_or_incomplete": features.get("has_stop", False) or features.get("incomplete_codon_relevant", False),
                  "incomplete_codon_relevant": features.get("incomplete_codon_relevant", False),
                  "overlap": features.get("overlapping_occurrences", False)}
    return {c["id"]: bool(conditions[c["applicability"]]) for c in task_criteria(task_type)}


def validate_statuses(statuses, task_type, applicability_map=None, *, complete=False):
    """Separate task conditions from explanation-dependent VC applicability.

    Per Methodik B13 an always/task-applicable VC may be Not applicable when no
    explicit independently verifiable relevant claim is present. Required
    explanatory coverage remains RE; claim absence is never a VC error itself.
    """
    catalog = load_catalog(); criteria = catalog["catalogs"][task_type]["criteria"]
    if set(statuses) != {c["id"] for c in criteria}:
        raise ValueError("Missing or unknown criterion IDs.")
    if applicability_map is not None and set(applicability_map) != set(statuses):
        raise ValueError("Applicability criterion set mismatch.")
    for criterion in criteria:
        ident = criterion["id"]; value = statuses[ident]
        if value is None and not complete:
            continue
        if value not in catalog["statuses"][criterion["dimension"]]:
            raise ValueError(f"Invalid {criterion['dimension']} status for {ident}: {value}")
        if applicability_map is not None:
            if not applicability_map[ident] and value != "Not applicable":
                raise ValueError(f"Inapplicable criterion must be Not applicable: {ident}")
            if applicability_map[ident] and criterion["dimension"] == "RE" and value == "Not applicable":
                raise ValueError(f"Applicable RE cannot be Not applicable: {ident}")


def aggregate(criterion_statuses, task_type, applicability_map=None):
    validate_statuses(criterion_statuses, task_type, applicability_map)
    values = list(criterion_statuses.values())
    if not values or any(value is None for value in values):
        label = "no status"
    elif any(value in ("Incorrect", "Missing") for value in values):
        label = "incorrect"
    elif "Mostly incorrect" in values:
        label = "mostly incorrect"
    elif "Mostly correct" in values:
        label = "mostly correct"
    elif "Correct" in values:
        label = "correct"
    else:
        label = "no status"
    return {"label": label, "binary_label": binary_label(label), "requires_adjudication": label == "no status",
            "aggregation_basis": "saved_workbook_formula"}


def binary_label(label):
    for binary, labels in load_catalog()["annotation_contract"]["binary_groups"].items():
        if label in labels:
            return binary
    if label in (None, "no status", ""):
        return None
    raise ValueError(f"Unknown explanation label: {label}")


def caeer(rows, *, strict=False):
    """Match Übersicht B10/B11: only confirmed four-way labels enter denominator."""
    numerator = denominator = 0
    for row in rows:
        answer = row["answer_correctness"]
        if answer is not True and answer != "correct":
            continue
        label = row["explanation_label"]
        binary = binary_label(label)
        if binary is None:
            continue
        denominator += 1
        numerator += label == "incorrect" if strict else binary == "incorrect"
    return {"numerator": numerator, "denominator": denominator,
            "value": numerator / denominator if denominator else None,
            "strict": strict, "basis": "saved_workbook_formula"}


def main():
    CATALOG_FILE.write_text(json.dumps(build_catalog(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
