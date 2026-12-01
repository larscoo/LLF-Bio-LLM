"""Surgical, macro-preserving human workbook projection, never an XLSM round-trip.

Reuse the repository's native OOXML/template conventions. Sheet names and VBA
code names stay intact because the template's macros address them. Only reviewer
A is the primary human destination; B remains empty. No Excel/VBA is executed.
"""
from collections import defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from dataset_pipeline import rubric_v20 as rubric
from . import review_workbooks as native
from . import judge_review_runtime as runtime

NS = native.NS
tag = native.tag
SHEETS = ("Übersicht", "Kriterienbewertung A", "Kriterienbewertung B",
          "Aufgaben & Antworten", "Methodik", "_Kriterien_Vorlage")
MAIN_HEADERS = ["Aufgabentyp", "Review-ID", "Original Task-ID", "Aufgabenstellung",
                "Erklärung (Original)", "Aufgabeneingabe (JSON)", "Bewertung Erklärung (Human)",
                "Review-Status", "Human Reviewer", "Wissenschaftliche Referenz (JSON)",
                "Aufgaben-Anwendbarkeit (JSON)", "Konventionen (JSON)", "Fortschritt",
                "Zusätzliche Fehler und Prüfungen (JSON)", "Kriterien"]
CRITERION_EXTRA = ["Anwendbarkeit Aufgabe", "VC-Aussage", "Manuelle Prüfung",
                   "Prüfgründe", "Human Reviewer"]
REFERENCE_FIELDS = ("task_id", "task_type", "input", "conventions", "reference_answer",
                    "reference_evidence", "verification_details", "task_applicability")


def reference_projection(reference):
    return {k: deepcopy(reference[k]) for k in REFERENCE_FIELDS if k in reference}


def _row(values, number, prototype=None):
    row = ET.Element(tag("row"), {"r": str(number), "ht": "68" if number > 1 else "30", "customHeight": "1"})
    styles = {} if prototype is None else {re.sub(r"\d", "", c.get("r")): c.get("s", "2") for c in prototype}
    for i, value in enumerate(values, 1):
        col = ""; n = i
        while n:
            n, x = divmod(n - 1, 26); col = chr(65 + x) + col
        fallback = styles.get('K', '2') if number == 1 else '2'
        c = ET.SubElement(row, tag("c"), {"r": col + str(number), "s": styles.get(col, fallback)})
        if value is not None:
            if len(str(value).encode('utf-16-le')) // 2 > 32767 or re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', str(value)):
                raise ValueError('Scientific text cannot be represented losslessly in an Excel cell')
            native.set_text(c, str(value))
    return row


def _formula(row, col, formula):
    cell = next(c for c in row if re.sub(r"\d", "", c.get("r")) == col)
    cell.attrib.pop("t", None)
    for child in list(cell): cell.remove(child)
    ET.SubElement(cell, tag("f")).text = formula


def _replace_rows(raw, rows, lastcol):
    text = native.replace_data(raw, rows, f"A1:{lastcol}{len(rows)}")
    # XML literal CR/CRLF would normalize to LF on parse. Preserve original
    # scientific strings through character references instead of changing them.
    return re.sub(r'<sheetData>.*?</sheetData>', lambda m: m[0].replace('\r', '&#13;'), text, flags=re.S).encode()


def _insert_before_layout(raw, payload):
    text = raw.decode()
    # OOXML sheet order: filter, conditional formatting, validation, hyperlinks,
    # print settings/margins/setup, drawings. Never append after drawing/setup.
    match = re.search(r"<(?:conditionalFormatting|dataValidations|hyperlinks|printOptions|pageMargins|pageSetup|drawing)\b", text)
    if not match: raise ValueError("Unsupported worksheet layout")
    return (text[:match.start()] + payload + text[match.start():]).encode()


def _validation(areas, choices):
    node = ET.Element(tag("dataValidation"), {"type": "list", "allowBlank": "1", "showErrorMessage": "1", "sqref": " ".join(areas)})
    ET.SubElement(node, tag("formula1")).text = '"' + ",".join(choices) + '"'
    return node


def _formats_and_validation(raw, dimensions, catalog):
    source = ET.fromstring(raw)
    # Reuse source differential styles for exact current status conditions.
    styles = {}
    for rule in source.findall(".//" + tag("cfRule")):
        for f in rule.findall(tag("formula")):
            m = re.search(r'"([^"]+)"', f.text or "")
            if m and m[1] in (*catalog["statuses"]["RE"], "Not assessable") and "dxfId" in rule.attrib:
                styles[m[1]] = rule.get("dxfId")
    # The authoritative template lacks a Not applicable color rule. Reuse its
    # existing neutral unresolved style, without retaining the obsolete status.
    if "Not applicable" not in styles and "Not assessable" in styles:
        styles["Not applicable"] = styles["Not assessable"]
    text = re.sub(r"<conditionalFormatting\b.*?</conditionalFormatting>", "", raw.decode(), flags=re.S)
    text = re.sub(r"<dataValidations\b.*?</dataValidations>", "", text, flags=re.S)
    nodes = []; validations = ET.Element(tag("dataValidations"))
    priority = 0
    for dimension in ("RE", "VC"):
        rows = [n for n, d in dimensions if d == dimension]
        if not rows: continue
        areas = [f"G{n}" for n in rows]
        validations.append(_validation(areas, catalog["statuses"][dimension]))
        for status in catalog["statuses"][dimension]:
            if status not in styles: raise ValueError("Template has no formatting style for " + status)
            priority += 1
            cf = ET.Element(tag("conditionalFormatting"), {"sqref": " ".join(areas)})
            rule = ET.SubElement(cf, tag("cfRule"), {"type": "cellIs", "operator": "equal", "priority": str(priority), "stopIfTrue": "1", "dxfId": styles[status]})
            ET.SubElement(rule, tag("formula")).text = '"' + status + '"'
            nodes.append(native.xml(cf))
    last = len(dimensions) + 1
    if dimensions:
        validations.append(_validation([f"J2:J{last}"], ["ja", "in progress", "nein"]))
        validations.append(_validation([f"L2:L{last}"], ["ja", "nein", "unresolved"]))
        vc_areas = [f'M{n}' for n, dimension in dimensions if dimension == 'VC']
        if vc_areas: validations.append(_validation(vc_areas, ["present", "absent", "not_task_applicable", "unresolved"]))
        validations.append(_validation([f"N2:N{last}"], ["ja", "nein"]))
    validations.set("count", str(len(validations)))
    return _insert_before_layout(text.encode(), "".join(nodes) + native.xml(validations)) if dimensions else text.encode()


def _navigation(raw, lastcol, lastrow, widths=()):
    text = re.sub(r'<autoFilter\b[^>]*/>', '', raw.decode())
    text = re.sub(r'<pane\b[^>]*/>', '', text)
    text = re.sub(r'(<sheetView\b[^>]*>)', r'\1<pane xSplit="2" ySplit="1" topLeftCell="C2" activePane="bottomRight" state="frozen"/>', text, count=1)
    if widths:
        # Split the template's broad column intervals before applying new roles.
        root = ET.fromstring(text); cols = root.find(tag('cols'))
        definitions = {}
        if cols is not None:
            for c in cols:
                for n in range(int(c.get('min')), min(int(c.get('max')), 32) + 1): definitions[n] = dict(c.attrib)
            for c in list(cols): cols.remove(c)
            for n, width in widths: definitions[n] = {**definitions.get(n, {}), 'width': str(width), 'customWidth': '1'}
            for n, attrs in sorted(definitions.items()): ET.SubElement(cols, tag('col'), {**attrs, 'min': str(n), 'max': str(n)})
            colxml = native.xml(cols)
            text = re.sub(r'<cols\b.*?</cols>', lambda m: colxml, text, flags=re.S)
    return _insert_before_layout(text.encode(), f'<autoFilter ref="A1:{lastcol}{lastrow}"/>')


def template_audit(template=rubric.TEMPLATE):
    with ZipFile(template) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    sheets = rubric.workbook_source(template)
    workbook = ET.fromstring(parts["xl/workbook.xml"])
    return {"template_sha256": runtime.digest(template), "vba_sha256": hashlib.sha256(parts["xl/vbaProject.bin"]).hexdigest(),
            "sheet_names": list(sheets), "sheet_code_names": {n: ET.fromstring(parts[f"xl/worksheets/sheet{i}.xml"]).find(tag("sheetPr")).get("codeName") for i, n in enumerate(SHEETS, 1)},
            "formula_counts": {n: len(s["formulas"]) for n, s in sheets.items()},
            "validation_counts": {n: len(s["validations"]) for n, s in sheets.items()},
            "conditional_format_groups": {n: len(s["conditional_formats"]) for n, s in sheets.items()},
            "defined_names": [n.get("name") for n in workbook.findall(".//" + tag("definedName"))],
            "tables": [n for n in parts if n.startswith("xl/tables/")],
            "native_excel_verified": False}


def build_workbook(path, public_rows, catalog, scientific_prompt, *, template=rubric.TEMPLATE):
    """Only a new workbook. public_rows is an explicit public-field projection."""
    path = Path(path)
    if path.exists(): raise FileExistsError("Human workbook is immutable; use a fresh path")
    if not public_rows: raise ValueError("No human assignments")
    with ZipFile(template) as z: parts = {n: z.read(n) for n in z.namelist()}
    shared = ["".join(t.text or "" for t in s.findall(".//{*}t")) for s in ET.fromstring(parts["xl/sharedStrings.xml"])]
    # Convert every old shared string to an inline value, then prune the original
    # pool. Deleted examples and headers must not survive as hidden ZIP content.
    for i in range(1, 7):
        key = f"xl/worksheets/sheet{i}.xml"
        def inline(match):
            cell = ET.fromstring('<wrapper xmlns="' + NS + '">' + match[0] + '</wrapper>')[0]
            native.set_text(cell, shared[int(cell.findtext(tag("v")))])
            return native.xml(cell)
        parts[key] = re.sub(r'<c\b[^>]*\bt="s"[^>]*>.*?</c>', inline, parts[key].decode(), flags=re.S).encode()
    parts["xl/sharedStrings.xml"] = f'<sst xmlns="{NS}" count="0" uniqueCount="0"/>'.encode()
    main_key = "xl/worksheets/sheet4.xml"; crit_key = "xl/worksheets/sheet2.xml"
    main_root = ET.fromstring(parts[main_key]); crit_root = ET.fromstring(parts[crit_key])
    main_proto = main_root.find(tag("sheetData"))[1]; crit_proto = crit_root.find(tag("sheetData"))[1]
    main_rows = [_row(MAIN_HEADERS, 1, main_root.find(tag("sheetData"))[0])]
    crit_headers = [native.cell_value(c, []) for c in crit_root.find(tag("sheetData"))[0]]
    crit_headers[1] = "Review-ID"
    crit_rows = [_row(crit_headers + CRITERION_EXTRA, 1, crit_root.find(tag("sheetData"))[0])]
    locations = {}; dimensions = []
    source_formula = rubric.workbook_source(template)["Aufgaben & Antworten"]["formulas"]["G2"]["text"]
    for n, p in enumerate(public_rows, 2):
        rid = p["review_id"]; c = p["candidate"]; ref = p["reference"]; reviewer = p["reviewer"]
        if rid in locations: raise ValueError("Duplicate public review ID")
        start = len(crit_rows) + 1
        for criterion in catalog["catalogs"][c["task_type"]]["criteria"]:
            rownum = len(crit_rows) + 1
            crit_rows.append(_row([c["task_type"], rid, criterion["id"], criterion["dimension"], criterion["description"],
                                   criterion["applicability"], None, None, None, None, None,
                                   "ja" if ref["task_applicability"][criterion["id"]] else "nein", None, "nein", None, reviewer], rownum, crit_proto))
            dimensions.append((rownum, criterion["dimension"]))
        locations[rid] = {"task_row": n, "criterion_first": start, "criterion_last": len(crit_rows)}
        scientific = {k: ref[k] for k in ("reference_answer", "reference_evidence", "verification_details") if k in ref}
        row = _row([c["task_type"], rid, c["task_id"], c["question"], c["explanation"], runtime.canonical(c["input"]),
                    None, "open", reviewer, runtime.canonical(scientific), runtime.canonical(ref["task_applicability"]),
                    runtime.canonical(ref.get("conventions", {})), None, None, None], n, main_proto)
        visible_lines = max(sum(max(1, (len(line)+width-1)//width) for line in value.split('\n')) for value, width in ((c['question'], 64), (c['explanation'], 90)))
        row.set('ht', str(min(409.5, max(68, visible_lines*15+12))))
        _formula(row, "G", native.translate(source_formula, n - 2))
        _formula(row, "M", f'COUNTIF(\'Kriterienbewertung A\'!J{start}:J{len(crit_rows)},"ja")/ROWS(\'Kriterienbewertung A\'!J{start}:J{len(crit_rows)})')
        _formula(row, "O", f'HYPERLINK("#\'Kriterienbewertung A\'!B{start}","Kriterien")')
        main_rows.append(row)
    parts[main_key] = _replace_rows(parts[main_key], main_rows, "O")
    # Remove final-answer, model, second-reviewer and confirmed-label dropdowns.
    text = re.sub(r'<dataValidations\b.*?</dataValidations>', '', parts[main_key].decode(), flags=re.S)
    text = re.sub(r'<conditionalFormatting\b.*?</conditionalFormatting>', '', text, flags=re.S)
    dv = ET.Element(tag("dataValidations"), {"count": "1"})
    dv.append(_validation([f"H2:H{len(main_rows)}"], ["open", "in progress", "reviewed"]))
    parts[main_key] = _insert_before_layout(text.encode(), native.xml(dv))
    # Existing aggregate colors, extended to every new human response row.
    primary_cf = ET.fromstring(parts[crit_key]); aggregate_styles = {}
    for rule in primary_cf.findall('.//'+tag('cfRule')):
        for f in rule.findall(tag('formula')):
            match = re.search(r'"([^"]+)"', f.text or '')
            if match and rule.get('dxfId'): aggregate_styles[match[1].casefold()] = rule.get('dxfId')
    labels = [label for values in catalog['annotation_contract']['binary_groups'].values() for label in values]
    cfs = []
    for priority, label in enumerate(labels, 1):
        if label not in aggregate_styles: raise ValueError('Template has no aggregate style for '+label)
        cf = ET.Element(tag('conditionalFormatting'), {'sqref': f'G2:G{len(main_rows)}'})
        rule = ET.SubElement(cf, tag('cfRule'), {'type': 'cellIs', 'operator': 'equal', 'priority': str(priority), 'stopIfTrue': '1', 'dxfId': aggregate_styles[label]})
        ET.SubElement(rule, tag('formula')).text = '"'+label+'"'; cfs.append(native.xml(cf))
    parts[main_key] = _insert_before_layout(parts[main_key], ''.join(cfs))
    parts[main_key] = _navigation(parts[main_key], 'O', len(main_rows), [(3, 36), (6, 64), (10, 80), (11, 42), (12, 50), (13, 18), (14, 70), (15, 18)])
    parts[crit_key] = _formats_and_validation(_replace_rows(parts[crit_key], crit_rows, "P"), dimensions, catalog)
    parts[crit_key] = _navigation(parts[crit_key], 'P', len(crit_rows), [(12, 20), (13, 26), (14, 20), (15, 44), (16, 24)])
    # Preserve VBA sheet dependencies. B is a blank compatibility sheet, never a
    # second primary assignment and never a carrier of judge/human assessments.
    parts["xl/worksheets/sheet3.xml"] = _formats_and_validation(_replace_rows(parts["xl/worksheets/sheet3.xml"], [crit_rows[0]], "P"), [], catalog)
    hidden_key = 'xl/worksheets/sheet6.xml'
    hidden = ET.fromstring(parts[hidden_key]); hidden_rows = list(hidden.find(tag('sheetData')))
    hidden_dimensions = []
    for row in hidden_rows[1:]:
        number = int(row.get('r')); cells = {re.sub(r'\d', '', c.get('r')): c for c in row}
        if 'B' in cells: native.set_text(cells['B'], '')
        hidden_dimensions.append((number, native.cell_value(cells['D'], [])))
    parts[hidden_key] = _formats_and_validation(_replace_rows(parts[hidden_key], hidden_rows, 'K'), hidden_dimensions, catalog)
    # Replace the two-reviewer/answer-correctness metric dashboard with human
    # progress. Scientific metric computation is a separate authorized analysis.
    overview = ET.fromstring(parts["xl/worksheets/sheet1.xml"])
    ovrows = [_row(["Human Review", "Wert"], 1, overview.find(tag('sheetData'))[0]), _row(["Zugewiesene Antworten", None], 2),
              _row(["Abgeschlossene Kriterien", None], 3), _row(["Offene Klassifikationen", None], 4)]
    for row in ovrows[1:]: row.set('ht', '22')
    _formula(ovrows[1], "B", f"COUNTA('Aufgaben & Antworten'!B2:B{len(main_rows)})")
    _formula(ovrows[2], "B", f'COUNTIF(\'Kriterienbewertung A\'!J2:J{len(crit_rows)},"ja")')
    _formula(ovrows[3], "B", f'COUNTIF(\'Aufgaben & Antworten\'!G2:G{len(main_rows)},"no status")')
    parts["xl/worksheets/sheet1.xml"] = _replace_rows(parts["xl/worksheets/sheet1.xml"], ovrows, "B")
    # Methodology is copied verbatim. Append operational instructions separately.
    method_key = "xl/worksheets/sheet5.xml"; method = ET.fromstring(parts[method_key]); method_rows = list(method.find(tag("sheetData")))
    end = max(int(r.get("r")) for r in method_rows)
    for line in ["Human review: use Kriterienbewertung A only. B is retained for native macro compatibility.",
                 "Enter statuses, justification, literal evidence, checked indicator, VC claim applicability and manual reason codes. Separate multiple reason codes with commas.",
                 "Blank ratings are unassigned. Scientifically unresolved ratings need a justification, checked=in progress or nein, manual review=ja and unresolved_assessment.",
                 "Allowed manual reason codes: " + ', '.join(runtime.MANUAL_REASONS),
                 "Additional errors/calculations: enter a JSON object with additional_scientific_errors and verification_calculations arrays in Aufgaben & Antworten column N, using the existing scientific review schema.",
                 "Do not run criteria regeneration macros after starting assessments. Preserve original inputs and assigned reviewer. Do not unblind before finalization.",
                 "Reference evidence is factual guidance, not a mandatory explanation trace. Original explanations can disclose their author naturally; their wording is preserved.",
                 "Scientific Evaluation Prompt (verbatim):", *scientific_prompt.splitlines()]:
        end += 1; method_rows.append(_row(["", line], end))
    parts[method_key] = _replace_rows(parts[method_key], method_rows, "B")
    # Clear formula caches everywhere, including inherited hidden/template cells.
    for i in range(1, 7):
        key = f"xl/worksheets/sheet{i}.xml"
        parts[key] = re.sub(rb'(<c\b[^>]*>\s*<f\b.*?</f>)\s*<v>.*?</v>', rb'\1', parts[key], flags=re.S)
    parts["docProps/core.xml"] = b'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"/>'
    parts["docProps/app.xml"] = b'<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"/>'
    # The inherited synchronization macro only snapshots A:K and would not
    # preserve the additional human applicability/flag columns L:P after a sort.
    # Retain its VBA byte-identically but disarm its drawing button in this copy.
    parts['xl/drawings/drawing1.xml'] = parts['xl/drawings/drawing1.xml'].replace(b'macro="KriterienAktualisieren"', b'macro=""').replace(b'Kriterien aktualisieren', b'Kriterien vorbereitet')
    wb = parts["xl/workbook.xml"].decode()
    wb = re.sub(r'<mc:AlternateContent\b.*?</mc:AlternateContent>', '', wb, flags=re.S)
    wb = re.sub(r'<(?:xr:revisionPtr)\b[^>]*/>', '', wb)
    wb = re.sub(r'<calcPr\b[^>]*/>', '<calcPr calcMode="auto" fullCalcOnLoad="1" forceFullCalc="1"/>', wb)
    parts["xl/workbook.xml"] = wb.encode()
    # Calculation chain is invalid after row extension. Excel reconstructs it.
    parts.pop("xl/calcChain.xml", None)
    parts["xl/_rels/workbook.xml.rels"] = re.sub(rb'<Relationship\b[^>]*Type="[^"]*/calcChain"[^>]*/>', b'', parts["xl/_rels/workbook.xml.rels"])
    parts["[Content_Types].xml"] = re.sub(rb'<Override\b[^>]*PartName="/xl/calcChain.xml"[^>]*/>', b'', parts["[Content_Types].xml"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream, ZipFile(stream, "w", ZIP_DEFLATED) as z:
        for name, data in parts.items(): z.writestr(name, data)
    return {"locations": locations, "criterion_rows": len(crit_rows) - 1,
            "vba_sha256": hashlib.sha256(parts["xl/vbaProject.bin"]).hexdigest(), "native_excel_verified": False}


def worksheet_cells(path):
    """Semantic cells for immutable-input checks; never trust cached formulas."""
    return rubric.workbook_source(path)


def verify_submission(path, issued, locations):
    actual, original = worksheet_cells(path), worksheet_cells(issued)
    if tuple(actual) != SHEETS or tuple(original) != SHEETS: raise ValueError("Worksheet structure changed")
    editable = defaultdict(set)
    for rid, loc in locations.items():
        editable["Aufgaben & Antworten"].update(("H" + str(loc["task_row"]), "N" + str(loc["task_row"])))
        for n in range(loc["criterion_first"], loc["criterion_last"] + 1):
            editable["Kriterienbewertung A"].update(col + str(n) for col in ("G", "H", "I", "J", "K", "L", "M", "N", "O"))
    for name in SHEETS:
        a, b = actual[name], original[name]
        if a["state"] != b["state"] or a["formulas"] != b["formulas"]: raise ValueError("Worksheet state or formulas changed")
        keys = set(a["cells"]) | set(b["cells"])
        for addr in keys - editable[name] - set(b["formulas"]):
            if a["cells"].get(addr, "") != b["cells"].get(addr, ""): raise ValueError("Immutable human input changed")
    with ZipFile(path) as a, ZipFile(issued) as b:
        if a.read("xl/vbaProject.bin") != b.read("xl/vbaProject.bin"): raise ValueError("Human workbook VBA changed")
        if any("externalLink" in n or "connections" in n for n in a.namelist()): raise ValueError("External workbook content prohibited")
        for n in a.namelist():
            if n.endswith('.rels') and re.search(rb'TargetMode="External"', a.read(n)): raise ValueError("External links prohibited")
    return actual
