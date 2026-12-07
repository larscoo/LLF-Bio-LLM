from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from openpyxl.formula.translate import Translator
from llm_experiments import judge_review_runtime as rt
out=Path('results/reports/review_consolidation_v1/native_recovery_v1')
def formulas(path):
    with ZipFile(path) as z:sheet=ET.fromstring(z.read('xl/worksheets/sheet4.xml'))
    cells={c.get('r'):c for c in sheet.findall('./{*}sheetData/{*}row/{*}c')}
    anchors={}
    for address,cell in cells.items():
        f=cell.find('{*}f')
        if f is not None and f.get('t')=='shared' and f.text:anchors[f.get('si')]=(address,f.text)
    result={}
    for address,cell in cells.items():
        f=cell.find('{*}f')
        if f is None:continue
        if f.get('t')=='shared' and not f.text:
            anchor,text=anchors[f.get('si')]
            result[address]=Translator('='+text,origin=anchor).translate_formula(address)[1:]
        else:result[address]=f.text or ''
    return result
before=formulas(out/'evidence/bad_02.xlsm');after=formulas(out/'evidence/repaired_02.xlsm')
changed=[a for a in before.keys()&after.keys() if before[a]!=after[a]]
result={'comparison':'expanded shared-formula semantics; cached values are compared separately',
    'before_formula_cells':len(before),'repaired_formula_cells':len(after),'removed_formula_cells':sorted(before.keys()-after.keys()),
    'added_formula_cells':sorted(after.keys()-before.keys()),'expanded_formula_changes':changed,
    'change_by_column':dict(Counter(''.join(c for c in a if c.isalpha()) for a in changed)),
    'details':{a:{'before':before[a],'repaired':after[a]} for a in changed},
    'repaired_workbook_authoritative':False,'no_formula_evaluation_or_scientific_metrics':True}
rt.write_json(out/'formula_semantics.json',result)
print(rt.canonical({k:v for k,v in result.items() if k not in ('details','expanded_formula_changes')}))
