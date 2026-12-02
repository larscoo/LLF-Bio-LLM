"""Synthetic-only final issuance, blinding, allocation and collaboration checks."""
from copy import deepcopy
from pathlib import Path
import json
import shutil
import tempfile
import unittest
from zipfile import ZipFile, ZIP_DEFLATED

from llm_experiments import human_issue as issue, human_allocation as allocation
from llm_experiments import human_collaboration as collab, human_vba_scan as vba
from llm_experiments import human_review as human, human_native as native
from llm_experiments import human_workbook as workbook, human_ooxml as xml, judge_review_runtime as rt
from tests.test_human_review import fixture


class AllocationTests(unittest.TestCase):
    def test_exhaustive_allocation_and_standalone_alignment_tradeoff(self):
        a=allocation.optimize()
        self.assertEqual(a['feasible_labelled_allocations'],1806)
        self.assertEqual(a['unlabelled_partitions'],301)
        self.assertEqual(a['equally_optimal_labelled_allocations'],6)
        self.assertEqual(a['selected_objective'][0],100)
        self.assertEqual(a['best_alignment_combined']['objective'][0],132)
        self.assertTrue(a['alignment_standalone'])
        self.assertEqual(a['workloads']['Luisa']['initial'],{'responses':25,'criterion_rows':156})
        self.assertEqual(a['workloads']['Fabian']['initial'],{'responses':23,'criterion_rows':143})
        self.assertEqual(a['workloads']['Lars']['initial'],{'responses':27,'criterion_rows':243})
        self.assertEqual(sum(w['incremental']['responses'] for w in a['workloads'].values()),16)
        self.assertEqual(sum(w['incremental']['criterion_rows'] for w in a['workloads'].values()),103)
        self.assertFalse(a['extension_activated'])

    def test_native_acceptance_and_explicit_delegated_decisions_required(self):
        spec,names=issue.decisions();issue.acceptance_gate()
        self.assertEqual(names,allocation.optimize()['assignments'])
        with tempfile.TemporaryDirectory(prefix='decisions_') as tmp:
            for field,value in [('initial_sample_percent',15),('production_generation_authorized',False),
                                ('secondary_overlap_enabled',True),('simultaneous_editing_release_authorized',True)]:
                d=deepcopy(spec);d[field]=value;p=Path(tmp)/(field+'.json');rt.write_json(p,d)
                with self.subTest(field=field),self.assertRaises(ValueError):issue.decisions(p)
            bad=Path(tmp)/'acceptance.json';d=rt.read_json(issue.ACCEPTANCE);d['status']='pending';rt.write_json(bad,d)
            with self.assertRaises(ValueError):issue.acceptance_gate(bad)


class IssuanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='issue_fixture_');cls.root=Path(cls.temp.name)
        ctx=fixture();ctx['responses']={k:v for k,v in ctx['responses'].items() if v['candidate']['input']['number']==0 and v['identity']['candidate_alias'] in ('candidate_01','candidate_02')}
        ids=list(dict.fromkeys(p['candidate']['task_id'] for p in ctx['responses'].values()))
        ctx['sample']={'subsets':{'10_percent':ids,'15_percent':ids}}
        names=allocation.optimize()['assignments']
        cls.private=cls.root/'private';cls.draft=cls.root/'Draft.xlsm';cls.clean=cls.root/'Final.xlsm'
        human._generate(ctx,cls.draft,cls.private,10,['none'],names,key=bytes(range(32)),main=False)
        issue.finalize_draft(cls.draft,cls.clean);issue.rebind_fresh_draft(cls.private,cls.clean);native.register(cls.private)
        cls.reference=cls.root/'Draft_References.html'
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_blank_synthetic_projection_and_scientific_method_preservation(self):
        result=issue.audit_public(self.clean,self.reference,self.private,expected_responses=14,expected_criteria=92)
        self.assertTrue(result['scientific_fields_blank'])
        self.assertEqual(result['compressed_vba_source_blinding']['modules_inspected'],8)
        old=workbook.worksheet_cells(self.draft)['Methodik']['cells'];new=workbook.worksheet_cells(self.clean)['Methodik']['cells']
        for k,v in old.items():
            if k not in issue.CONTEXT_EDITS:self.assertEqual(v,new[k])
        self.assertNotIn('Run-2',new['B2'])
        self.assertEqual(new['B24'],'')
        with self.assertRaises(ValueError):issue.rebind_fresh_draft(self.private,self.clean)

    def test_scientific_prefill_and_reviewer_tampering_rejected(self):
        with tempfile.TemporaryDirectory(prefix='issue_changes_') as tmp:
            for column,value in [('G','Correct'),('H','Prefilled justification')]:
                changed=Path(tmp)/(column+'.xlsm');xml.edit_cells(self.clean,changed,{'xl/worksheets/sheet2.xml':{column+'2':value}})
                with self.assertRaisesRegex(ValueError,'prefilled'):
                    issue.audit_public(changed,self.reference,self.private,expected_responses=14,expected_criteria=92)
            changed=Path(tmp)/'reviewer.xlsm';xml.edit_cells(self.clean,changed,{'xl/worksheets/sheet4.xml':{'H2':'Other reviewer'}})
            with self.assertRaisesRegex(ValueError,'Immutable'):
                issue.audit_public(changed,self.reference,self.private,expected_responses=14,expected_criteria=92)

    def test_hidden_metadata_leak_and_reference_mismatch_rejected(self):
        with tempfile.TemporaryDirectory(prefix='issue_leak_') as tmp:
            changed=Path(tmp)/'metadata.xlsm'
            with ZipFile(self.clean) as src,ZipFile(changed,'x',ZIP_DEFLATED) as dst:
                for n in src.namelist():
                    b=src.read(n)
                    if n=='docProps/core.xml':b=b.replace(b'/>',b'><cp:keywords>candidate_01</cp:keywords></cp:coreProperties>')
                    dst.writestr(n,b)
            with self.assertRaisesRegex(ValueError,'Prohibited'):
                issue.audit_public(changed,self.reference,self.private,expected_responses=14,expected_criteria=92)
            ref=Path(tmp)/'bad.html';ref.write_text(self.reference.read_text()+'<p>changed scientific reference</p>')
            with self.assertRaisesRegex(ValueError,'Reference companion'):
                issue.audit_public(self.clean,ref,self.private,expected_responses=14,expected_criteria=92)

    def test_compressed_vba_sources_inspected_without_executing_macros(self):
        with ZipFile(self.clean) as z:binary=z.read('xl/vbaProject.bin')
        source=vba.sources(binary);self.assertEqual(len(source),8)
        self.assertIn(b'KriterienAktualisieren',source['VBA/KriterienSync'])
        with self.assertRaisesRegex(ValueError,'Prohibited'):
            vba.scan(binary,['KriterienAktualisieren'])
        with self.assertRaises(ValueError):vba.decompress(b'bad')


class CollaborationTests(unittest.TestCase):
    def test_three_distinct_named_edits_and_notes_without_cloud_claim(self):
        with tempfile.TemporaryDirectory(prefix='collab_fixture_') as tmp:
            base=Path(tmp)/'package';plan=collab.prepare(base,allocation.optimize()['assignments'])
            self.assertEqual({t['reviewer'] for t in plan['manual_targets']},{'Luisa','Fabian','Lars'})
            self.assertFalse(plan['native_coauthoring_verified'])
            done=Path(tmp)/'complete.xlsm';collab.complete_control(base,done)
            proof=collab.verify_download(base,done)
            self.assertEqual(proof['unchanged_programmatic_criteria'],89)
            self.assertEqual(proof['distinct_named_manual_entries'],3)
            self.assertFalse(proof['production_release_authorized'])
            self.assertFalse((base/'synthetic_private/import_history').exists())
            missing=Path(tmp)/'missing_note.xlsm';row=plan['manual_targets'][0]['criterion_row']
            xml.edit_cells(done,missing,{'xl/worksheets/sheet2.xml':{'K'+str(row):''}})
            with self.assertRaisesRegex(ValueError,'note missing'):collab.verify_download(base,missing)
            with self.assertRaises(FileExistsError):collab.prepare(base,allocation.optimize()['assignments'])


if __name__=='__main__':unittest.main()
