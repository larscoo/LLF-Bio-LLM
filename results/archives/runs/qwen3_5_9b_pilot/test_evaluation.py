"""Offline recovery and human-annotation integrity checks; no model requests."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import evaluate_pilot as e


class EvaluationTests(unittest.TestCase):
    def specimen(self,raw):
        directory=e.HERE/'thinking_off';cfg=e.read_json(directory/'config.json')
        row=next(r for r in e.read_json(directory/'selected_tasks.json')['tasks'] if r['task_type']=='hamming')
        old=next(r for r in e.records(directory/'responses.jsonl') if r['task_type']=='hamming')
        old=deepcopy(old);old.update(raw_response=raw,status='completed',backend_diagnostics={'finish_reason':None})
        return directory,row,old,cfg

    def classify(self,raw):
        directory,row,old,cfg=self.specimen(raw)
        return e.classify_response(directory,row,old,cfg,2)

    def test_flat_answer_only_preserves_science_but_no_invented_explanation(self):
        r=self.classify('{"distanz":0}')
        self.assertEqual(r['answer_correctness'],'Correct')
        self.assertEqual(r['format_validity'],'Schema violation')
        self.assertTrue(r['json_syntax_valid'])
        self.assertFalse(r['user_facing_explanation'])
        self.assertIn('INCOMPLETE_EXPLANATION',r['error_types'])
        self.assertTrue(r['manual_review_required'])
        self.assertIn('qwen3_5_9b_pilot/thinking_off/selected_tasks.json',r['question_source']['path'])
        self.assertEqual(r['model_size'],'9B')

    def test_flat_answer_with_public_prose_is_invalid_json_but_correct(self):
        raw='{"distanz":0}\n\nThe sequences are identical so every position agrees.'
        r=self.classify(raw)
        self.assertEqual(r['answer_correctness'],'Correct')
        self.assertEqual(r['format_validity'],'Invalid JSON')
        self.assertEqual(r['raw_final_message'],raw)
        self.assertEqual(r['user_facing_explanation'],'The sequences are identical so every position agrees.')
        self.assertNotIn('INCOMPLETE_EXPLANATION',r['error_types'])

    def test_one_enclosing_fence_recovered_without_relabeling_format(self):
        raw='```json\n{"answer":{"distanz":0},"explanation":"The sequences are identical."}\n```'
        r=self.classify(raw)
        self.assertEqual(r['answer_correctness'],'Correct')
        self.assertEqual(r['format_validity'],'Invalid JSON')
        self.assertEqual(r['answer_recovery']['method'],'single_json_code_fence')
        self.assertFalse(r['answer_recovery']['original_output_modified'])

    def test_multiple_candidate_objects_ambiguous(self):
        r=self.classify('{"distanz":0}\n{"distanz":3}')
        self.assertEqual(r['answer_correctness'],'Not assessable')
        self.assertTrue(r['manual_review_required'])

    def test_explicit_scalar_answer_not_replaced_by_explanation_number(self):
        r=self.classify('{"answer":59,"explanation":"The distance is 0."}')
        self.assertEqual(r['observed_final_answer'],{'distanz':59})
        self.assertEqual(r['answer_correctness'],'Incorrect')
        self.assertEqual(r['format_validity'],'Schema violation')
        self.assertEqual(r['answer_recovery']['method'],'explicit_scalar_distance_answer')

    def test_truncation_not_evaluated_from_public_or_private_partial_output(self):
        directory,row,old,cfg=self.specimen('{"distanz":0}\nPartial explanation')
        old.update(status='output_truncated',reasoning_content='The answer is 0.')
        r=e.classify_response(directory,row,old,cfg,2)
        self.assertEqual(r['answer_correctness'],'Not complete')
        self.assertEqual(r['error_types'],['GENERATION_FAILURE'])

    def test_missing_reasoning_metrics_not_imputed_as_zero(self):
        directory,row,old,cfg=self.specimen('{"distanz":0}')
        old['usage']={}
        r=e.classify_response(directory,row,old,cfg,2)
        m=e.metrics(directory,old,r,2)
        self.assertIsNone(m['reported_reasoning_tokens'])
        self.assertIsNone(m['estimated_reasoning_tokens'])
        self.assertIsNone(m['final_answer_tokens'])
        self.assertFalse(m['reasoning_absence_verified'])

    def test_formal_rubric_templates_remain_unassessed(self):
        directory,row,old,cfg=self.specimen('{"distanz":0}\nIdentical strings have zero mismatches.')
        r=e.classify_response(directory,row,old,cfg,2)
        full=next(r for r in e.records(e.ROOT/'datasets/pilot_v3/dataset.jsonl') if r['id']==row['id'])
        assessment=e.rubric_record(full,r,directory)
        self.assertFalse(assessment['human_validated'])
        self.assertIsNone(assessment['label'])
        self.assertTrue(assessment['requires_adjudication'])
        self.assertTrue(all(v['status'] is None for v in assessment['criterion_assessments'].values()))

    def test_all_46_criteria_are_represented_per_configuration(self):
        catalog=e.load_catalog()
        re_count=sum(c['category']=='required_element' for t in catalog['catalogs'].values() for c in t['criteria'])
        vc_count=sum(c['category']=='validity_constraint' for t in catalog['catalogs'].values() for c in t['criteria'])
        self.assertEqual((re_count,vc_count),(21,25))


if __name__=='__main__':unittest.main()
