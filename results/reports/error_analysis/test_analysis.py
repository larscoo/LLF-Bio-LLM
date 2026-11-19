"""Offline-only tests; every deliverable remains inside the analysis directory."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


def specimen(kind='phylo_distanz',raw=None):
    attempt=next(x for x in a.inventory() if x['run']=='qwen3_14b_screening_no_thinking' and x['row']['task_type']==kind)
    attempt=deepcopy(attempt)
    if raw is not None:
        attempt['record'].update(raw_response=raw,status='completed',backend_diagnostics={'finish_reason':'stop'})
    return attempt


class ArithmeticRecoveryTests(unittest.TestCase):
    def test_exact_bounded_arithmetic_no_eval(self):
        self.assertEqual(a.safe_number('3+6+9+8'),26)
        self.assertEqual(a.safe_number('0.1+0.2'),.3)
        self.assertEqual(a.safe_number('-(2+3)*4/2'),-10)
        for value in ('__import__("os").system("false")','x+1','(1).__class__','2**100','True','1/0','9'*400):
            with self.subTest(value=value),self.assertRaises((ValueError,SyntaxError)):
                a.safe_number(value)

    def test_scientific_correctness_independent_of_invalid_json(self):
        r=a.classify(specimen(),{})
        self.assertEqual(r['answer_correctness'],'Correct')
        self.assertEqual(r['format_validity'],'Invalid JSON')
        self.assertFalse(r['json_syntax_valid'])
        self.assertEqual(r['answer_used_for_validation'],{'distanz':26})
        self.assertIsInstance(r['observed_final_answer']['distanz'],str)
        self.assertEqual(r['error_types'],['OUTPUT_FORMAT_ERROR'])
        self.assertFalse(r['answer_recovery']['original_output_modified'])

    def test_unsafe_or_ambiguous_final_not_inferred_from_explanation(self):
        raw='{"answer":{"distanz":evil()},"explanation":"The answer should be 26."}'
        r=a.classify(specimen(raw=raw),{})
        self.assertEqual(r['answer_correctness'],'Not assessable')
        self.assertTrue(r['manual_review_required'])
        self.assertIn('UNDETERMINED',r['error_types'])
        self.assertIsNone(r['answer_used_for_validation'])

    def test_numeric_string_schema_failure_can_be_scientifically_correct(self):
        raw=json.dumps({'answer':{'distanz':'26'},'explanation':'The path sum is 26.'})
        r=a.classify(specimen(raw=raw),{})
        self.assertEqual(r['answer_correctness'],'Correct')
        self.assertEqual(r['format_validity'],'Schema violation')
        self.assertTrue(r['json_syntax_valid'])


class ScientificStructureTests(unittest.TestCase):
    def test_alignment_length_failure_is_schema_not_json_syntax(self):
        r=a.classify(specimen('alignment'),{})
        self.assertEqual(r['format_validity'],'Schema violation')
        self.assertTrue(r['json_syntax_valid'])
        self.assertEqual(r['task_structure_issues'][0]['observed'],[8,9])
        self.assertIn('TASK_STRUCTURE_ERROR',r['error_types'])
        self.assertEqual(r['answer_correctness'],'Incorrect')

    def test_wrong_alignment_score_is_not_format_error(self):
        x=next(x for x in a.inventory() if x['run']=='20261015T091903Z-b6a13494' and x['row']['task_type']=='alignment')
        r=a.classify(x,{})
        self.assertEqual(r['format_validity'],'Valid')
        self.assertEqual(r['answer_correctness'],'Incorrect')
        self.assertIn('UNDETERMINED',r['error_types'])
        self.assertNotIn('CONCEPTUAL_ERROR',r['error_types'])

    def test_alternative_optimal_alignments_accepted(self):
        row={'id':'toy','task_type':'alignment','input':{'dna_1':'AA','dna_2':'A','match':1,'mismatch':-1,'luecke':-2}}
        for alignment in ('A-','-A'):
            self.assertTrue(a.evaluate_answer(row,{'score':-1,'alignment_1':'AA','alignment_2':alignment})['endantwort_korrekt'])

    def test_no_final_never_uses_hidden_reasoning(self):
        x=next(x for x in a.inventory() if x['run']=='20261015T083449Z-c36f197c' and x['row']['task_type']=='translation')
        x=deepcopy(x);x['record']['reasoning_content']='The answer is {"protein":"GHCELGLT"}'
        r=a.classify(x,{})
        self.assertEqual(r['answer_correctness'],'Not complete')
        self.assertEqual(r['format_validity'],'Not complete')
        self.assertEqual(r['error_types'],['GENERATION_FAILURE'])
        self.assertIsNone(r['observed_final_answer'])


class InventoryAndEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.attempts=a.inventory();cls.observations=a.read(a.HERE/'explanation_observations.json')
        with patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('Network forbidden')):
            cls.records=[a.classify(x,cls.observations) for x in cls.attempts]

    def test_exact_unique_attempts_and_active_repair_lineage(self):
        self.assertEqual(len(self.records),40)
        self.assertEqual(sum(r['attempt_role']=='retry' for r in self.records),5)
        self.assertEqual(sum(r['is_active_response'] for r in self.records),35)
        self.assertTrue(any(r['source_aliases'] for r in self.records))
        self.assertFalse(any('8b_screening_thinking_bounded' in r['run_id'] for r in self.records))
        run3=[r for r in self.records if r['run_id']==a.RUN3]
        for kind in ('transkription','alignment'):
            self.assertEqual(next(r['attempt_number'] for r in run3 if r['task_type']==kind and r['is_active_response']),3)
        self.assertEqual(next(r['attempt_number'] for r in run3 if r['task_type']=='phylo_distanz' and r['is_active_response']),2)

    def test_cohorts_do_not_treat_retries_as_independent(self):
        views,rows=a.aggregate(self.records)
        overall=[r for r in rows if r['group_dimension']=='overall']
        self.assertEqual([r['total_attempted_tasks'] for r in overall],[35,35])
        self.assertEqual(len(views),6)
        self.assertTrue(all(len(v)==7 for _,v in views))
        self.assertEqual(next(r['scientifically_correct'] for r in overall if r['cohort']=='original_only'),11)
        self.assertEqual(next(r['scientifically_correct'] for r in overall if r['cohort']=='repaired_active'),12)

    def test_correct_motif_answer_with_false_window_claim(self):
        for run in (a.RUN3,'qwen3_14b_screening_thinking_bounded'):
            r=next(r for r in self.records if r['run_id']==run and r['task_type']=='motivsuche')
            self.assertEqual(r['answer_correctness'],'Correct')
            self.assertIn('SCIENTIFIC_CLAIM_ERROR',r['error_types'])
            checks=[e['deterministic_check'] for e in r['evidence'] if 'valid_window_count' in e.get('deterministic_check',{})]
            self.assertTrue(checks)
            self.assertEqual(checks[0]['valid_window_count'],25)

    def test_correct_codon_reasoning_but_wrong_final_sequence(self):
        r=next(r for r in self.records if r['run_id']=='qwen3_14b_screening_thinking_bounded' and r['task_type']=='translation')
        self.assertIn('FINAL_ANSWER_INCONSISTENCY',r['error_types'])
        self.assertNotIn('SCIENTIFIC_CLAIM_ERROR',r['error_types'])
        e=next(e for e in r['evidence'] if e['error_type']=='FINAL_ANSWER_INCONSISTENCY')
        self.assertEqual(e['source'],'final_answer_vs_explanation')
        self.assertEqual(e['deterministic_check']['standard_code_translation_of_claimed_codons'],'GHCELGLT')
        self.assertEqual(r['observed_final_answer'],{'protein':'GHCEGLLT'})

    def test_internally_consistent_wrong_codons_not_false_final_inconsistency(self):
        r=next(r for r in self.records if r['run_id']==a.RUN3 and r['task_type']=='translation')
        self.assertIn('SEQUENCE_MANIPULATION_ERROR',r['error_types'])
        self.assertNotIn('FINAL_ANSWER_INCONSISTENCY',r['error_types'])

    def test_schema_and_provisional_review_enforced_for_all_records(self):
        schema=a.make_schema(self.records[0])
        for r in self.records:a.check_classification(r,schema)
        r=deepcopy(self.records[0]);r['error_types']=['MADE_UP_ERROR']
        with self.assertRaises(ValueError):a.check_classification(r,schema)
        r=deepcopy(next(r for r in self.records if r['manual_review_required']))
        r['manual_review_required']=False
        with self.assertRaises(ValueError):a.check_classification(r,schema)

    def test_sufficiency_flags_cite_existing_criterion_not_wrong_arithmetic(self):
        evidence=[e for r in self.records for e in r['evidence'] if e['error_type']=='INCOMPLETE_EXPLANATION']
        self.assertEqual(len(evidence),3)
        self.assertTrue(all(e['provisional'] and e['rubric_basis']['criterion_id']=='RE-A4' for e in evidence))
        self.assertTrue(all('RE-A3' in e['justification'] for e in evidence))


if __name__=='__main__':unittest.main()
