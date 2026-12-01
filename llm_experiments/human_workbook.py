"""Surgical, macro-preserving human workbook projection, never an XLSM round-trip.

Reuse the repository's native OOXML/template conventions. Sheet names and VBA
code names stay intact because the template's macros address them. Only reviewer
A is the primary human destination; B remains empty. No Excel/VBA is executed.
"""
from collections import defaultdict
from copy import deepcopy
import hashlib
from html import escape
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
LAYOUT_VERSION = '2.0'
MAIN_HEADERS = ["Aufgabentyp", "Review-ID", "Schwierigkeit", "Aufgabenstellung",
                "Erklärung (Original)", "Bewertung Erklärung (A)", "Review-Status (A)",
                "Human Reviewer", "Reviewer-Notiz"]
MAIN_SOURCE_COLUMNS = ('A','B','C','D','E','G','H','I','N')
REFERENCE_FIELDS = ("task_id", "task_type", "input", "conventions", "reference_answer",
                    "reference_evidence", "verification_details", "task_applicability")


def reference_projection(reference):
    return {k: deepcopy(reference[k]) for k in REFERENCE_FIELDS if k in reference}


def _row(values, number, prototype=None):
    row = ET.Element(tag("row"), {**({} if prototype is None else prototype.attrib), "r": str(number)})
    row.attrib.pop('spans',None)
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
    validations.set("count", str(len(validations)))
    return _insert_before_layout(text.encode(), "".join(nodes) + native.xml(validations)) if dimensions else text.encode()


def _navigation(raw, lastcol, lastrow, widths=(), pane=None):
    text = re.sub(r'<autoFilter\b[^>]*/>', '', raw.decode())
    if pane:
        text = re.sub(r'<pane\b[^>]*/>', '', text)
        text = re.sub(r'(<sheetView\b[^>]*>)', lambda m:m[0]+pane, text, count=1)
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


def _project_main_layout(raw):
    """Project original styles/widths with removed columns, rather than restyle."""
    root = ET.fromstring(raw); cols = root.find(tag('cols')); definitions = {}
    for c in cols:
        for n in range(int(c.get('min')), min(int(c.get('max')),16)+1): definitions[n] = dict(c.attrib)
    for c in list(cols): cols.remove(c)
    source_numbers = (1,2,3,4,5,7,8,9,14)
    for n, old in enumerate(source_numbers,1):
        ET.SubElement(cols,tag('col'),{**definitions[old],'min':str(n),'max':str(n)})
    return re.sub(r'<cols\b.*?</cols>',lambda m:native.xml(cols),raw.decode(),flags=re.S).encode()


def _links(raw, destinations):
    text = re.sub(r'<hyperlinks\b.*?</hyperlinks>', '', raw.decode(),flags=re.S)
    links = ET.Element(tag('hyperlinks'))
    for addr, location in destinations:
        ET.SubElement(links,tag('hyperlink'),{'ref':addr,'location':location})
    anchor = re.search(r'<(?:printOptions|pageMargins|pageSetup|drawing)\b',text)
    if not anchor: raise ValueError('No safe hyperlink insertion point')
    return (text[:anchor.start()]+native.xml(links)+text[anchor.start():]).encode()


def build_references(path, public_rows):
    """Readable, blinded scientific resource; identifying mapping stays private."""
    path = Path(path)
    if path.exists(): raise FileExistsError('Reference resource exists')
    def render(v):
        if isinstance(v,dict):
            return '<dl>'+''.join('<dt>'+escape(str(k).replace('_',' '))+'</dt><dd>'+render(x)+'</dd>' for k,x in v.items())+'</dl>'
        if isinstance(v,list): return '<ol>'+''.join('<li>'+render(x)+'</li>' for x in v)+'</ol>'
        if v is None: return '<span>Not recorded</span>'
        if type(v) is bool: return 'Yes' if v else 'No'
        return '<pre>'+escape(str(v))+'</pre>'
    sections = []
    for p in public_rows:
        ref = reference_projection(p['reference']); ref['task_id'] = p['review_id']
        sections.append('<section id="'+p['review_id']+'"><h2>'+p['review_id']+'</h2><p>'+escape(p['candidate']['task_type'])+'</p>'+render(ref)+'</section>')
    html = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Blinded scientific references</title>'
            '<style>body{font:16px system-ui;max-width:1000px;margin:2rem auto;padding:1rem}dt{font-weight:600;margin-top:.7rem}'
            'dd{margin-left:1.5rem}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}section{border-top:1px solid #ccd;padding:1rem 0}</style>'
            '<h1>Scientific references</h1><p>Find the full Review-ID with your browser search. Reference evidence supports independent verification; equivalent valid reasoning is accepted.</p>'
            + ''.join(sections)+'</html>')
    with path.open('x',encoding='utf-8',newline='') as stream: stream.write(html)
    return {'file':path.name,'sha256':runtime.digest(path),'review_ids':[p['review_id'] for p in public_rows]}


def build_workbook(path, public_rows, catalog, scientific_prompt, *, template=rubric.TEMPLATE):
    """Fresh template-faithful projection with A:K assessment fields only."""
    path = Path(path)
    if path.exists(): raise FileExistsError('Human workbook is immutable; use a fresh path')
    if not public_rows: raise ValueError('No human assignments')
    with ZipFile(template) as z: parts = {n:z.read(n) for n in z.namelist()}
    shared = [''.join(t.text or '' for t in s.findall('.//{*}t')) for s in ET.fromstring(parts['xl/sharedStrings.xml'])]
    for i in range(1,7):
        key = f'xl/worksheets/sheet{i}.xml'
        def inline(match):
            cell = ET.fromstring('<wrapper xmlns="'+NS+'">'+match[0]+'</wrapper>')[0]
            native.set_text(cell,shared[int(cell.findtext(tag('v')))])
            return native.xml(cell)
        parts[key] = re.sub(r'<c\b[^>]*\bt="s"[^>]*>.*?</c>',inline,parts[key].decode(),flags=re.S).encode()
    parts['xl/sharedStrings.xml'] = f'<sst xmlns="{NS}" count="0" uniqueCount="0"/>'.encode()
    main_key,crit_key = 'xl/worksheets/sheet4.xml','xl/worksheets/sheet2.xml'
    main_root,crit_root = ET.fromstring(parts[main_key]),ET.fromstring(parts[crit_key])
    main_data,crit_data = main_root.find(tag('sheetData')),crit_root.find(tag('sheetData'))
    # Remap each projected style to its original role, including header styles.
    def main_proto(source):
        proto = deepcopy(source); old={re.sub(r'\d','',c.get('r')):c for c in source}
        for c in list(proto): proto.remove(c)
        for n,col in enumerate(MAIN_SOURCE_COLUMNS,1):
            c=deepcopy(old[col]) if col in old else ET.Element(tag('c'),{'s':'2'})
            c.set('r',chr(64+n)+'1');proto.append(c)
        return proto
    main_rows = [_row(MAIN_HEADERS,1,main_proto(main_data[0]))]
    headers = [native.cell_value(c,[]) for c in crit_data[0]];headers[1]='Review-ID'
    crit_rows = [_row(headers,1,crit_data[0])]
    prototypes = {native.cell_value(next(c for c in row if c.get('r').startswith('C')),[]):row for row in list(crit_data)[1:]}
    locations,dimensions,main_links,criterion_links = {},[],[],[]
    source_formula = rubric.workbook_source(template)['Aufgaben & Antworten']['formulas']['G2']['text']
    for n,p in enumerate(public_rows,2):
        rid,c,ref = p['review_id'],p['candidate'],p['reference']
        if rid in locations: raise ValueError('Duplicate public review ID')
        start=len(crit_rows)+1
        for criterion in catalog['catalogs'][c['task_type']]['criteria']:
            rownum=len(crit_rows)+1
            crit_rows.append(_row([c['task_type'],rid,criterion['id'],criterion['dimension'],criterion['description'],criterion['applicability'],None,None,None,None,None],rownum,prototypes[criterion['id']]))
            dimensions.append((rownum,criterion['dimension']))
            criterion_links.append(('B'+str(rownum),"'Aufgaben & Antworten'!B"+str(n)))
        locations[rid]={'task_row':n,'criterion_first':start,'criterion_last':len(crit_rows)}
        row=_row([c['task_type'],rid,c.get('difficulty',''),c['question'],c['explanation'],None,'open',p['reviewer'],None],n,main_proto(main_data[1]))
        visible_lines=max(sum(max(1,(len(line)+width-1)//width) for line in value.split('\n')) for value,width in ((c['question'],64),(c['explanation'],66)))
        row.set('ht',str(min(409.5,max(78,visible_lines*15+12))));row.set('customHeight','1')
        _formula(row,'F',native.translate(source_formula,n-2))
        main_rows.append(row);main_links.append(('B'+str(n),"'Kriterienbewertung A'!B"+str(start)))
    parts[main_key]=_project_main_layout(_replace_rows(parts[main_key],main_rows,'I'))
    text=re.sub(r'<dataValidations\b.*?</dataValidations>','',parts[main_key].decode(),flags=re.S)
    text=re.sub(r'<conditionalFormatting\b.*?</conditionalFormatting>','',text,flags=re.S)
    dv=ET.Element(tag('dataValidations'),{'count':'1'})
    dv.append(_validation([f'G2:G{len(main_rows)}'],['open','in progress','reviewed']))
    parts[main_key]=_insert_before_layout(text.encode(),native.xml(dv))
    aggregate_styles={}
    for rule in ET.fromstring(parts[crit_key]).findall('.//'+tag('cfRule')):
        for f in rule.findall(tag('formula')):
            match=re.search(r'"([^"]+)"',f.text or '')
            if match and rule.get('dxfId'): aggregate_styles[match[1].casefold()]=rule.get('dxfId')
    labels=[label for values in catalog['annotation_contract']['binary_groups'].values() for label in values]
    cfs=[]
    for priority,label in enumerate(labels,1):
        if label not in aggregate_styles: raise ValueError('Template has no aggregate style for '+label)
        cf=ET.Element(tag('conditionalFormatting'),{'sqref':f'F2:F{len(main_rows)}'})
        rule=ET.SubElement(cf,tag('cfRule'),{'type':'cellIs','operator':'equal','priority':str(priority),'stopIfTrue':'1','dxfId':aggregate_styles[label]})
        ET.SubElement(rule,tag('formula')).text='"'+label+'"';cfs.append(native.xml(cf))
    parts[main_key]=_insert_before_layout(parts[main_key],''.join(cfs))
    parts[main_key]=_navigation(parts[main_key],'I',len(main_rows),pane='<pane xSplit="4" ySplit="1" topLeftCell="E2" activePane="bottomRight" state="frozen"/>')
    parts[main_key]=_links(parts[main_key],main_links)
    parts[crit_key]=_formats_and_validation(_replace_rows(parts[crit_key],crit_rows,'K'),dimensions,catalog)
    parts[crit_key]=_links(_navigation(parts[crit_key],'K',len(crit_rows)),criterion_links)
    parts['xl/worksheets/sheet3.xml']=_formats_and_validation(_replace_rows(parts['xl/worksheets/sheet3.xml'],[crit_rows[0]],'K'),[],catalog)
    hidden_key='xl/worksheets/sheet6.xml'; hidden=ET.fromstring(parts[hidden_key]);hidden_rows=list(hidden.find(tag('sheetData')))
    hidden_dimensions=[]
    for row in hidden_rows[1:]:
        number=int(row.get('r'));cells={re.sub(r'\d','',c.get('r')):c for c in row}
        if 'B' in cells: native.set_text(cells['B'],'')
        hidden_dimensions.append((number,native.cell_value(cells['D'],[])))
    parts[hidden_key]=_formats_and_validation(_replace_rows(parts[hidden_key],hidden_rows,'K'),hidden_dimensions,catalog)
    # Keep the original A:B overview layout/styles and useful classification
    # counts; remove metrics requiring identities, answer correctness or B.
    overview=ET.fromstring(parts['xl/worksheets/sheet1.xml']); originals=list(overview.find(tag('sheetData')))
    labels=['Erklärungsevaluation','Aufgaben','Correct (inkl. mostly correct)','Incorrect (inkl. mostly incorrect)',
            'Strictly correct','Strictly incorrect','Mostly correct','Mostly incorrect','Geprüfte Kriterien','Offene Kriterien','Review abgeschlossen','Pending']
    ovrows=[_row([label,None],n,originals[n-1]) for n,label in enumerate(labels,1)]
    native.set_text(ovrows[0][1],'Wert')
    formulas={2:f"COUNTA('Aufgaben & Antworten'!B2:B{len(main_rows)})",
              3:f'COUNTIF(\'Aufgaben & Antworten\'!F2:F{len(main_rows)},"correct")+COUNTIF(\'Aufgaben & Antworten\'!F2:F{len(main_rows)},"mostly correct")',
              4:f'COUNTIF(\'Aufgaben & Antworten\'!F2:F{len(main_rows)},"incorrect")+COUNTIF(\'Aufgaben & Antworten\'!F2:F{len(main_rows)},"mostly incorrect")',
              9:f'COUNTIF(\'Kriterienbewertung A\'!J2:J{len(crit_rows)},"ja")',
              10:f'ROWS(\'Kriterienbewertung A\'!J2:J{len(crit_rows)})-COUNTIF(\'Kriterienbewertung A\'!J2:J{len(crit_rows)},"ja")',
              11:f'COUNTIF(\'Aufgaben & Antworten\'!G2:G{len(main_rows)},"reviewed")',
              12:f'COUNTIF(\'Aufgaben & Antworten\'!F2:F{len(main_rows)},"no status")'}
    for n,label in ((5,'correct'),(6,'incorrect'),(7,'mostly correct'),(8,'mostly incorrect')):
        formulas[n]=f'COUNTIF(\'Aufgaben & Antworten\'!F2:F{len(main_rows)},"{label}")'
    for n,formula in formulas.items(): _formula(ovrows[n-1],'B',formula)
    parts['xl/worksheets/sheet1.xml']=_replace_rows(parts['xl/worksheets/sheet1.xml'],ovrows,'B')
    method_key='xl/worksheets/sheet5.xml';method=ET.fromstring(parts[method_key]);method_rows=list(method.find(tag('sheetData')))
    end=max(int(r.get('r')) for r in method_rows)
    instructions=[
        'Assess only in Kriterienbewertung A, columns G:K. B remains empty for VBA compatibility. Filter by category; do not sort, regenerate or reassign rows.',
        'Click a Review-ID to navigate between the response and its criteria. Scientific references: open the matching *_References.html beside this workbook and search the full Review-ID. All scientific input, conventions, deterministic evidence and applicability are available there.',
        'Keep questions and explanations verbatim. Do not use a separately recorded candidate answer or answer correctness. The reference is evidence, not a required reasoning trace.',
        'Use the original status dropdown, justification, literal evidence, Geprüft? and Reviewer-Notiz. For unresolved assessments leave status blank, explain why and select in progress or nein. This remains incomplete on import.',
        'Task applicability comes from the reference resource. To flag uncertainty, add Applicability: unresolved on its own line in the criterion Reviewer-Notiz. Never override a frozen applicability decision with a different Boolean value.',
        'For an applicable VC, Not applicable means no relevant explicit claim; a resolved Correct/Incorrect means a claim was assessed. Task-inapplicable VC means not_task_applicable. This is a representation of your explicit rating, not an automatic scientific judgment.',
        'Optional criterion note: Manual review: rubric conflict; reference conflict. Other supported labels: inappropriate RE reasoning; unresolved assessment; unresolved applicability; additional scientific error. Ordinary notes need no label. RE Incorrect is always flagged for manual review.',
        'Optional task Reviewer-Notiz error block, one field per line: Additional error: description / Evidence: exact quotation / Independent verification: your check. Use actual line breaks instead of slashes. A blank line ends the block.',
        'Optional task Reviewer-Notiz calculation block, one field per line: Calculation: description / Tool: method / Input: input / Result: result. Use line breaks instead of slashes. Indent continuation lines. Other prose is retained as a task note.',
        'Human Reviewer is the fixed category assignment. Review-Status remains the existing workflow dropdown; the overview and Geprüft? fields track progress. Blank ratings never imply Correct. Shared editing and native save/reopen require acceptance testing.'
    ]
    for line in instructions:
        end+=1;method_rows.append(_row(['Human Review',line],end,method_rows[1]))
    parts[method_key]=_replace_rows(parts[method_key],method_rows,'B')
    for i in range(1,7):
        key=f'xl/worksheets/sheet{i}.xml'
        parts[key]=re.sub(rb'(<c\b[^>]*>\s*<f\b.*?</f>)\s*<v>.*?</v>',rb'\1',parts[key],flags=re.S)
    parts['docProps/core.xml']=b'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"/>'
    parts['docProps/app.xml']=b'<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"/>'
    # Retain VBA, but regeneration can reorder responses and populate B. Keep
    # the existing guard even though assessment columns now exactly match A:K.
    parts['xl/drawings/drawing1.xml']=parts['xl/drawings/drawing1.xml'].replace(b'macro="KriterienAktualisieren"',b'macro=""').replace(b'Kriterien aktualisieren',b'Kriterien vorbereitet')
    wb=parts['xl/workbook.xml'].decode()
    wb=re.sub(r'<mc:AlternateContent\b.*?</mc:AlternateContent>','',wb,flags=re.S)
    wb=re.sub(r'<(?:xr:revisionPtr)\b[^>]*/>','',wb)
    wb=re.sub(r'<calcPr\b[^>]*/>','<calcPr calcMode="auto" fullCalcOnLoad="1" forceFullCalc="1"/>',wb)
    wb=re.sub(r'(activeTab=")\d+"',r'\g<1>3"',wb)
    parts['xl/workbook.xml']=wb.encode()
    parts.pop('xl/calcChain.xml',None)
    parts['xl/_rels/workbook.xml.rels']=re.sub(rb'<Relationship\b[^>]*Type="[^"]*/calcChain"[^>]*/>',b'',parts['xl/_rels/workbook.xml.rels'])
    parts['[Content_Types].xml']=re.sub(rb'<Override\b[^>]*PartName="/xl/calcChain.xml"[^>]*/>',b'',parts['[Content_Types].xml'])
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream,ZipFile(stream,'w',ZIP_DEFLATED) as z:
        for name,data in parts.items():z.writestr(name,data)
    return {'locations':locations,'criterion_rows':len(crit_rows)-1,'layout_version':LAYOUT_VERSION,
            'vba_sha256':hashlib.sha256(parts['xl/vbaProject.bin']).hexdigest(),'native_excel_verified':False}


def worksheet_cells(path):
    """Semantic cells for immutable-input checks; never trust cached formulas."""
    return rubric.workbook_source(path)


def verify_submission(path, issued, locations):
    actual, original = worksheet_cells(path), worksheet_cells(issued)
    if tuple(actual) != SHEETS or tuple(original) != SHEETS: raise ValueError("Worksheet structure changed")
    editable = defaultdict(set)
    for rid, loc in locations.items():
        editable["Aufgaben & Antworten"].update(("G" + str(loc["task_row"]), "I" + str(loc["task_row"])))
        for n in range(loc["criterion_first"], loc["criterion_last"] + 1):
            editable["Kriterienbewertung A"].update(col + str(n) for col in ("G", "H", "I", "J", "K"))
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
