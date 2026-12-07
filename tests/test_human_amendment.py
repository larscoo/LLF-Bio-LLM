"""Human-only documentation amendment; all fixtures are synthetic."""
from copy import deepcopy
import inspect
from pathlib import Path
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from llm_experiments import human_amendment as amended, human_contract
from llm_experiments import human_native as native, human_synthetic as synthetic
from llm_experiments import human_review as human, human_notes, human_normalize
from llm_experiments import judge_review_runtime as rt
from llm_experiments.human_ooxml import edit_cells
from dataset_pipeline import rubric_v20
from tests.test_human_native import repack, serialize


class HumanAmendmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='human_amend_')
        cls.base = Path(cls.tmp.name)/'fixture'
        synthetic.prepare(cls.base)
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='amend_case_')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.private = self.root/'private'
        shutil.copytree(self.base/'synthetic_private', self.private)
        self.complete = self.base/'programmatic_complete.xlsm'
        authority = self.root/'authority.txt'
        authority.write_text('Synthetic researcher authorization: criterion H/I optional for all statuses.')
        amended.register(self.private, authority, authorized=True)

    def test_human_validator_differs_from_judges_only_in_two_documentation_checks(self):
        expected = inspect.getsource(rt.validate_review).replace(
            'text(item[key], key, key == "justification")','text(item[key], key, False)').replace(
            'quote_check(item["evidence_quote"], item["status"] == "Incorrect")','quote_check(item["evidence_quote"], False)')
        self.assertEqual(inspect.getsource(human_contract.validate_review), expected)
        schema = human_contract.output_schema(rubric_v20.load_catalog())
        self.assertEqual(schema, rt.read_json(human.ROOT/'llm_experiments/schemas/human_review_documentation.v1_1.json'))
        judge = rt.output_schema(rubric_v20.load_catalog())
        for v in judge['properties']['criterion_evaluations']['items']['oneOf']:
            self.assertEqual(v['properties']['justification']['minLength'], 1)
        for v in schema['properties']['criterion_evaluations']['items']['oneOf']:
            self.assertEqual(v['properties']['justification'], {'type':'string'})

    def empty_documentation(self):
        meta = rt.read_json(self.private/'human_review_manifest.json')['assignments']['primary']
        edits = {c+str(n):'' for loc in meta['locations'].values() for n in range(loc['criterion_first'],loc['criterion_last']+1) for c in 'HI'}
        result = self.root/'optional.xlsm'
        edit_cells(self.complete,result,{'xl/worksheets/sheet2.xml':edits})
        return result

    def test_empty_h_i_including_incorrect_import_and_exports_preserve_empty_and_notes(self):
        path = self.empty_documentation()
        report = amended.import_workbook(self.private,path,self.root/'import',finalized=True)
        self.assertEqual((report['valid_reviews'],report['complete_reviews'],report['invalid_reviews']),(14,14,0))
        records = rt.jsonl(self.root/'import/human_reviews.jsonl')
        criteria = [c for r in records for c in r['review']['criterion_evaluations']]
        self.assertEqual(len(criteria),92)
        self.assertTrue(any(c['status']=='Incorrect' for c in criteria))
        self.assertTrue(all(c['justification']==c['evidence_quote']=='' for c in criteria))
        self.assertTrue(any(c['reviewer_note'] for c in criteria))
        self.assertTrue(any(r['review']['additional_scientific_errors'] for r in records))
        before = {p.name:rt.digest(p) for p in (self.private/'import_history').iterdir()}
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            amended.import_workbook(self.private,path,self.root/'duplicate',finalized=True)
        self.assertEqual(before,{p.name:rt.digest(p) for p in (self.private/'import_history').iterdir()})
        with self.assertRaisesRegex(ValueError,'authorization'):
            human.unblind(self.private,self.root/'import',self.root/'no_unblind')
        human.unblind(self.private,self.root/'import',self.root/'unblinded',authorized=True)
        rows = rt.read_json(self.root/'unblinded/worksheet_rows.json')['rows']
        self.assertTrue(all(row[7]==row[8]=='' for row in rows))
        # The original judge path remains strict on the same actual record.
        r = records[0]; pub = rt.read_json(self.private/'scientific_inputs.json')['primary'][r['review_id']]
        candidate,reference = deepcopy(pub['candidate']),deepcopy(pub['reference'])
        candidate['task_id']=reference['task_id']=r['review_id']
        with self.assertRaises(ValueError):
            rt.validate_review(r['review'],candidate,reference,rubric_v20.load_catalog())

    def test_legacy_and_amended_semantic_duplicates_share_ledger(self):
        native.import_workbook(self.private,self.complete,self.root/'legacy',finalized=True)
        before = {p.name:rt.digest(p) for p in (self.private/'import_history').iterdir()}
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            amended.import_workbook(self.private,self.complete,self.root/'again',finalized=True)
        self.assertEqual(before,{p.name:rt.digest(p) for p in (self.private/'import_history').iterdir()})

    def test_optional_text_does_not_relax_quote_status_applicability_checked_or_errors(self):
        _,_,records,_,_,_ = amended.assess(self.private,self.complete)
        catalog = rubric_v20.load_catalog()
        r = records[0]; pub = rt.read_json(self.private/'scientific_inputs.json')['primary'][r['review_id']]
        candidate,reference = deepcopy(pub['candidate']),deepcopy(pub['reference'])
        candidate['task_id']=reference['task_id']=r['review_id']
        def check(review):
            return human_contract.validate_review(review,candidate,reference,catalog)
        for field,value in (('evidence_quote','not a literal candidate quote'),('checked','nein'),('status','illegal'),('justification',None)):
            review=deepcopy(r['review']);review['criterion_evaluations'][0][field]=value
            with self.subTest(field=field), self.assertRaises(ValueError):check(review)
        review=deepcopy(r['review'])
        review['additional_scientific_errors']=[{'description':'error','evidence_quote':'','independent_verification':'check','manual_review':True}]
        with self.assertRaises(ValueError):check(review)
        for kind, features in [('motivsuche',{'overlapping_occurrences':False}),('translation',{'has_stop':False,'incomplete_codon_relevant':False})]:
            apps=rubric_v20.applicability(kind,features)
            cid='VC-M3' if kind=='motivsuche' else 'RE-TR3'
            self.assertFalse(apps[cid])
            fields=human_notes.criterion_fields('Correct','ja','',cid[:2],False)
            self.assertFalse(fields['task_level_applicable'])
        # A task-applicable VC may be NA for absent claims; an applicable RE may not.
        review=deepcopy(r['review'])
        item=next(c for c in review['criterion_evaluations'] if c['dimension']=='VC' and reference['task_applicability'][c['criterion_id']])
        item.update(status='Not applicable',vc_claim_applicability='absent')
        self.assertTrue(check(review)['complete'])
        item['task_level_applicable']=False
        with self.assertRaisesRegex(ValueError,'frozen'):check(review)

    def test_partial_and_invalid_finalization_never_create_ledger(self):
        path=self.root/'partial.xlsm';synthetic.complete(self.base,path,unresolved=True)
        report=amended.stage(self.private,path,self.root/'staged')
        self.assertEqual(report['incomplete_reviews'],1)
        with self.assertRaisesRegex(ValueError,'Complete valid'):
            amended.import_workbook(self.private,path,self.root/'bad',finalized=True)
        self.assertFalse((self.private/'import_history').exists())

    def test_authority_and_implementation_are_hash_bound(self):
        (self.private/'human_contract_authority.v1_1.txt').write_text('changed')
        with self.assertRaisesRegex(ValueError,'authority changed'):
            amended.assess(self.private,self.complete)

    def test_normalization_preserves_all_entered_values_and_rejects_immutable_changes(self):
        path=self.empty_documentation();target=self.root/'normalized.xlsm'
        before=rt.digest(path)
        proof=human_normalize.normalize(self.private,path,target,authorized=True)
        self.assertEqual(proof['criterion_rows_preserved'],92)
        self.assertEqual(rt.digest(path),before)
        self.assertEqual(amended.assess(self.private,target)[4]['complete_reviews'],14)
        with ZipFile(target) as z, ZipFile(self.private/'primary.xlsm') as original:
            self.assertEqual(z.read('xl/vbaProject.bin'),original.read('xl/vbaProject.bin'))
        changed=self.root/'changed.xlsm'
        edit_cells(path,changed,{'xl/worksheets/sheet4.xml':{'D2':'changed question'}})
        with self.assertRaisesRegex(ValueError,'Immutable'):
            human_normalize.normalize(self.private,changed,self.root/'blocked.xlsm',authorized=True)

    def test_normalization_restores_wrong_dropdown_and_visibility_but_rejects_macro_name(self):
        with ZipFile(self.complete) as z:
            criteria=ET.fromstring(z.read('xl/worksheets/sheet2.xml'))
            book=ET.fromstring(z.read('xl/workbook.xml'))
        values=native.workbook.worksheet_cells(self.complete)['Kriterienbewertung A']['cells']
        vc_row=next(n for n in range(2,94) if values.get('D'+str(n))=='VC')
        rules=criteria.find('{*}dataValidations')
        # A conflicting RE dropdown on one VC cell is a structural error, not
        # an invalid Correct/Incorrect/NA rating already entered in that cell.
        wrong=deepcopy(rules[0]);wrong.set('sqref','G'+str(vc_row));rules.append(wrong)
        next(s for s in book.find('{*}sheets') if s.get('name')=='_Kriterien_Vorlage').set('state','hidden')
        changed=self.root/'controls.xlsm'
        repack(self.complete,changed,{'xl/worksheets/sheet2.xml':serialize(criteria,self.complete,'xl/worksheets/sheet2.xml'),
                                    'xl/workbook.xml':serialize(book,self.complete,'xl/workbook.xml')})
        with self.assertRaises(ValueError):amended.assess(self.private,changed)
        restored=self.root/'restored.xlsm'
        human_normalize.normalize(self.private,changed,restored,authorized=True)
        self.assertEqual(amended.assess(self.private,restored)[4]['complete_reviews'],14)
        names=book.find('{*}definedNames')
        if names is None:names=ET.SubElement(book,native.workbook.tag('definedNames'))
        ET.SubElement(names,native.workbook.tag('definedName'),{'name':'Auto_Open'}).text='unauthorized'
        changed2=self.root/'macro.xlsm'
        repack(changed,changed2,{'xl/workbook.xml':serialize(book,self.complete,'xl/workbook.xml')})
        with self.assertRaisesRegex(ValueError,'named range'):
            human_normalize.normalize(self.private,changed2,self.root/'rejected.xlsm',authorized=True)


if __name__=='__main__':unittest.main()
