"""Read-only OOXML comparison: authoritative template, old fixture, new fixture."""
from collections import Counter
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import human_workbook as workbook, judge_review_runtime as rt


def inspect(path):
    semantic=rubric.workbook_source(path)
    result={}
    with ZipFile(path) as z:
        for i,name in enumerate(workbook.SHEETS,1):
            root=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
            rows=list(root.find(workbook.tag('sheetData')))
            result[name]={
                'populated_rows':len(rows), 'dimension':root.find(workbook.tag('dimension')).get('ref'),
                'headers':{k:v for k,v in semantic[name]['cells'].items() if k[1:]=='1'},
                'state':semantic[name]['state'],
                'code_name':root.find(workbook.tag('sheetPr')).get('codeName'),
                'column_definitions':[dict(c.attrib) for c in (root.find(workbook.tag('cols')) or [])],
                'row_height_groups':dict(Counter(r.get('ht','default') for r in rows)),
                'panes':[dict(c.attrib) for c in root.findall('.//'+workbook.tag('pane'))],
                'filters':[dict(c.attrib) for c in root.findall(workbook.tag('autoFilter'))],
                'formulas':semantic[name]['formulas'],
                'validations':semantic[name]['validations'],
                'conditional_formats':semantic[name]['conditional_formats'],
                'extension_cf_rules':[ET.tostring(c,encoding='unicode') for c in root.iter() if c.tag.endswith('}cfRule') and c.tag!=workbook.tag('cfRule')],
                'links':[dict(c.attrib) for c in root.findall('.//'+workbook.tag('hyperlink'))],
                'unchanged_layout_components':{c.tag.split('}')[-1]:ET.tostring(c,encoding='unicode') for c in root if c.tag.split('}')[-1] not in ('sheetData','dimension','cols','conditionalFormatting','dataValidations','autoFilter','hyperlinks','sheetViews')},
            }
        result['_parts']={n:rt.digest_bytes(z.read(n)) if hasattr(rt,'digest_bytes') else __import__('hashlib').sha256(z.read(n)).hexdigest() for n in z.namelist()}
    return result


def main():
    paths={'template':rubric.TEMPLATE,'previous':ROOT/'results/tests/human_native_v1/Human_Review_Synthetic.xlsm',
           'revised':Path(__file__).resolve().parent/'Human_Review_Synthetic.xlsm'}
    data={k:inspect(p) for k,p in paths.items()}
    old,new=data['template']['_parts'],data['revised']['_parts']
    assert all(old[n]==new[n] for n in ('xl/vbaProject.bin','xl/styles.xml','xl/theme/theme1.xml'))
    before,after=(rubric.workbook_source(paths[k]) for k in ('template','revised'))
    # Preserve all original Methodik cells verbatim, not just their meanings.
    assert all(after['Methodik']['cells'].get(a)==v for a,v in before['Methodik']['cells'].items())
    assert all(data['template'][s]['state']==data['revised'][s]['state'] for s in workbook.SHEETS)
    assert all(data['template'][s]['code_name']==data['revised'][s]['code_name'] for s in workbook.SHEETS)
    print(json.dumps({'source_paths':{k:str(v.relative_to(ROOT)) for k,v in paths.items()},
        'source_sha256':{k:rt.digest(v) for k,v in paths.items()},
        'parts_added':sorted(set(new)-set(old)),'parts_removed':sorted(set(old)-set(new)),
        'parts_changed':sorted(n for n in old.keys()&new.keys() if old[n]!=new[n]),
        'original_methodology_cells_verbatim':True,'native_excel_verified':False,'workbooks':data},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
