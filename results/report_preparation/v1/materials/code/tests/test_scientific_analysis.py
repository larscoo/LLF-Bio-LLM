"""Independent synthetic checks for the approved SAP v1.0 implementation."""
from copy import deepcopy
from pathlib import Path
import math
import tempfile
import unittest
import numpy as np
from llm_experiments import analysis_stats as s,analysis_inputs as inputs
from llm_experiments import judge_review_runtime as rt


def row(task,model='candidate_01',category='transkription',answer=True,label='correct',eligible=True):
    return {'task_id':task,'task_type':category,'candidate_alias':model,'final_answer_correctness':answer,
            'final_explanation_classification':label,'eligible':eligible}


class ScientificMetricTests(unittest.TestCase):
    def test_wilson_known_values_and_boundaries(self):
        lo,hi=s.wilson(0,10);self.assertEqual(lo,0);self.assertAlmostEqual(hi,.2775327998629,12)
        lo,hi=s.wilson(10,10);self.assertAlmostEqual(lo,.7224672001371,12);self.assertEqual(hi,1)
        lo,hi=s.wilson(5,10);self.assertAlmostEqual(lo,.2365930905126,12);self.assertAlmostEqual(hi,.7634069094874,12)
        self.assertEqual(s.wilson(0,0),(None,None))
        for x,n in [(1,0),(-1,5),(6,5)]:
            with self.assertRaises(ValueError):s.wilson(x,n)

    def test_caeer_strict_shared_denominator_and_exclusions(self):
        rows=[row(str(i),label=label) for i,label in enumerate(s.ORDINAL)]
        rows += [row('wrong',answer=False,label='correct'),row('excluded',label=None,eligible=False),row('missing',answer=None,label=None,eligible=False)]
        a=s.caeer(rows);b=s.caeer(rows,strict=True)
        self.assertEqual((a['numerator'],a['denominator'],a['value']),(2,4,.5))
        self.assertEqual((b['numerator'],b['denominator'],b['value']),(1,4,.25))
        self.assertEqual(a['numerator']-b['numerator'],1)
        self.assertEqual(s.caeer([row('none',answer=False)])['value'],None)

    def test_unavailable_answer_not_recoded_or_removed_from_attempted_denominator(self):
        from llm_experiments.analysis_calculations import metrics
        rows=[row('correct'),row('wrong',answer=False),row('unavailable',answer=None,eligible=False,label=None)]
        result=metrics(rows,bootstrap=s.ClusterBootstrap(rows,100),model_specific=True)
        self.assertEqual(result['answer_accuracy']['numerator'],1);self.assertEqual(result['answer_accuracy']['denominator'],3)
        self.assertEqual(result['answer_correctness_unavailable'],1)
        self.assertEqual(result['answer_accuracy_eligible']['denominator'],2)
        self.assertIsNone(rows[-1]['final_answer_correctness'])

    def test_known_binary_and_linear_kappa_positive_class_counts(self):
        pairs=[('incorrect','incorrect'),('mostly incorrect','mostly correct'),('mostly correct','mostly correct'),('correct','mostly incorrect')]
        rows=[row(str(i)) for i in range(4)]
        result=s.paired_metrics(rows,pairs,bootstrap=s.ClusterBootstrap(rows,100))
        self.assertEqual((result['tp'],result['fp'],result['fn'],result['tn']),(1,1,1,1))
        self.assertAlmostEqual(result['binary_kappa']['value'],0)
        self.assertAlmostEqual(result['linear_weighted_ordinal_kappa']['value'],1/3)
        for key in ('precision','recall','f1','binary_accuracy'):self.assertAlmostEqual(result[key]['value'],.5)
        self.assertAlmostEqual(s.matrix_kappa(result['ordinal_confusion_matrix'],weighted=True),1/3)

    def test_undefined_kappa_precision_recall_and_f1_stay_na(self):
        rows=[row('a'),row('b')];pairs=[('correct','correct')]*2
        result=s.paired_metrics(rows,pairs,bootstrap=s.ClusterBootstrap(rows,100))
        for key in ('binary_kappa','linear_weighted_ordinal_kappa','precision','recall','f1'):self.assertIsNone(result[key]['value'])
        self.assertEqual(result['binary_agreement']['value'],1)
        self.assertEqual(result['binary_kappa']['valid_replicates'],0)
        self.assertTrue(result['binary_kappa']['ci_suppressed'])

    def test_signed_bias_matches_same_correct_answer_denominator(self):
        from llm_experiments.analysis_calculations import signed_bias
        rows=[{**row('a'),'human_label':'incorrect','judge_a_label':'correct'},
              {**row('b'),'human_label':'correct','judge_a_label':'mostly incorrect'},
              {**row('c',answer=False),'human_label':'incorrect','judge_a_label':'correct'}]
        result=signed_bias(rows,'judge_a',s.ClusterBootstrap(rows,100))
        self.assertEqual(result['caeer']['difference_percentage_points'],0)
        self.assertEqual(result['strict_caeer']['difference_percentage_points'],-50)
        for key in ('caeer','strict_caeer'):
            self.assertEqual(result[key]['human']['denominator'],2);self.assertEqual(result[key]['judge']['denominator'],2)

    def test_common_matched_sets_use_original_ids_and_all_models(self):
        rows=[row(task,model) for task in ('a','b','c') for model in inputs.MODELS]
        rows[-1]['eligible']=False;rows[4]['final_answer_correctness']=False
        self.assertEqual(s.common_tasks(rows),{'a','b'})
        self.assertEqual(s.common_tasks(rows,all_correct=True),{'a'})

    def test_contingency_uses_eligible_only_and_keeps_wrong_answer_correct_explanation(self):
        from llm_experiments.analysis_calculations import contingency
        rows=[{**row('a',answer=False),'final_binary_classification':'correct'},
              {**row('b',label='incorrect'),'final_binary_classification':'incorrect'},
              {**row('c',eligible=False,label=None),'final_binary_classification':None}]
        result=contingency(rows)
        self.assertEqual(sum(r['count'] for r in result['binary_2_by_2']),2)
        self.assertEqual(sum(r['count'] for r in result['ordinal_2_by_4']),2)
        self.assertEqual(next(r for r in result['binary_2_by_2'] if not r['answer_correct'] and r['explanation_binary']=='correct')['count'],1)


class TaskClusterBootstrapTests(unittest.TestCase):
    def test_repeated_task_draws_retain_all_model_responses_and_multiplicity(self):
        rows=[row('a',m) for m in inputs.MODELS]+[row('b')];boot=s.ClusterBootstrap(rows,100,42)
        totals=boot.sum(rows,[True]*4)
        self.assertTrue(set(totals).issubset({2,4,6}));self.assertIn(6,totals)
        self.assertTrue(np.all(boot.weights.sum(axis=1)==2))

    def test_strata_and_seed_reproducibility(self):
        rows=[row('a'),row('b'),row('c',category='hamming')]
        a=s.ClusterBootstrap(rows,100,42);b=s.ClusterBootstrap(rows,100,42)
        self.assertTrue(np.array_equal(a.weights,b.weights));self.assertEqual(a.strata,{'hamming':1,'transkription':2})
        self.assertTrue(np.all(a.weights[:,a.index['c']]==1))
        self.assertTrue(np.all(a.weights[:,[a.index['a'],a.index['b']]].sum(axis=1)==2))
        with self.assertRaises(ValueError):s.ClusterBootstrap([row('a'),row('a',category='hamming')])

    def test_zero_denominator_and_valid_replicate_threshold(self):
        boot=s.ClusterBootstrap([row('a')],100)
        self.assertTrue(boot.interval(boot.ratio([row('a')],[False],[False]))['ci_suppressed'])
        a=boot.interval([1.]*95+[np.nan]*5);b=boot.interval([1.]*94+[np.nan]*6)
        self.assertFalse(a['ci_suppressed']);self.assertTrue(b['ci_suppressed'])
        self.assertEqual(a['valid_replicates'],95);self.assertEqual(b['undefined_replicates'],6)

    def test_empty_matched_population_is_na_not_zero(self):
        boot=s.ClusterBootstrap([],100)
        self.assertEqual(boot.clusters,0);self.assertTrue(boot.interval(boot.ratio([],[],[]))['ci_suppressed'])


class ScientificIntegrityTests(unittest.TestCase):
    def test_frozen_checksum_guard_detects_input_changes(self):
        with tempfile.TemporaryDirectory(prefix='analysis_guard_') as tmp:
            root=Path(tmp);p=root/'input.json';p.write_text('{}')
            doc={'bindings':[{'path':p.name,'sha256':rt.digest(p)}]}
            self.assertEqual(inputs.verify_bindings(root,doc),1);p.write_text('{"changed":true}')
            with self.assertRaises(ValueError):inputs.verify_bindings(root,doc)

    def test_actual_frozen_baseline_is_unchanged(self):
        root=Path(__file__).resolve().parents[1];doc=rt.read_json(root/inputs.BASELINE)
        self.assertEqual(inputs.verify_bindings(root,doc),len(doc['bindings']))


class ScientificOutputAndPopulationTests(unittest.TestCase):
    def test_primary_members_with_targeted_flags_are_not_added_to_targeted_validation(self):
        rows=[{'response_key':'primary','task_id':'p','eligible':True,'targeted_human_member':True},
              {'response_key':'targeted','task_id':'t','eligible':True,'targeted_human_member':True}]
        primary,targeted=inputs.human_cohorts(rows,{'p'},{'primary','targeted'})
        self.assertEqual(primary,{'primary'});self.assertEqual(targeted,{'targeted'})
        with self.assertRaises(ValueError):inputs.human_cohorts(rows,{'p'},{'targeted'})

    def test_catalog_cache_preserves_equal_content_and_restores_the_frozen_loader(self):
        from dataset_pipeline import rubric_v20
        original=rubric_v20.load_catalog;catalog=original()
        with s.validated_metric_context():
            copy=rubric_v20.load_catalog();self.assertEqual(copy,catalog)
            copy['version']='synthetic local mutation'
            self.assertEqual(rubric_v20.load_catalog(),catalog)
        self.assertIs(rubric_v20.load_catalog,original)

    def test_criterion_applicable_denominators_and_dimension_separation(self):
        from llm_experiments.analysis_calculations import criterion_summary
        re=criterion_summary({'Correct':3,'Missing':1,'Not applicable':2},'RE')
        vc=criterion_summary({'Correct':2,'Incorrect':1,'Not applicable':2},'VC')
        self.assertEqual(re['applicable'],4);self.assertEqual(re['missing_among_applicable']['value'],.25)
        self.assertEqual(vc['applicable'],3);self.assertEqual(vc['incorrect_among_applicable']['value'],1/3)
        self.assertNotIn('Missing',vc['applicable_rating_distribution']);self.assertIsNone(vc['missing_among_applicable'])

    def test_machine_csv_preserves_precision_and_na(self):
        import csv
        from llm_experiments.analysis_outputs import write_csv
        with tempfile.TemporaryDirectory(prefix='analysis_csv_') as tmp:
            p=Path(tmp)/'data.csv';write_csv(p,[{'value':1/3,'numerator':1,'denominator':3,'missing':None}])
            with p.open() as f:record=next(csv.DictReader(f))
            self.assertEqual(float(record['value']),1/3);self.assertEqual(record['missing'],'NA');self.assertEqual(record['denominator'],'3')

    def test_independent_marginal_kappa_known_fixture(self):
        from llm_experiments.analysis_verification import kappa
        self.assertEqual(kappa([[1,1],[1,1]]),0)
        self.assertIsNone(kappa([[0,0],[0,4]]))
        self.assertAlmostEqual(kappa([[1,0,0,0],[0,0,1,0],[0,0,1,0],[0,1,0,0]],weighted=True),1/3)

    def test_figure_data_retains_counts_and_rejects_mutated_orientation(self):
        from llm_experiments.analysis_outputs import figure_rows,verify_plot_data,write_json
        frac=s.fraction(1,2);zero=s.fraction(0,2)
        stats={'answer_accuracy':frac,'review_coverage_rate':s.fraction(2,2),'caeer':zero,'strict_caeer':zero,
               'ordinal_distribution':{label:frac if label in ('correct','mostly correct') else zero for label in s.ORDINAL}}
        data={'descriptive':[],'contingencies':[],'judge_human_primary':[]}
        for model in inputs.MODELS:
            data['descriptive'].append({'scope':'model','model':model,'statistics':stats})
            for category in inputs.CATEGORIES:data['descriptive'].append({'scope':'model_category','model':model,'task_type':category,'statistics':stats})
            data['contingencies'].append({'scope':'model','model':model,'binary_2_by_2':[{'answer_correct':True,'explanation_binary':'correct','eligible_population_proportion':frac}]})
        records=figure_rows(data);self.assertEqual(records['01_accuracy_coverage'][0]['numerator'],1);self.assertEqual(records['02_ordinal'][0]['denominator'],2)
        with tempfile.TemporaryDirectory(prefix='plot_check_') as tmp:
            p=Path(tmp);(p/'figures').mkdir();bad=deepcopy(records['01_accuracy_coverage']);bad[0]['model']='wrong'
            write_json(p/'figures/01_accuracy_coverage_data.json',bad)
            with self.assertRaises(AssertionError):verify_plot_data(data,p)
