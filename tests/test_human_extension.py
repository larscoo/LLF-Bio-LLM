"""Synthetic-only native staging and incremental human validation controls."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import human_review as human, human_extension as extension
from llm_experiments import human_acceptance as acceptance, judge_review_runtime as rt
from tests.test_human_review import fixture, complete_submission, edit_cells


class IncrementalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.context=fixture();self.private=self.root/'p10'
        human._generate(self.context,self.root/'initial.xlsm',self.private,10,['none'],{k:'Synthetic Human' for k in rubric.TASKS},key=b'e'*32)

    def grow(self,**kwargs):
        return extension.extend_context(self.context,self.private,[],self.root/'supplement.xlsm',self.root/'p15',approved=True,extension_reason='Synthetic conditional workload approval',**kwargs)

    def test_incremental_only_19_new_responses_preserves_existing_workbook_and_assessments(self):
        completed=self.root/'completed.xlsm';complete_submission(self.private,completed)
        edit_cells(completed,self.root/'with_note.xlsm',{'xl/worksheets/sheet2.xml':{'K2':'Synthetic previously completed note'}})
        human.import_workbook(self.private,self.root/'with_note.xlsm',self.root/'initial_import',finalized=True)
        before={str(p):rt.digest(p) for p in self.root.rglob('*') if p.is_file()}
        report=self.grow();self.assertEqual((report['new_responses'],report['criterion_rows']),(19,127))
        for p,sha in before.items():self.assertEqual(rt.digest(p),sha)
        initial=rt.read_json(self.private/'human_review_mapping.json')['entries']
        new=rt.read_json(self.root/'p15/human_review_mapping.json')['entries']
        self.assertFalse(set(initial)&set(new));self.assertFalse({m['response_key'] for m in initial.values()}&{m['response_key'] for m in new.values()})
        with ZipFile(self.root/'supplement.xlsm') as z:
            data=b'\n'.join(z.read(n) for n in z.namelist())
            for forbidden in (b'SECRET_MODEL',b'candidate_01',b'stratified_validation',b'judge_disagreement',b'10_percent',b'15_percent'):
                self.assertNotIn(forbidden,data)
        self.assertTrue(all(m['sample_membership']=={'10_percent':False,'15_percent':True} for m in new.values()))
        complete_submission(self.root/'p15',self.root/'delta_done.xlsm')
        human.import_workbook(self.root/'p15',self.root/'delta_done.xlsm',self.root/'delta_import',finalized=True)
        with self.assertRaises(ValueError):extension.unblind_chain(self.private,self.root/'initial_import',[(self.root/'p15',self.root/'delta_import')],self.root/'blocked')
        result=extension.unblind_chain(self.private,self.root/'initial_import',[(self.root/'p15',self.root/'delta_import')],self.root/'combined',authorized=True)
        self.assertEqual(result['validation_10_percent.jsonl'],38);self.assertEqual(result['validation_15_percent.jsonl'],57)
        rows=rt.jsonl(self.root/'combined/validation_10_percent.jsonl')
        self.assertTrue(any(c['reviewer_note']=='Synthetic previously completed note' for r in rows for c in r['review']['criterion_evaluations']))
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            extension.unblind_chain(self.private,self.root/'initial_import',[(self.root/'p15',self.root/'delta_import')]*2,self.root/'duplicate',authorized=True)

    def test_duplicate_issuance_and_registered_noop_do_not_request_reassessment(self):
        self.grow()
        with self.assertRaisesRegex(ValueError,'Duplicate extension'):
            extension.extend_context(self.context,self.private,[],self.root/'another.xlsm',self.root/'p_again',approved=True,extension_reason='test')
        report=extension.extend_context(self.context,self.private,[self.root/'p15'],self.root/'none.xlsm',self.root/'none',approved=True,extension_reason='test')
        self.assertEqual(report['new_responses'],0);self.assertFalse((self.root/'none.xlsm').exists())

    def test_no_approval_no_redraw_no_changed_scientific_input_or_identity(self):
        with self.assertRaises(ValueError):extension.extend_context(self.context,self.private,[],self.root/'x.xlsm',self.root/'x')
        for change in ('sample','reference','identity'):
            context=deepcopy(self.context)
            if change=='sample':context['sample']['subsets']['15_percent'].reverse()
            key=next(k for k in context['responses'] if context['responses'][k]['candidate']['task_id'] in context['sample']['subsets']['10_percent'])
            if change=='reference':context['responses'][key]['reference']['reference_evidence']['changed']=True
            if change=='identity':context['responses'][key]['identity']['candidate_model']='reassigned'
            with self.subTest(change=change),self.assertRaises(ValueError):
                extension.extend_context(context,self.private,[],self.root/'x.xlsm',self.root/'x',approved=True,extension_reason='test')
        self.assertFalse((self.root/'x').exists())

    def test_targeted_response_already_in_initial_package_is_not_reissued(self):
        context=fixture();key=next(k for k,v in context['responses'].items() if v['candidate']['task_id'] not in context['sample']['subsets']['10_percent'])
        context['responses'][key]['judges']['judge_a']['criterion_evaluations'][0].update(manual_review=True,manual_review_reasons=['rubric_conflict'])
        root=self.root/'targeted';private=root/'p10'
        human._generate(context,root/'initial.xlsm',private,10,['none'],{k:'Synthetic Human' for k in rubric.TASKS},key=b't'*32)
        result=extension.extend_context(context,private,[],root/'supplement.xlsm',root/'p15',approved=True,extension_reason='test')
        self.assertEqual((result['previous_responses'],result['new_responses']),(39,18))
        self.assertNotIn(key,{m['response_key'] for m in rt.read_json(root/'p15/human_review_mapping.json')['entries'].values()})

    def test_production_entry_retains_six_import_gate(self):
        with patch.object(human,'load_main',side_effect=ValueError('Six trusted imports required')) as gate:
            with self.assertRaisesRegex(ValueError,'Six trusted'):
                extension.extend('synthetic',[],self.private,[],self.root/'x.xlsm',self.root/'x',approved=True,extension_reason='test')
            gate.assert_called_once_with('synthetic',[])


class StagingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.private=self.root/'p'
        human._generate(fixture(),self.root/'issued.xlsm',self.private,10,['none'],{k:'Synthetic Human' for k in rubric.TASKS},key=b's'*32)

    def test_unassessed_is_staged_without_inventing_scores_or_ledger(self):
        report=acceptance.stage(self.private,self.root/'issued.xlsm',self.root/'stage')
        self.assertEqual(report['counts']['unassessed'],38);self.assertEqual(report['entered_ratings'],0)
        self.assertFalse(report['trusted_import']);self.assertFalse((self.private/'import_history').exists())

    def test_complete_synthetic_control_stages_without_changing_source(self):
        path=self.root/'complete.xlsm';complete_submission(self.private,path);before=rt.digest(path)
        report=acceptance.stage(self.private,path,self.root/'stage')
        self.assertEqual(report['counts']['scientifically_complete'],38);self.assertIsNone(report['strict_integrity_error'])
        self.assertEqual(rt.digest(path),before);self.assertFalse(report['finalization_or_unblinding_permitted'])

    def test_vba_change_and_partial_ratings_stay_untrusted(self):
        changed=self.root/'changed.xlsm';edit_cells(self.root/'issued.xlsm',changed,{'xl/worksheets/sheet2.xml':{'G2':'Correct','K2':'Synthetic manual note'}})
        with ZipFile(changed) as z:parts={n:z.read(n) for n in z.namelist()}
        parts['xl/vbaProject.bin']+=b'SYNTHETIC_ONLY'
        with ZipFile(changed,'w') as z:
            for n,v in parts.items():z.writestr(n,v)
        report=acceptance.stage(self.private,changed,self.root/'stage')
        self.assertEqual(report['entered_ratings'],1);self.assertIn('VBA changed',report['strict_integrity_error'])
        rows=rt.jsonl(self.root/'stage/partial_records.jsonl')
        self.assertTrue(any(c['reviewer_note']=='Synthetic manual note' for r in rows for c in r['raw_criterion_records']))
        with self.assertRaisesRegex(ValueError,'VBA changed'):
            human.import_workbook(self.private,changed,self.root/'import',finalized=True)
        self.assertFalse((self.root/'import').exists())


if __name__=='__main__':unittest.main()
