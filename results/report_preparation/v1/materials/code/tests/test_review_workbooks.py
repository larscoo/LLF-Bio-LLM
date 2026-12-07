"""Macro-preserving review copies, exact source joins and read-only reruns."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import review_workbooks as workbooks

ROOT = Path(__file__).resolve().parents[1]


class ReviewWorkbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ROOT/'results/runs/gpt-oss-120b/smoke'
        tasks = json.loads((source/'selected_tasks.json').read_text())['tasks']
        responses = {r['task_id']:r for r in workbooks.records(source/'responses.jsonl')}
        cls.pairs = [(deepcopy(t),deepcopy(responses[t['id']])) for t in tasks]

    def write_parts(self, path, pairs):
        parts,count = workbooks.prepare_parts(rubric.TEMPLATE, pairs)
        with zipfile.ZipFile(rubric.TEMPLATE) as source, zipfile.ZipFile(path,'w') as target:
            for info in source.infolist(): target.writestr(info,parts[info.filename])
        return parts,count

    def test_verbatim_inputs_formula_like_text_and_unscored_criteria(self):
        pairs = deepcopy(self.pairs)
        pairs[0][0]['question'] = '=A1\nQuestion with "quotes", tabs\tand exact Unicode ′→.'
        pairs[0][1]['explanation'] = 'First line\nSecond line with "quotes", whitespace  and =SUM(A1:A2).'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'review.xlsm'
            with patch.object(subprocess,'run',side_effect=AssertionError('No macro/application calls')):
                self.write_parts(path,pairs)
                result=workbooks.validate_workbook(path,rubric.TEMPLATE,pairs)
            self.assertEqual(result['task_response_pairs'],7)
            self.assertEqual(result['criterion_rows_per_reviewer'],46)
            self.assertFalse(result['VBA_executed'])
            actual=rubric.workbook_source(path)
            cells=actual['Aufgaben & Antworten']['cells']
            self.assertEqual(cells['D2'],pairs[0][0]['question'])
            self.assertEqual(cells['E2'],pairs[0][1]['explanation'])
            self.assertNotIn('D2',actual['Aufgaben & Antworten']['formulas'])
            for sheet in ('Kriterienbewertung A','Kriterienbewertung B'):
                self.assertFalse(any(v for k,v in actual[sheet]['cells'].items() if ''.join(c for c in k if c.isalpha()) in ('G','H','I','J','K') and int(''.join(c for c in k if c.isdigit()))!=1))
            self.assertEqual(cells['F2'],workbooks.task_inputs(*pairs[0])['F'])

    def test_extended_rows_have_matching_addresses_and_translated_formulas(self):
        pairs=deepcopy(self.pairs)
        for task,response in deepcopy(self.pairs):
            task['id']+='-second';response['task_id']=task['id'];pairs.append((task,response))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'extended.xlsm';parts,count=self.write_parts(path,pairs)
            workbooks.validate_workbook(path,rubric.TEMPLATE,pairs)
            source=rubric.workbook_source(rubric.TEMPLATE)
            actual=rubric.workbook_source(path)
            for address in ('G9','J9','M9','G15','J15','M15'):
                col=address[0];n=int(address[1:])
                self.assertEqual(actual['Aufgaben & Antworten']['formulas'][address]['text'],
                    workbooks.translate(source['Aufgaben & Antworten']['formulas'][col+'2']['text'],n-2))
            main=ET.fromstring(parts['xl/worksheets/sheet4.xml'])
            for row in main.find(workbooks.tag('sheetData')):
                for cell in row:self.assertEqual(int(''.join(c for c in cell.get('r') if c.isdigit())),int(row.get('r')))
            self.assertEqual(count,92)
            self.assertEqual(actual['Aufgaben & Antworten']['cells']['B15'],pairs[-1][0]['id'])

    def test_original_vba_hidden_sheet_styles_and_other_parts_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'review.xlsm';self.write_parts(path,self.pairs)
            with zipfile.ZipFile(rubric.TEMPLATE) as before,zipfile.ZipFile(path) as after:
                self.assertEqual(set(before.namelist()),set(after.namelist()))
                allowed={'xl/workbook.xml',*[f'xl/worksheets/sheet{i}.xml' for i in (1,2,3,4)]}
                for name in set(before.namelist())-allowed:self.assertEqual(before.read(name),after.read(name),name)
                self.assertEqual(before.read('xl/vbaProject.bin'),after.read('xl/vbaProject.bin'))
                self.assertEqual(before.read('xl/worksheets/sheet6.xml'),after.read('xl/worksheets/sheet6.xml'))
            actual=rubric.workbook_source(path)
            self.assertEqual(actual['_Kriterien_Vorlage']['state'],rubric.workbook_source(rubric.TEMPLATE)['_Kriterien_Vorlage']['state'])
            # Source visibility is authoritative; synchronization must not
            # silently hide a criterion sheet the owner made visible.
            self.assertEqual(actual['Aufgaben & Antworten']['validations'],rubric.workbook_source(rubric.TEMPLATE)['Aufgaben & Antworten']['validations'])

    def test_criterion_validations_and_cf_references_follow_repeated_tasks(self):
        pairs=deepcopy(self.pairs)
        for task,response in deepcopy(self.pairs):
            task['id']+='-repeat';response['task_id']=task['id'];pairs.append((task,response))
        parts,_=workbooks.prepare_parts(rubric.TEMPLATE,pairs)
        hidden=ET.fromstring(parts['xl/worksheets/sheet6.xml'])
        # Compare every target cell's conditional formulas after resolving the
        # actual sqref anchor, rather than comparing internal style/priority IDs.
        def matching(xml,target_row):
            matches=[]
            for cf in xml.findall(workbooks.tag('conditionalFormatting')):
                areas=cf.get('sqref').split();anchor=int(''.join(c for c in areas[0].split(':')[0] if c.isdigit()))
                hit=False
                for area in areas:
                    bounds=area.split(':');a=int(''.join(c for c in bounds[0] if c.isdigit()));b=int(''.join(c for c in bounds[-1] if c.isdigit()))
                    if a<=target_row<=b:hit=True
                if hit:
                    for rule in cf:
                        matches.append((rule.get('type'),rule.get('dxfId'),tuple(workbooks.translate(f.text,target_row-anchor) for f in rule.findall(workbooks.tag('formula')))))
            return sorted(matches)
        hidden_cells=rubric.workbook_source(rubric.TEMPLATE)['_Kriterien_Vorlage']['cells']
        source_row={hidden_cells['C'+str(n)]:n for n in range(2,48)}
        expected_re=[];expected_vc=[];n=2
        target=ET.fromstring(parts['xl/worksheets/sheet2.xml'])
        for task,response in pairs:
            for criterion in rubric.task_criteria(task['task_type']):
                src=source_row[criterion['id']]
                expected=[(kind,dxf,tuple(workbooks.translate(f,n-src) for f in formulas)) for kind,dxf,formulas in matching(hidden,src)]
                self.assertEqual(matching(target,n),sorted(expected),(criterion['id'],n))
                (expected_re if criterion['dimension']=='RE' else expected_vc).append('G'+str(n));n+=1
        dv=target.find(workbooks.tag('dataValidations'))
        re_validation=next(v for v in dv if 'Missing' in (v.findtext(workbooks.tag('formula1')) or ''))
        vc_validation=next(v for v in dv if v.findtext(workbooks.tag('formula1'))=='"Correct,Incorrect,Not applicable"')
        self.assertEqual(re_validation.get('sqref').split(),expected_re)
        self.assertEqual(vc_validation.get('sqref').split(),expected_vc)

    def fixture_run(self,root):
        directory=root/'results/runs/fixture/full';directory.mkdir(parents=True)
        pairs=deepcopy(self.pairs)
        (directory/'selected_tasks.json').write_text(json.dumps({'tasks':[t for t,r in pairs]}))
        (directory/'responses.jsonl').write_text(''.join(json.dumps(r)+'\n' for t,r in pairs))
        for name in ('config.json','summary.json'):(directory/name).write_text('{}')
        experiment={'experiment_id':'fixture/full','directory':'results/runs/fixture/full','source_runs':['results/runs/fixture/full'],'selected':7,'recorded':7}
        return experiment,pairs

    def test_idempotency_preserves_existing_reviewer_work_and_sidecar_answers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);experiment,pairs=self.fixture_run(root)
            first=workbooks.generate(experiment,root)
            output=root/first['path'];before=output.read_bytes()
            sidecar=workbooks.records(root/first['candidate_sidecar'])
            self.assertEqual([r['answer'] for r in sidecar],[r['answer'] for t,r in pairs])
            self.assertEqual([r['explanation'] for r in sidecar],[r['explanation'] for t,r in pairs])
            self.assertEqual(workbooks.generate(experiment,root)['status'],'verified_existing')
            self.assertEqual(output.read_bytes(),before)
            # A changed reviewer worksheet must never be overwritten.
            with zipfile.ZipFile(output) as z:parts={name:z.read(name) for name in z.namelist()}
            x=ET.fromstring(parts['xl/worksheets/sheet2.xml']);row=x.find(workbooks.tag('sheetData'))[1]
            cell=row.find(f"{workbooks.tag('c')}[@r='G2']")
            if cell is None:cell=ET.SubElement(row,workbooks.tag('c'),{'r':'G2'})
            workbooks.set_text(cell,'Correct')
            parts['xl/worksheets/sheet2.xml']=ET.tostring(x)
            with zipfile.ZipFile(output,'w') as z:
                for name,body in parts.items():z.writestr(name,body)
            reviewed=output.read_bytes()
            self.assertEqual(workbooks.generate(experiment,root)['status'],'existing_reviewer_work_preserved')
            self.assertEqual(output.read_bytes(),reviewed)

    def test_unmanaged_existing_copy_and_inconsistent_inputs_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);experiment,pairs=self.fixture_run(root)
            first=workbooks.generate(experiment,root);output=root/first['path'];before=output.read_bytes()
            output.with_suffix('.manifest.json').unlink()
            self.assertEqual(workbooks.generate(experiment,root)['status'],'existing_preserved_unmanaged')
            self.assertEqual(output.read_bytes(),before)
            response_path=root/experiment['directory']/'responses.jsonl'
            values=workbooks.records(response_path);values.pop();response_path.write_text(''.join(json.dumps(r)+'\n' for r in values))
            with self.assertRaises(ValueError):workbooks.generate(experiment,root)
            self.assertEqual(output.read_bytes(),before)

    def test_discovery_uses_catalogue_scope_completion_not_directory_names(self):
        def item(ident,scope='full',complete=True,selected=140):
            return {'id':ident,'scope':scope,'complete':complete,'stats':{'selected':selected,'recorded':selected},'runs':['results/runs/'+ident]}
        index={'experiments':[item('looks-like-smoke'),item('named-full','smoke'),item('partial',complete=False),item('short',selected=7),
            {'id':'archived','scope':'full','complete':True,'stats':{'selected':140,'recorded':140},'runs':['results/archives/runs/archive']}]}
        fake=types.ModuleType('build_results');fake.catalogue=lambda root:index
        with patch.dict('sys.modules',{'build_results':fake}):included,excluded=workbooks.discover(ROOT)
        self.assertEqual([r['experiment_id'] for r in included],['looks-like-smoke'])
        self.assertEqual({r['experiment_id'] for r in excluded},{'named-full','partial','short'})

    def test_translation_preserves_absolute_rows_and_excel_string_literals(self):
        formula='IF(A2="A2",$B2+C$2+$D$2,COUNTIF(\'Kriterienbewertung A\'!$A:$A,A2))'
        self.assertEqual(workbooks.translate(formula,10),'IF(A12="A2",$B12+C$2+$D$2,COUNTIF(\'Kriterienbewertung A\'!$A:$A,A12))')


if __name__=='__main__':unittest.main()
