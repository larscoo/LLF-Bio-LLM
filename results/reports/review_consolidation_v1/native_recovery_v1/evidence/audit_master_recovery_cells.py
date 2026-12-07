from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import re,xml.etree.ElementTree as ET
from llm_experiments import judge_review_runtime as rt
root=Path.cwd();out=root/'results/reports/review_consolidation_v1/native_recovery_v1'

def identity(path,part='xl/worksheets/sheet4.xml'):
    with ZipFile(path) as z:
        rels={r.get('Id'):r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        found=[]
        for s in ET.fromstring(z.read('xl/workbook.xml')).find('{*}sheets'):
            rid=s.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id');target=rels[rid]
            resolved=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            if resolved==part:
                p=ET.fromstring(z.read(part)).find('{*}sheetPr')
                found.append({'worksheet_name':s.get('name'),'sheet_id':s.get('sheetId'),'relationship_id':rid,'relationship_target':target,
                    'resolved_part':resolved,'code_name':None if p is None else p.get('codeName')})
        if len(found)!=1:raise ValueError('Ambiguous affected worksheet identity')
        return found[0]

def inspect(path,part='xl/worksheets/sheet4.xml'):
    with ZipFile(path) as z:
        raw=z.read(part);sheet=ET.fromstring(raw)
        shared=[''.join(t.text or '' for t in s.findall('.//{*}t')) for s in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
        styles=len(ET.fromstring(z.read('xl/styles.xml')).find('{*}cellXfs'))
        cells={};duplicates=[];bad_order=[];bad_rows=[];bad_style=[];bad_shared=[];bad_types=[];all_rows=[]
        def col(addr):
            letters=re.fullmatch(r'([A-Z]+)([0-9]+)',addr)[1]
            n=0
            for c in letters:n=n*26+ord(c)-64
            return n
        for row in sheet.findall('./{*}sheetData/{*}row'):
            number=int(row.get('r'));all_rows.append(number);sequence=[]
            for cell in row:
                if cell.tag.split('}')[-1]!='c':continue
                addr=cell.get('r');sequence.append(addr)
                if int(re.search(r'\d+$',addr)[0])!=number:bad_rows.append(addr)
                if addr in cells:duplicates.append(addr)
                if int(cell.get('s','0'))>=styles:bad_style.append(addr)
                value=cell.findtext('{*}v');kind=cell.get('t','n');resolved=value
                if kind=='s':
                    try:resolved=shared[int(value)]
                    except (ValueError,IndexError,TypeError):bad_shared.append(addr)
                elif kind=='inlineStr':resolved=''.join(x.text or '' for x in cell.findall('./{*}is//{*}t'))
                formula=cell.find('{*}f')
                representation={'type':kind,'value':resolved,'formula':None if formula is None else formula.text or '',
                    'formula_attributes':{} if formula is None else dict(formula.attrib)}
                cells[addr]={'semantic':representation,'attributes':dict(cell.attrib),'children':[c.tag for c in cell],
                    'xml':ET.tostring(cell,encoding='unicode')}
                if kind=='inlineStr' and (cell.find('{*}is') is None or value is not None or formula is not None):bad_types.append(addr)
            if sequence!=sorted(sequence,key=col):bad_order.append({'row':number,'actual_order':sequence,'expected_order':sorted(sequence,key=col)})
        return {'cells':cells,'issues':{'duplicate_cell_references':duplicates,'out_of_order_rows':bad_order,'cell_row_mismatches':bad_rows,
            'invalid_style_indices':bad_style,'invalid_shared_strings':bad_shared,'type_representation_mismatches':bad_types,
            'row_numbers_not_increasing':all_rows!=sorted(set(all_rows))},
            'dimension':sheet.find('{*}dimension').get('ref'),'root_attributes':dict(sheet.attrib),'cell_count':len(cells)}

paths={label:out/'evidence'/filename for label,filename in [('original','orig_02.xlsm'),('consolidated','bad_02.xlsm'),('repaired','repaired_02.xlsm')]}
identities={label:identity(path) for label,path in paths.items()}
results={label:inspect(path) for label,path in paths.items()}
rt.write_json(out/'worksheet_identity.json',identities)
rt.write_json(out/'cell_inventory.json',results)
bad,repair=results['consolidated']['cells'],results['repaired']['cells']
removed=[addr for addr in bad if addr not in repair]
added=[addr for addr in repair if addr not in bad]
changed=[addr for addr in bad.keys()&repair.keys() if bad[addr]['semantic']!=repair[addr]['semantic']]
substantive_removed=[addr for addr in removed if bad[addr]['semantic']['formula'] is not None or bad[addr]['semantic']['value'] not in (None,'')]
formula_changed=[a for a in changed if bad[a]['semantic']['formula']!=repair[a]['semantic']['formula'] or bad[a]['semantic']['formula_attributes']!=repair[a]['semantic']['formula_attributes']]
value_changed=[a for a in changed if bad[a]['semantic']['value']!=repair[a]['semantic']['value']]
rt.write_json(out/'repair_differences.json',{'removed_cells':removed,'removed_nonempty_or_formula_cells':substantive_removed,'added_cells':added,
    'semantic_changed_cells':changed,'formula_changed_cells':formula_changed,'value_changed_cells':value_changed,
    'removed_by_column':dict(Counter(re.sub(r'\d','',a) for a in removed)),
    'changed_by_column':dict(Counter(re.sub(r'\d','',a) for a in changed)),
    'exact_changed_representations':{a:{'before':bad.get(a),'repaired':repair.get(a)} for a in set(removed+added+changed)},
    'repaired_workbook_is_diagnostic_only':True})
print(rt.canonical({'identity':identities['consolidated'],
    'issues':{label:{k:len(v) if isinstance(v,list) else v for k,v in r['issues'].items()} for label,r in results.items()},
    'removed_cells':len(removed),'removed_nonempty_or_formula':len(substantive_removed),'removed_by_column':dict(Counter(re.sub(r'\d','',a) for a in removed)),
    'formula_changes':len(formula_changed),'value_changes':len(value_changed),'first_removed':removed[:20]}))
