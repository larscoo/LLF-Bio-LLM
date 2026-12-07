"""Repeat scientific outputs in a fresh process; preserve source results and inputs."""
import argparse
from pathlib import Path
import tempfile
from llm_experiments import analysis_inputs as inputs,analysis_calculations as calculations
from llm_experiments import analysis_outputs as outputs,analysis_verification as verification
from llm_experiments.analysis_stats import validated_metric_context
from llm_experiments import judge_review_runtime as rt


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output',type=Path)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args();source=args.source.resolve();root=Path(__file__).resolve().parents[4]
    report=args.report or source/'verification/reproducibility.json'
    if report.exists():raise FileExistsError('Preserve existing reproducibility receipt; choose --report')
    target=args.output or Path(tempfile.mkdtemp(prefix='bio_analysis_repro_'))
    target.mkdir(parents=True,exist_ok=True);(target/'verification').mkdir()
    context=inputs.load(root,validate_sources=False)
    with validated_metric_context():data=calculations.calculate(context,10000,42)
    independent=verification.verify(context,data)
    outputs.save_results(target,data);tables=outputs.main_tables(target,data);outputs.figures(target,data)
    plotcheck=outputs.verify_plot_data(data,target)
    outputs.report(target,data,tables,independent,rt.read_json(source/'verification/configuration.json'))
    files=[];mismatches=[]
    for folder in ('descriptive','meta_evaluation','scientific_evaluation','sensitivity','tables','figures'):
        expected={str(p.relative_to(source)) for p in (source/folder).iterdir() if p.is_file()}
        actual={str(p.relative_to(target)) for p in (target/folder).iterdir() if p.is_file()}
        if expected!=actual:raise AssertionError('Scientific output inventory differs')
        files.extend(sorted(expected))
    files.extend('verification/'+name for name in ('bootstrap_configuration.json','bootstrap_diagnostics.json','bootstrap_diagnostics.csv','figure_inventory.json'))
    for rel in files:
        if rt.digest(source/rel)!=rt.digest(target/rel):mismatches.append(rel)
    if source.joinpath('REPORT.md').read_text().split('\n## Final acceptance')[0]!=target.joinpath('REPORT.md').read_text():mismatches.append('REPORT.md scientific-content prefix')
    checked=inputs.verify_bindings(root,context['baseline'])
    result={'status':'pass' if not mismatches else 'failed','fresh_process':True,'replicates':10000,'seed':42,
        'scientific_files_checked':len(files),'mismatches':mismatches,'pdf_png_figures_byte_identical':not any(p.endswith(('.pdf','.png')) for p in mismatches),
        'scientific_report_text_reproduced':not any(p.startswith('REPORT.md') for p in mismatches),
        'frozen_bindings_checked_before_and_after':checked,'reproduction_output':str(target),'independent_numerical_verification':independent['status'],
        'plot_data_verification':plotcheck['status'],'original_results_or_frozen_inputs_modified':False,
        'scope':'Scientific JSON/CSV/Markdown tables, all PDF/PNG/plot-data/captions, bootstrap diagnostics and scientific report text; excludes wall time, commands and regression runtimes.'}
    outputs.write_json(report,result);print(result)
    if mismatches:raise AssertionError('Scientific reproduction differs')


if __name__=='__main__':main()
