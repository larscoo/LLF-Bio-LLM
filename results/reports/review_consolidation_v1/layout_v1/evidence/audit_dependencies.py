from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import re,xml.etree.ElementTree as ET
from llm_experiments import review_consolidation as c,judge_review_runtime as rt,human_vba_scan
root=Path.cwd();out=root/'results/reports/review_consolidation_v1/layout_v1'
source=root/'results/reports/review_consolidation_v1/native_recovery_v1/Pilot_Qwen35_122B.xlsm'
with ZipFile(source) as z:
    book=ET.fromstring(z.read('xl/workbook.xml'));relations={r.get('Id'):r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
    dependencies=[];formula_counts=Counter();control_ranges=[];sheets=[];main=None
    for sheet in book.find('{*}sheets'):
        name=sheet.get('name');sheets.append(name);target=relations[sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]
        part=target.lstrip('/') if target.startswith('/') else 'xl/'+target;xml=ET.fromstring(z.read(part))
        if name=='Aufgaben & Antworten':main=xml
        for cell in xml.findall('./{*}sheetData/{*}row/{*}c'):
            f=cell.find('{*}f')
            if f is None:continue
            formula_counts[name]+=1
            for dependency in c.removed_column_references(f.text or '',name):
                owner_removed=name=='Aufgaben & Antworten' and c._cell_position(cell.get('r'))[1]>21
                dependencies.append({'worksheet':name,'cell':cell.get('r'),'formula':f.text or '',**dependency,
                    'owner_is_removed_presentation_field':owner_removed})
        for node in xml.iter():
            kind=node.tag.split('}')[-1]
            if kind in ('formula','formula1','formula2'):
                for dep in c.removed_column_references(node.text or '',name):
                    dependencies.append({'worksheet':name,'control':kind,**dep,'owner_is_removed_presentation_field':False})
            if name=='Aufgaben & Antworten' and kind in ('conditionalFormatting','dataValidation'):
                control_ranges.append({'type':kind,'sqref':node.get('sqref'),'references_removed_columns':any(c._cell_position(p)[1]>21 for a in node.get('sqref','').split() for p in a.split(':'))})
    named=[]
    for node in book.find('{*}definedNames'):
        context=sheets[int(node.get('localSheetId'))] if node.get('localSheetId') is not None else 'Aufgaben & Antworten'
        named.append({'attributes':dict(node.attrib),'formula':node.text or '',
            'removed_column_references':c.removed_column_references(node.text or '',context)})
    modules=human_vba_scan.sources(z.read('xl/vbaProject.bin'));vba=[]
    for name,raw in modules.items():
        text=raw.decode('cp1252');literals=re.findall(r'(?:Range|Columns)\(\s*"([^"]+)"',text,re.I)
        numeric=[int(n) for n in re.findall(r'Cells\([^,]+,\s*(\d+)\s*\)',text)]
        removed_literals=[a for a in literals if c.removed_column_references(a if re.search(r'\d',a) else a+':'+a,'Aufgaben & Antworten')]
        if removed_literals or any(22<=n<=46 for n in numeric):raise ValueError('Potential essential VBA reference into removed main columns')
        vba.append({'module':name,'source_sha256':rt.value_hash(text),'literal_range_or_column_references':literals,
            'numeric_cell_columns':sorted(set(numeric)),'removed_column_reference_found':False})
    drawing=ET.fromstring(z.read('xl/drawings/drawing1.xml'))
    anchors=[{'endpoint':node.tag.split('}')[-1],**{n.tag.split('}')[-1]:n.text for n in node}} for node in drawing.findall('.//{*}from')+drawing.findall('.//{*}to')]
    result={'source':str(source.relative_to(root)),'source_sha256':rt.digest(source),'formula_counts':dict(formula_counts),
        'removed_column_dependencies':dependencies,'retained_formula_or_control_dependencies':sum(not d['owner_is_removed_presentation_field'] for d in dependencies),
        'main_control_ranges':control_ranges,'defined_names':named,'vba_inspection':vba,
        'main_filter_before':main.find('{*}autoFilter').get('ref'),'main_dimension_before':main.find('{*}dimension').get('ref'),
        'calculation_chain_present':'xl/calcChain.xml' in z.namelist(),'drawing_anchor_before':anchors,
        'necessary_dependency_actions':['Remove the redundant V:AT fields and their own formulas, including Y references to V/W.',
            'Retain G/J/M/Q formulas unchanged; no retained formula, name, VBA or control requires the removed fields.',
            'Bound dimensions, column definitions and AutoFilter to U.',
            'Move the existing disarmed drawing button from AW1 to below the data within A:U; no new control or worksheet.'],
        'new_hidden_columns_or_worksheets_required':False,'scientific_metrics_evaluated':False}
    if result['retained_formula_or_control_dependencies'] or any(r['references_removed_columns'] for r in control_ranges) or any(n['removed_column_references'] for n in named):
        raise ValueError('Retained dependency requires a separately justified equivalent before removal')
rt.write_json(out/'dependencies_before.json',result)
print(rt.canonical({'removed_field_reference_occurrences':len(dependencies),'retained_formula_or_control_dependencies':0,
    'named_range_dependencies':0,'vba_dependencies':0,'existing_drawing_relocation_required':True,'new_columns_or_sheets_required':False}))
