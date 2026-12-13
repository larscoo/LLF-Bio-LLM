"""Presentation/round-trip regressions; no scientific analysis execution."""
import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np
from llm_experiments import report_figures as rf
from llm_experiments.analysis_stats import ORDINAL


def fixture():
    def m(n=1,d=2):return {'numerator':n,'denominator':d,'value':n/d if d else None,'small_denominator':d<10}
    data=[]
    for mi,model in enumerate(rf.MODELS):
        stats={key:m(mi+1,4) for key in ['answer_accuracy','explanation_accuracy','review_coverage_rate','caeer','strict_caeer']}
        stats['ordinal_distribution']={key:m() for key in ORDINAL}
        data.append({'scope':'model','model':model,'statistics':stats})
    for ti,task in enumerate(rf.CATEGORIES):
        for mi,model in enumerate(rf.MODELS):
            metric=m((ti+mi)%10,10)
            if ti==6 and mi==2:metric=m(0,0)
            data.append({'scope':'model_category','model':model,'task_type':task,'statistics':{'caeer':metric}})
    return data


class ReportFigureTests(unittest.TestCase):
    def test_projection_keeps_unrounded_values_counts_and_order(self):
        data=fixture();data[0]['statistics']['explanation_accuracy']={'numerator':1,'denominator':3,'value':1/3,'small_denominator':True}
        plots=rf.plot_records(data);a,b=plots[rf.NAMES[0]],plots[rf.NAMES[1]]
        self.assertEqual(len(a),9);self.assertEqual(len(b),21)
        self.assertEqual((a[1]['value'],a[1]['numerator'],a[1]['denominator']),(1/3,1,3))
        self.assertEqual([p['model'] for p in a[::3]],list(rf.MODELS))
        self.assertEqual([p['task_type'] for p in b[::3]],list(rf.CATEGORIES))
        self.assertEqual(a[1]['population'],'eligible_responses')
        self.assertEqual(a[0]['population'],'all_attempted_responses')

    def test_heatmap_rows_are_categories_and_columns_models(self):
        data=rf.plot_records(fixture())[rf.NAMES[1]];matrix=rf.heatmap_matrix(data)
        self.assertEqual(matrix.shape,(7,3));self.assertEqual(matrix[4,1],50)
        self.assertTrue(np.isnan(matrix[6,2]));self.assertEqual(matrix[0,0],0)

    def test_undefined_zero_and_small_denominator_display(self):
        self.assertEqual(rf.cell_labels({'numerator':0,'denominator':0,'value':None}),('NA','0/0'))
        self.assertEqual(rf.cell_labels({'numerator':0,'denominator':7,'value':0.0}),('0.0%','0/7 †'))
        self.assertEqual(rf.cell_labels({'numerator':16,'denominator':20,'value':.8}),('80.0%','16/20'))

    def test_inconsistent_counts_and_fake_zero_rejected(self):
        for metric in [{'numerator':0,'denominator':0,'value':0.0},{'numerator':1,'denominator':3,'value':.33},{'numerator':2,'denominator':1,'value':2.0}]:
            with self.assertRaises(ValueError):rf.checked_metric(metric)

    def test_duplicate_heatmap_cell_rejected(self):
        data=rf.plot_records(fixture())[rf.NAMES[1]]
        with self.assertRaises(ValueError):rf.heatmap_matrix(data+[copy.deepcopy(data[0])])

    def test_text_contrast_at_all_scale_levels_and_na(self):
        import matplotlib
        cmap=matplotlib.colormaps['cividis_r']
        for value in np.linspace(0,1,101):self.assertGreaterEqual(rf.contrast_text(cmap(value))[1],4.5)
        self.assertGreaterEqual(rf.contrast_text(matplotlib.colors.to_rgba('#E5E5E5'))[1],4.5)

    def test_render_roundtrip_layout_and_byte_reproducibility(self):
        plots=rf.plot_records(fixture())
        with tempfile.TemporaryDirectory(prefix='bio_figure_test_') as tmp:
            a,b=Path(tmp)/'a',Path(tmp)/'b';info=rf.render(a,plots);rf.render(b,plots)
            self.assertEqual(rf.verify_exports(a,plots)['status'],'pass')
            json.dumps(info,allow_nan=False)
            self.assertEqual(info[0]['bars'],9);self.assertEqual(info[0]['x_limits'],[0,100])
            self.assertEqual(info[1]['heatmap_shape'],[7,3]);self.assertEqual(info[1]['undefined_cells'],1)
            self.assertEqual(sum(p['annotation_overlaps'] for p in info),0)
            for p in a.iterdir():self.assertEqual(p.read_bytes(),(b/p.name).read_bytes(),p.name)

    def test_existing_output_not_overwritten(self):
        with tempfile.TemporaryDirectory(prefix='bio_no_overwrite_') as tmp:
            p=Path(tmp);(p/'marker.txt').write_text('preserve')
            with self.assertRaises(FileExistsError):rf.render(p,rf.plot_records(fixture()))
            self.assertEqual((p/'marker.txt').read_text(),'preserve')

    def test_export_check_rejects_changed_plot_data(self):
        plots=rf.plot_records(fixture())
        with tempfile.TemporaryDirectory(prefix='bio_plot_check_') as tmp:
            p=Path(tmp)/'out';rf.render(p,plots)
            path=p/(rf.NAMES[0]+'_data.json');records=json.loads(path.read_text());records[0]['numerator']=99;path.write_text(json.dumps(records))
            with self.assertRaises(AssertionError):rf.verify_exports(p,plots)


if __name__=='__main__':unittest.main()
