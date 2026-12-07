from pathlib import Path
from zipfile import ZipFile
from collections import Counter
from openpyxl import load_workbook
import re,xml.etree.ElementTree as ET,warnings
from llm_experiments import judge_review_runtime as rt,review_consolidation as c
out=Path('results/reports/review_consolidation_v1/native_recovery_v1');pilot=out/'Pilot_Qwen35_122B.xlsm'
with ZipFile(pilot) as z,ZipFile(out/'evidence/bad_02.xlsm') as bad:
    if set(z.namelist())!=set(bad.namelist()):raise ValueError('Pilot package inventory changed')
    changed=[name for name in z.namelist() if z.read(name)!=bad.read(name)]
    # Compare cell element representations by identity, preserving style/type,
    # formula/cache and text; only the physical sibling order may differ.
    for name in changed:
        if name!='xl/worksheets/sheet4.xml':raise ValueError('Unexpected OOXML repair outside affected worksheet: '+name)
        def cell_map(raw):
            root=ET.fromstring(raw)
            def logical(node):return (node.tag,dict(node.attrib),node.text or '',tuple(logical(c) for c in node))
            return {cell.get('r'):logical(cell) for cell in root.findall('./{*}sheetData/{*}row/{*}c')}
        if cell_map(z.read(name))!=cell_map(bad.read(name)):raise ValueError('Cell representation changed beyond sibling order')
        def normalize_order(raw):
            root=ET.fromstring(raw)
            for row in root.findall('./{*}sheetData/{*}row'):
                row[:]=sorted(row,key=lambda cell:c._cell_position(cell.get('r'))[1])
            return ET.tostring(root)
        if normalize_order(z.read(name))!=normalize_order(bad.read(name)):raise ValueError('Non-order worksheet change found')
with warnings.catch_warnings(record=True) as notices:
    book=load_workbook(pilot,read_only=True,keep_vba=True,data_only=False)
    if len(book.sheetnames)!=9:raise ValueError('Pilot typed reader sheet inventory mismatch')
    main=book['Aufgaben & Antworten']
    for row in range(9,142):
        if main['H'+str(row)].value is None and main['T'+str(row)].value=='ja':raise ValueError('Typed sequential reader loses reordered workflow cell')
    book.close()
rt.write_json(out/'pilot_storage_proof.json',{'changed_uncompressed_parts':changed,
    'all_cell_attributes_types_styles_values_formulas_and_caches_identical':True,'only_physical_cell_sibling_order_changed':True,
    'new_storage_guard':c.validate_cell_storage(pilot),'read_only_openpyxl':'pass','typed_reader_worksheets':9,
    'reader_warnings':[str(w.message) for w in notices],'native_excel_acceptance':False,
    'original_incompatible_master_modified':False,'pilot_sha256':rt.digest(pilot)})
print(rt.canonical({'changed_parts':changed,'only_cell_sibling_order_changed':True,'all_cell_representations_preserved':True,
    'read_only_typed_reader':'pass','native_excel_acceptance':'pending'}))
