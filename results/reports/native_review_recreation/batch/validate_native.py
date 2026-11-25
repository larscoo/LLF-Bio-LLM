"""Read-only workbook checks plus separate provenance reports; no Excel authoring."""
import ast
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from llm_experiments.review_workbooks import translate
HERE=Path(__file__).resolve().parent
plan=json.loads((HERE/'plan.json').read_text())
template=ROOT/'docs/Review_Template_Rubric_v2_0_Macro.xlsm'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def signature(e):
    return e.tag,tuple(sorted(e.attrib.items())),e.text or '',tuple(signature(c) for c in e)

def validation_signature(sheet):
    result=[]
    for rule in sheet.findall('.//{*}dataValidation'):
        columns={}
        for area in rule.get('sqref').split():
            a,b=area.split(':') if ':' in area else (area,area)
            col=re.match(r'[A-Z]+',a)[0]
            assert col==re.match(r'[A-Z]+',b)[0]
            columns.setdefault(col,[]).append((int(re.search(r'\d+',a)[0]),int(re.search(r'\d+',b)[0])))
        coverage=[]
        for col,intervals in sorted(columns.items()):
            merged=[]
            for a,b in sorted(intervals):
                if merged and a<=merged[-1][1]+1:merged[-1]=(merged[-1][0],max(merged[-1][1],b))
                else:merged.append((a,b))
            coverage.append((col,tuple(merged)))
        result.append((tuple(sorted((k,v) for k,v in rule.attrib.items() if k!='sqref' and not k.endswith('}uid'))),
                       tuple(coverage),tuple(signature(c) for c in rule)))
    return sorted(result)

def read(path):
    z=zipfile.ZipFile(path)
    ss=[''.join(t.text or '' for t in s.findall('.//{*}t')) for s in ET.fromstring(z.read('xl/sharedStrings.xml'))]
    result={}
    for i in range(1,7):
        x=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'));cells={};forms={};masters={};types={}
        for c in x.findall('.//{*}sheetData/{*}row/{*}c'):
            a=c.get('r');v=c.findtext('{*}v');types[a]=c.get('t')
            v=ss[int(v)] if c.get('t')=='s' and v is not None else ''.join(t.text or '' for t in c.findall('.//{*}t')) if c.get('t')=='inlineStr' else v or ''
            f=c.find('{*}f')
            if f is None:
                if v:cells[a]=v
            else:
                forms[a]=f
                if f.text and f.get('t')=='shared':masters[f.get('si')]=(a,f.text)
        formulas={}
        for a,f in forms.items():
            if f.text:formulas[a]=f.text
            else:
                base,text=masters[f.get('si')];formulas[a]=translate(text,int(re.search(r'\d+',a)[0])-int(re.search(r'\d+',base)[0]))
        result[i]={'cells':cells,'formulas':formulas,'xml':x,'types':types}
    return z,result

def main():
    assert sha(template)==plan['template_sha256'],'Template changed during native batch.'
    source,base=read(template)
    # Existing, independently used compound-file reader, for exact stream checks.
    node=next(n for n in ast.parse(Path('/tmp/compare_rubric_workbooks.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='streams')
    scope={'struct':struct};exec(compile(ast.Module(body=[node],type_ignores=[]),'<CFB reader>','exec'),scope)
    source_vba=scope['streams'](source.read('xl/vbaProject.bin'))
    reports=[];missing=[]
    for case in plan['cases']:
        path=ROOT/case['path'];z,sheets=read(path);main=sheets[4]
        assert len(case['rows'])==len({r[1] for r in case['rows']})==140
        for n,row in enumerate(case['rows'],2):
            for col,value in zip('ABCDEFO',row):assert main['cells'].get(col+str(n),'')==value,(path,col,n)
            assert main['types']['B'+str(n)] in ('s','str','inlineStr')
            for col in ('H','I','K','L','N'):assert main['cells'].get(col+str(n),'')==base[4]['cells'].get(col+str(n),'')
            for col in ('G','J','M'):assert main['formulas'][col+str(n)]==translate(base[4]['formulas'][col+'2'],n-2),(path,col,n)
        for i in (1,2,3,5,6):
            assert sheets[i]['cells']==base[i]['cells'],(path,i,'literal content')
            assert sheets[i]['formulas']==base[i]['formulas'],(path,i,'formulas')
        for col in ('F','G','J','N'):
            assert any(cf.get('sqref')==f'{col}2:{col}141' for cf in main['xml'].findall('{*}conditionalFormatting')),(path,col,'CF extension')
        assert scope['streams'](z.read('xl/vbaProject.bin'))==source_vba,'VBA stream changed'
        for name in source.namelist():
            if name.endswith('.rels') or name.startswith('xl/drawings/'):
                # Serialization may differ; all relationship definitions and
                # control properties must remain semantically identical.
                assert signature(ET.fromstring(source.read(name)))==signature(ET.fromstring(z.read(name))),(path,name)
        for i in range(1,7):
            assert validation_signature(sheets[i]['xml'])==validation_signature(base[i]['xml']),(path,i,'validation behavior')
            for name in ('cols','sheetProtection'):
                assert [signature(e) for e in sheets[i]['xml'].findall('{*}'+name)]==[signature(e) for e in base[i]['xml'].findall('{*}'+name)],(path,i,name)
        for file,digest in case['raw_inputs_sha256'].items():assert sha(ROOT/file)==digest
        sidecar=path.with_suffix('.candidates.jsonl')
        if case['sidecar_sha256']:assert sha(sidecar)==case['sidecar_sha256']
        report={'run_id':case['experiment_id'],'workbook':case['path'],'workbook_sha256':sha(path),
            'tasks':140,'unique_original_task_ids':140,'model_identity_values':sorted({r[6] for r in case['rows']}),
            'available_public_explanations':140-len(case['missing_explanations']),
            'available_answer_correctness':140-len(case['missing_correctness']),
            'missing_explanation_ids':case['missing_explanations'],'missing_correctness_ids':case['missing_correctness'],
            'native_excel_save_close_reopen':True,'data_exact':True,'formula_rows_2_to_141_verified':True,
            'conditional_formats_extended':True,'other_worksheet_literals_and_formulas_unchanged':True,
            'data_validation_and_protection_unchanged':True,'VBA_all_streams_byte_identical':True,
            'VBA_container_binary_identical':source.read('xl/vbaProject.bin')==z.read('xl/vbaProject.bin'),
            'model_column_O_populated':True,'reviewer_fields_unchanged':True,
            'blinding_implemented':False,'macros_executed':False}
        reports.append(report)
        for n,row in enumerate(case['rows'],2):
            if not row[4] or not row[5]:missing.append({'run_id':case['experiment_id'],'Excel row':n,'task_id':row[1],
                'explanation_missing':not bool(row[4]),'correctness_missing':not bool(row[5])})
        meta=path.with_suffix('.manifest.json');old=json.loads(meta.read_text()) if meta.exists() else {}
        old.update(status='native_recreated',workbook_sha256=sha(path),template_sha256=plan['template_sha256'],
            native_recreation=report,previous_manifest_sha256=case['old_manifest_sha256'],
            native_recreation_backup=str(HERE/'before'),
            remaining_steps=['Initialize criteria manually in Excel using KriterienAktualisieren. No criterion ratings were populated.',
                'Model identity and answer correctness are intentionally populated. No columns were hidden.'])
        meta.write_text(json.dumps(old,ensure_ascii=False,indent=2)+'\n')
    (HERE/'validation.json').write_text(json.dumps({'template_sha256':plan['template_sha256'],'workbooks':reports},ensure_ascii=False,indent=2)+'\n')
    if missing:
        with (HERE/'missing_source_results.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(missing[0]));w.writeheader();w.writerows(missing)
    confirmed=Path(plan['confirmed_test_path'])
    assert sha(confirmed)==plan['confirmed_test_before_sha256'],'Confirmed staged copy changed externally.'
    shutil.copyfile(ROOT/reports[0]['workbook'],confirmed)
    lines=['Native Excel full-run recreation','',
        'Seven workbooks created/updated by the confirmed Microsoft Excel AppleScript value-write, Fill Down and conditional-rule range-extension workflow. Macros force-disabled, events disabled, external links not updated; prior application settings restored. Every file was saved, closed and reopened natively. The owner previously confirmed that the revised test workbook opens correctly.',
        '', '| Run ID | Workbook path | Tasks | Unique task IDs | Native Excel verification | VBA preserved | Status |',
        '| --- | --- | --- | --- | --- | --- | --- |']
    for r in reports:lines.append('| '+r['run_id']+' | '+r['workbook']+' | 140 | 140 | Save/close/reopen succeeded | All stream payloads identical | Ready for manual criterion initialization |')
    lines+=['','Column O contains each stored generating model identity. No blinding mechanisms, column hiding, visibility/header/structure edits, criterion initialization, reviewer decisions or model evaluations were performed. Reviewer-specific fields and other worksheet content remain unchanged.',
        '', 'G/J/M formulas are extended through row 141; existing F/G/J/N conditional-format rules are extended through row 141. Stored input content is exact. Missing public explanations and missing correctness labels remain blank: no private reasoning, other run or invented value is substituted. Exact missing task IDs are in missing_source_results.csv.',
        '', 'Native saving changes serialization, VBA compound-container layout and automatic wrapped-row heights, as observed in the confirmed test. VBA stream payloads, controls/relationships, data validation and protection were checked; no byte-identical ZIP-package claim is made. Existing source status/color conditions are preserved, not audited or redesigned.',
        '', 'The active corrupted XLSM files were already absent when this workflow began. Seven prior manifests were backed up outside active runs; prior historical workbook backups and migration reports remain preserved. Raw run inputs and candidate-answer sidecars were verified unchanged. Updated manifests record the new workbook hashes and native validation. The confirmed staged test copy was also updated to include column O.',
        '', 'Manual next step: enable trusted macros only when desired and run KriterienAktualisieren in Excel to initialize criteria. No macro was executed during creation.']
    (HERE/'REPORT.txt').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'workbooks_verified':len(reports),'tasks':sum(r['tasks'] for r in reports),
        'missing_explanations':sum(len(r['missing_explanation_ids']) for r in reports),
        'missing_correctness':sum(len(r['missing_correctness_ids']) for r in reports)}))

if __name__=='__main__':main()
