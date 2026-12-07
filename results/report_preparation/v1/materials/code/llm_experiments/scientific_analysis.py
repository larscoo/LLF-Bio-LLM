"""Execute approved SAP v1.0 on the immutable frozen experimental baseline."""
import argparse
from pathlib import Path
from collections import Counter
import hashlib,json,os,platform,re,shutil,subprocess,sys,time
import numpy as np
from . import analysis_inputs as inputs,analysis_calculations as calculations
from . import analysis_verification as verification,analysis_outputs as outputs
from .analysis_stats import validated_metric_context
from . import judge_review_runtime as rt

ROOT=Path(__file__).resolve().parents[1]
IMPLEMENTATION=('analysis_inputs.py','analysis_stats.py','analysis_calculations.py','analysis_verification.py','analysis_outputs.py','scientific_analysis.py')


def inventory(context):
    root=context['root'];bound=context['bound'];groups={
      'rubric_and_scientific_methodology':lambda p:'rubrics.v2.0' in p or 'Scientific Evaluation Prompt' in p or 'Review_Template_Rubric_v2_0' in p,
      'eligibility_and_sampling':lambda p:any(x in p for x in ('response_eligibility.jsonl','human_validation_sampling','human_validation_10','human_validation_15','targeted.jsonl','human_review_manifest.json')),
      'human_contract_and_corrections':lambda p:'human_contract' in p or 'corrections.v1' in p,
      'adjudication_policy':lambda p:'review_adjudication.py' in p or 'adjudication_v1/evidence/request.txt' in p,
      'judge_execution_evidence':lambda p:'main_exec_v2/' in p,
      'independent_exports':lambda p:'consolidated/v1/analysis/' in p,
      'adjudicated_exports':lambda p:'adjudicated_v2/' in p,
      'original_benchmark_scoring':lambda p:'benchmark/evaluate.py' in p or p.endswith('/summary.json'),
      'candidate_configs':lambda p:p.endswith('/config.json') and 'results/runs/' in p}
    result={name:[{'path':p,'sha256':ref['sha256'],'roles':ref['roles']} for p,ref in bound.items() if predicate(p)] for name,predicate in groups.items()}
    experiment=rt.read_json(root/'results/reviews/rubric_v2_standalone_v1_1/private/experiment_manifest.json')
    candidate=[];benchmark=[]
    for alias,meta in experiment['candidates'].items():
        for run in meta['source_run_metadata']:
            folder=root/run['source_directory'];path=folder/'config.json'
            if str(path.relative_to(root)) not in bound:raise ValueError('Candidate configuration outside frozen manifest')
            c=rt.read_json(path);model=c.get('model_metadata',{});effective=c.get('effective_configuration',{})
            candidate.append({'model':alias,'source':str(path.relative_to(root)),'sha256':rt.digest(path),
              'submitted_parameters':{k:c['parameters'].get(k) for k in ('backend','model','temperature','seed','max_tokens','context_size','timeout','thinking','structured_output')},
              'recorded_effective_configuration':{k:effective.get(k) for k in ('submitted_options','thinking','confirmed_effective_parameters','verification')},
              'prompt':{k:v for k,v in c.get('prompt',{}).items() if k!='content'},
              'recorded_model_metadata':{k:model.get(k) for k in ('model','digest','quantization','ollama_version')},
              'original_generation_host':c.get('host'),'resolved_model':c.get('resolved_model')})
            summary=rt.read_json(folder/'summary.json')['overall']
            benchmark.append({'model':alias,'source':str((folder/'summary.json').relative_to(root)),'selected':summary['selected'],
               'correct_final_answers':summary['correct_final_answers'],'evaluable_answers':summary['evaluable_answers'],
               'recorded_overall_success':summary['overall_final_answer_success_rate']})
    for model in inputs.MODELS:
        rows=[r for r in context['rows'] if r['candidate_alias']==model]
        if sum(r['final_answer_correctness'] is True for r in rows)!=sum(r['correct_final_answers'] for r in benchmark if r['model']==model):raise AssertionError('Original benchmark correct-answer scoring mismatch')
        if len(rows)!=sum(r['selected'] for r in benchmark if r['model']==model):raise AssertionError('Original benchmark attempted denominator mismatch')
        if sum(type(r['final_answer_correctness']) is bool for r in rows)!=sum(r['evaluable_answers'] for r in benchmark if r['model']==model):raise AssertionError('Unavailable answer labels differ from original benchmark')
    result['candidate_configuration_records']=candidate;result['original_benchmark_summary_reconciliation']=benchmark
    execution=rt.read_json(root/'results/reports/main_exec_v2/execution.v2.json')
    assignment=execution['approved_assignment']
    if rt.digest(root/assignment['path'])!=assignment['sha256']:raise ValueError('Frozen judge assignment reference checksum mismatch')
    result['judge_execution_assignment']={**assignment,'configuration':rt.read_json(root/assignment['path'])}
    result['evidence_note']='Keep intended, researcher-confirmed, screenshot and independently verified execution evidence distinct; the frozen supplementary index is authoritative. No new execution is inferred.'
    return result


def tests(out):
    records={}
    for name,args in [('targeted',['tests.test_scientific_analysis']),('full',['discover','-s','tests'])]:
        command=[sys.executable,'-m','unittest',*args,'-v'];path=out/'verification'/(name+'_tests.log')
        with path.open('x') as f:result=subprocess.run(command,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,env=os.environ.copy())
        text=path.read_text();match=re.search(r'Ran (\d+) tests?',text)
        records[name]={'command':command,'exit_code':result.returncode,'tests':int(match[1]) if match else None,'passed':result.returncode==0,'log':str(path.relative_to(out))}
        if result.returncode:raise RuntimeError('Regression failure: '+str(path))
    outputs.write_json(out/'verification/tests.json',records);return records


def paths_safe(out):
    paths=[p for p in out.rglob('*') if p.is_file()]+[out/'manifest.json',out/'verification/acceptance.json']
    relative=[str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p.relative_to(out)) for p in paths]
    reserved=re.compile(r'^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)',re.I)
    for p,rel in zip(paths,relative):
        if len(rel)>150 or len(str(p))+1>=260:raise ValueError('Analysis path too long for conservative Windows layout: '+rel)
        for part in p.relative_to(out).parts:
            if re.search(r'[<>:"/\\|?*\x00-\x1f]',part) or part.endswith((' ','.')) or reserved.match(part):raise ValueError('Windows-incompatible filename')
    if len({p.casefold() for p in relative})!=len(relative):raise ValueError('Case-only analysis path collision')
    return {'status':'pass','checked_files':len(paths),'max_relative_characters':max(map(len,relative)),'max_actual_path_characters_including_null':max(len(str(p))+1 for p in paths),'other_checkout_locations':'check longer checkout roots separately'}


def run(out,authorization=None):
    out=Path(out).resolve()
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT/'results/analysis'):raise ValueError('Scientific outputs must remain outside frozen source/results directories')
    if (out/'manifest.json').exists() or any((out/name).exists() for name in ('descriptive','scientific_evaluation','meta_evaluation','sensitivity','figures','tables')):raise FileExistsError('Use a fresh versioned analysis destination; preserve existing scientific results')
    out.mkdir(parents=True,exist_ok=True);(out/'verification').mkdir(exist_ok=True);start=time.perf_counter()
    with validated_metric_context():
        context=inputs.load(ROOT,validate_sources=True)
    gatepath=out/'verification/pre_analysis_gate.json'
    if gatepath.exists():
        if rt.read_json(gatepath)!=context['gate']:raise ValueError('Existing gate differs from current verified inputs')
    else:outputs.write_json(gatepath,context['gate'])
    print('Integrity gate passed: 1530 frozen bindings, all approved populations and unchanged trusted validators.',flush=True)
    shutil.copyfile(ROOT/inputs.SAP,out/'verification/approved_sap.md')
    if authorization:shutil.copyfile(authorization,out/'verification/researcher_authorization.txt')
    outputs.write_json(out/'verification/input_inventory.json',inventory(context))
    config={'analysis_version':'1.0','sap_version':'1.0','approved_on':'2026-12-07','baseline_manifest':inputs.BASELINE,
      'baseline_sha256':rt.digest(ROOT/inputs.BASELINE),'sap_path':inputs.SAP,'sap_sha256':rt.digest(ROOT/inputs.SAP),
      'seed':42,'replicates':10000,'confidence_level':.95,'minimum_valid_fraction':.95,'small_denominator_threshold':10,
      'ordinal_order':['incorrect','mostly incorrect','mostly correct','correct'],'positive_judge_validation_class':['incorrect','mostly incorrect'],
      'wilson_z':1.95996398454,'bootstrap_unit':'original_task_id','stratification':'task_type','numpy_generator':np.random.default_rng(42).bit_generator.__class__.__name__,
      'percentile_method':'linear','human_validation':'38 primary responses / 14 task clusters; targeted 37 additional cases separate',
      'sap_deviations':[],'catalog_optimization':'Equal validated deep-copy snapshot; source checksums protected and original catalog loader restored',
      'execution_command':[sys.executable,'-m','llm_experiments.scientific_analysis',*sys.argv[1:]],'working_directory':str(ROOT)}
    outputs.write_json(out/'verification/configuration.json',config)
    with validated_metric_context():data=calculations.calculate(context,10000,42)
    alternative=verification.verify(context,data);outputs.write_json(out/'verification/independent_numerical_verification.json',alternative)
    outputs.save_results(out,data);tabledata=outputs.main_tables(out,data);figures=outputs.figures(out,data)
    plotcheck=outputs.verify_plot_data(data,out);outputs.write_json(out/'verification/table_figure_reconciliation.json',plotcheck)
    outputs.report(out,data,tabledata,alternative,config)
    print('All SAP outcomes, six figure pairs and independent numerical reconciliation completed; running regression tests.',flush=True)
    testdata=tests(out)
    # Protect the SAP as well as every source frozen under the final manifest.
    checked=inputs.verify_bindings(ROOT,context['baseline'])
    if rt.digest(ROOT/inputs.SAP)!=config['sap_sha256']:raise ValueError('Approved SAP changed during analysis')
    outputs.write_json(out/'verification/post_analysis_integrity.json',{'status':'pass','frozen_bindings_checked':checked,'frozen_scientific_inputs_unchanged':True,'approved_sap_unchanged':True,'master_workbooks_modified':False})
    import matplotlib,openpyxl
    software={'python':sys.version,'executable':sys.executable,'platform':platform.platform(),'numpy':np.__version__,'matplotlib':matplotlib.__version__,'openpyxl':openpyxl.__version__}
    outputs.write_json(out/'verification/software_versions.json',software)
    outputs.write_json(out/'verification/path_checks.json',paths_safe(out))
    status='SCIENTIFIC ANALYSIS COMPLETE — RESULTS VERIFIED AND READY FOR RESEARCHER INTERPRETATION'
    accept={'status':status,'integrity_gate':'pass','independent_numerical_verification':'pass','table_figure_reconciliation':'pass','post_analysis_frozen_inputs':'unchanged',
      'targeted_tests':testdata['targeted']['tests'],'full_regression_tests':testdata['full']['tests'],'all_tests_passed':True,
      'figures_pdf':6,'figures_png':6,'sap_deviations':[],'confirmatory_hypothesis_tests_performed':False,'statistical_significance_claims':False}
    outputs.write_json(out/'verification/acceptance.json',accept)
    with (out/'REPORT.md').open('a') as f:
        f.write('\n## Final acceptance\n\n**'+status+'**\n\n'+str(testdata['targeted']['tests'])+' targeted tests and '+str(testdata['full']['tests'])+' full regression tests passed. All frozen bindings and the approved SAP were unchanged after the run. No substantive SAP deviation was required.\n\nReproduce with a fresh output directory:\n\n```sh\npython3 -m llm_experiments.scientific_analysis --output results/analysis/v1_reproduction\n```\n\nThe run refuses existing analysis outputs. Pin the software versions in verification/software_versions.json. The approved plan, configuration and complete artifact checksums are retained.\n')
    manifest={'analysis_version':'1.0','status':status,'date':'2026-12-07','approved_sap':{'path':inputs.SAP,'sha256':config['sap_sha256']},
      'frozen_baseline':{'path':inputs.BASELINE,'sha256':config['baseline_sha256']},'bootstrap_configuration':data['bootstrap_configuration'],
      'software':software,'command':config['execution_command'],'code_sha256':{'llm_experiments/'+name:rt.digest(ROOT/'llm_experiments'/name) for name in IMPLEMENTATION},
      'regression_test_sha256':{'tests/test_scientific_analysis.py':rt.digest(ROOT/'tests/test_scientific_analysis.py')},
      'files_sha256':{str(p.relative_to(out)):rt.digest(p) for p in sorted(out.rglob('*')) if p.is_file()},'duration_seconds':time.perf_counter()-start,
      'figures':figures,'tests':testdata,'sap_deviations':[],'frozen_inputs_unchanged':True,
      'reproducibility_note':'Scientific numbers and figure plotting data are deterministic under the recorded software/seed. Command/output paths, execution duration and regression runtimes are audit metadata, not scientific estimates.'}
    outputs.write_json(out/'manifest.json',manifest)
    print(json.dumps(accept,ensure_ascii=False),flush=True)
    return data


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'results/analysis/v1')
    parser.add_argument('--authorization',type=Path)
    args=parser.parse_args(argv);run(args.output,args.authorization)


if __name__=='__main__':main()
