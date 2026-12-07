"""Synthetic-only consolidation, independence, provenance and overwrite guards."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile, ZIP_DEFLATED

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import review_consolidation as c,review_workbooks as native
from llm_experiments import judge_review_runtime as rt,human_ooxml
from tests.test_human_review import fixture


def synthetic_entries():
    context=fixture();entries=[]
    for key,value in context['responses'].items():
        if value['identity']['candidate_alias']!='candidate_01' or value['candidate']['input']['number']!=0:continue
        candidate=value['candidate'];tid=candidate['task_id']
        entry={'alias':'candidate_01','model':'SYNTHETIC_MODEL','response_key':key,
            'task':{'id':tid,'task_type':candidate['task_type'],'question':candidate['question'],'difficulty':{'level':'easy'}},
            'response':{'answer':{'synthetic':True},'answer_correct':True,'explanation':candidate['explanation'],'status':'ok','model':'SYNTHETIC_MODEL'},
            'source':{'source_file':'synthetic/responses.jsonl','response_line':len(entries)+1},
            'eligible':True,'eligibility':{'attempted':True,'final_answer_available':True,'exclusion_reasons':[]},
            'reviews':deepcopy(value['judges']),'review_sources':{'judge_a':'SYNTHETIC_A','judge_b':'SYNTHETIC_B','human':'SYNTHETIC_H'}}
        entry['reviews']['human']=deepcopy(value['judges']['judge_a'])
        entry['human']={'reviewer':'Lars' if candidate['task_type']=='alignment' else 'Luisa','review_id':'HR-SYNTHETIC-'+str(len(entries)),
            'association':{'selection_reasons':[{'kind':'stratified_validation','sample_percent':10}]},'task_reviewer_note':'Synthetic note preserved.\nSecond line.'}
        entries.append(entry)
    return entries


class ConsolidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='consolidate_');cls.root=Path(cls.temp.name)
        cls.entries=synthetic_entries();cls.original=cls.root/'original.xlsm'
        pairs=[(e['task'],e['response']) for e in cls.entries]
        parts,_=native.prepare_parts(rubric.TEMPLATE,pairs)
        # Production inputs are native-saved originals, not unsaved raw
        # template-population drafts. Preserve values while matching that input.
        from tests.test_master_cell_order import native_ordered_fixture_parts
        parts=native_ordered_fixture_parts(parts)
        with ZipFile(cls.original,'x',ZIP_DEFLATED) as z:
            for name,data in parts.items():z.writestr(name,data)
        cls.output=cls.root/'stage.xlsm'
        cls.proof=c.build_workbook(cls.original,cls.output,cls.entries)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_all_categories_canonical_fields_namespaces_macros_formulas_and_controls(self):
        self.assertEqual(len(self.entries),7)
        result=c.validate_workbook(self.output,self.original,self.entries)
        self.assertEqual(result['criterion_assessments'],{'judge_a':46,'judge_b':46,'human':46})
        self.assertTrue(result['canonical_scientific_fields_exact'])
        self.assertTrue(result['protected_imported_assessments'])
        self.assertTrue(result['VBA_binary_unchanged'])
        self.assertFalse(result['native_excel_recalculation_verified'])
        self.assertFalse(result['scientific_metrics_calculated'])

    def test_scientific_edit_and_confirmed_label_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix='bad_consolidation_') as tmp:
            for part,address,value in [('sheet2.xml','G2','Incorrect'),('sheet4.xml','N2','correct')]:
                bad=Path(tmp)/(part+'.xlsm')
                human_ooxml.edit_cells(self.output,bad,{'xl/worksheets/'+part:{address:value}})
                with self.subTest(address=address),self.assertRaises(ValueError):
                    c.validate_workbook(bad,self.original,self.entries)

    def test_excluded_unselected_and_unresolved_are_distinct_without_fabricated_labels(self):
        e=deepcopy(self.entries[0]);e['reviews'].pop('human');e.pop('human')
        self.assertEqual(c.response_record(e)['reviews']['human']['state'],'not_selected')
        e['eligible']=False;e['reviews']={}
        r=c.response_record(e)
        self.assertEqual(r['reviews']['judge_a']['state'],'excluded')
        self.assertIsNone(r['reviews']['judge_a']['label'])
        self.assertIsNone(r['binary_judge_agreement'])
        e=deepcopy(self.entries[0]);item=e['reviews']['human']['criterion_evaluations'][0]
        item['status']=None;item['task_level_applicable']=None
        h=c.response_record(e)['reviews']['human']
        self.assertEqual(h['state'],'reviewed_unresolved');self.assertIsNone(h['label'])

    def test_lossless_exports_and_representative_population_separation(self):
        with tempfile.TemporaryDirectory(prefix='analysis_controls_') as tmp:
            entries=deepcopy(self.entries)
            entries[0]['human']['association']['selection_reasons']=[{'kind':'ordinal_disagreement'}]
            destination=Path(tmp)/'export'
            result=c.export_analysis(entries,destination)
            self.assertEqual(result['reviews'],21)
            self.assertEqual(result['criterion_assessments'],138)
            self.assertEqual(len(rt.jsonl(destination/'validation_10.jsonl')),6)
            self.assertEqual(len(rt.jsonl(destination/'targeted.jsonl')),1)
            self.assertTrue(all(r['confirmed_explanation_classification'] is None for r in rt.jsonl(destination/'responses.jsonl')))
            raw=rt.jsonl(destination/'reviews.jsonl')[0]['review']
            self.assertEqual(raw,entries[0]['reviews']['judge_a'])

    def test_three_master_publication_repeat_and_subsequent_decisions_are_preserved(self):
        with tempfile.TemporaryDirectory(prefix='publish_controls_') as tmp:
            root=Path(tmp);records=[]
            for n in range(3):
                original=root/f'm{n}.xlsm';backup=root/f'b{n}.xlsm';stage=root/f's{n}.xlsm'
                original.write_bytes(self.original.read_bytes());backup.write_bytes(original.read_bytes());stage.write_bytes(self.output.read_bytes())
                records.append({'path':original.name,'backup':backup.name,'stage':stage.name,'original_sha256':rt.digest(original),'published_sha256':rt.digest(stage)})
            registry=root/c.REGISTRY;registry.parent.mkdir(parents=True)
            result=c.publish(root,records,registry,researcher_authorized=True)
            self.assertEqual(result['status'],'published')
            metadata={'master_workbook':'m0.xlsm','master_workbook_sha256':rt.digest(root/'b0.xlsm')}
            self.assertEqual(c.original_master(root,metadata),root/'b0.xlsm')
            self.assertTrue(c.verify_publication(root)['read_only'])
            self.assertEqual(c.publish(root,records,registry,researcher_authorized=True)['status'],'verified_existing_read_only')
            (root/'m0.xlsm').write_bytes(b'Synthetic subsequent researcher decision')
            with self.assertRaisesRegex(ValueError,'preserved'):c.publish(root,records,registry,researcher_authorized=True)
            self.assertEqual((root/'m0.xlsm').read_bytes(),b'Synthetic subsequent researcher decision')
            with self.assertRaises(ValueError):c.original_master(root,metadata)
            with self.assertRaises(ValueError):c.verify_publication(root)


if __name__=='__main__':unittest.main()
