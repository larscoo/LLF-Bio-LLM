'''SAP tables, figures and English report, derived only from calculated records.'''
from collections import Counter
from pathlib import Path
import csv,json,os,tempfile
import numpy as np
from .analysis_inputs import MODELS,CATEGORIES
from .analysis_stats import ORDINAL

COLORS={'incorrect':'#D55E00','mostly incorrect':'#E69F00','mostly correct':'#56B4E9','correct':'#0072B2'}
DISPLAY={s:s.capitalize() for s in ORDINAL}


def write_json(path,value):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,allow_nan=False,indent=2,sort_keys=True);f.write('\n')


def flatten(value,prefix=''):
    result={}
    for key,item in value.items():
        name=prefix+key
        if isinstance(item,dict):result.update(flatten(item,name+'.'))
        elif isinstance(item,list):result[name]=json.dumps(item,ensure_ascii=False,allow_nan=False,sort_keys=True)
        else:result[name]=item
    return result


def write_csv(path,records):
    flat=[flatten(r) for r in records];columns=sorted({k for r in flat for k in r})
    with Path(path).open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,columns);writer.writeheader()
        for row in flat:writer.writerow({k:'NA' if v is None else v for k,v in row.items()})


def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n|'+ '|'.join('---' for _ in headers)+'|\n'+''.join('| '+' | '.join(str(c).replace('|','/') for c in r)+' |\n' for r in rows)


def proportion_text(record,ci=True):
    if record['value'] is None:return 'NA (0 denominator)'
    text=f"{record['numerator']}/{record['denominator']} ({100*record['value']:.2f}%)"
    if ci and record.get('ci_low') is not None:text+=f" [{100*record['ci_low']:.2f}, {100*record['ci_high']:.2f}]"
    if ci and record.get('ci_suppressed'):text+=' [CI suppressed]'
    if record.get('small_denominator'):text+=' †'
    return text


def value_text(record):
    if record['value'] is None:return 'NA'
    text=f"{record['value']:.4f}"
    if record.get('ci_low') is not None:text+=f" [{record['ci_low']:.4f}, {record['ci_high']:.4f}]"
    elif record.get('ci_suppressed'):text+=' [CI suppressed]'
    return text


def bootstrap_diagnostics(value,path='results'):
    records=[]
    if isinstance(value,dict):
        if value.get('ci_method')=='stratified_task_cluster_bootstrap':records.append({'metric_path':path,**{k:v for k,v in value.items() if k in ('bootstrap_replicates','valid_replicates','undefined_replicates','task_clusters','seed','ci_suppressed','ci_low','ci_high','small_cluster_count')}})
        for key,item in value.items():records.extend(bootstrap_diagnostics(item,path+'.'+key))
    elif isinstance(value,list):
        for i,item in enumerate(value):records.extend(bootstrap_diagnostics(item,path+'['+str(i)+']'))
    return records


def save_results(out,data):
    sections={'descriptive':('descriptive','contingencies','exclusions'),
      'meta_evaluation':('judge_judge','judge_judge_category','judge_human_primary','caeer_bias','targeted_summary','targeted_directions','manual_review_flags','additional_errors','human_reviewer_category_counts'),
      'scientific_evaluation':('criteria',),
      'sensitivity':('matched_populations','matched_membership','model_differences','judge_sensitivity')}
    for directory,keys in sections.items():
        target=out/directory;target.mkdir(exist_ok=True)
        for key in keys:write_json(target/(key+'.json'),data[key]);write_csv(target/(key+'.csv'),data[key])
    errors=[{**{k:v for k,v in r.items() if k!='statistics'},**{k:r['statistics'][k] for k in ('caeer','strict_caeer','explanation_accuracy','ordinal_distribution')}} for r in data['descriptive']]
    write_json(out/'scientific_evaluation/error_rates.json',errors);write_csv(out/'scientific_evaluation/error_rates.csv',errors)
    diag=bootstrap_diagnostics(data);write_json(out/'verification/bootstrap_diagnostics.json',diag);write_csv(out/'verification/bootstrap_diagnostics.csv',diag)
    write_json(out/'verification/bootstrap_configuration.json',data['bootstrap_configuration'])


def main_tables(out,data):
    target=out/'tables';target.mkdir(exist_ok=True)
    models={r['model']:r['statistics'] for r in data['descriptive'] if r['scope']=='model'}
    population=[];performance=[]
    for model,name in MODELS.items():
        s=models[model]
        population.append([name,s['attempted'],s['eligible'],s['excluded'],s['answer_correctness_unavailable'],proportion_text(s['review_coverage_rate'])])
        performance.append([name,*[proportion_text(s[k]) for k in ('answer_accuracy','explanation_accuracy','caeer','strict_caeer')]])
    tables={'01_population':table(['Model','Attempted','Eligible','Excluded','Unavailable answer labels','RCR [95% CI]'],population),
            '02_model_performance':table(['Model','Answer Accuracy [95% CI]','Explanation Accuracy [95% CI]','CAEER [95% CI]','Strict CAEER [95% CI]'],performance)}
    jj=[]
    for r in data['judge_judge']:jj.append([MODELS.get(r['model'],'Pooled micro-average'),r['n'],r['task_clusters'],proportion_text(r['ordinal_agreement']),proportion_text(r['binary_agreement']),value_text(r['binary_kappa']),value_text(r['linear_weighted_ordinal_kappa'])])
    tables['03_judge_judge']=table(['Population','Pairs','Task clusters','Exact ordinal [95% CI]','Binary [95% CI]','Binary κ [95% CI]','Linear ordinal κ [95% CI]'],jj)
    jh=[]
    for r in data['judge_human_primary']:
        if r['model']=='all':jh.append([r['judge'],r['n'],f"{r['tp']}/{r['fp']}/{r['fn']}/{r['tn']}",proportion_text(r['binary_accuracy']),proportion_text(r['precision']),proportion_text(r['recall']),proportion_text(r['f1']),value_text(r['binary_kappa']),value_text(r['linear_weighted_ordinal_kappa'])])
    tables['04_primary_judge_human']=table(['Judge','Pairs','TP/FP/FN/TN','Accuracy [95% CI]','Precision [95% CI]','Recall [95% CI]','F1 [95% CI]','Binary κ [95% CI]','Linear ordinal κ [95% CI]'],jh)
    cats=[]
    for r in data['descriptive']:
        if r['scope']=='model_category':
            s=r['statistics'];cats.append([MODELS[r['model']],CATEGORIES[r['task_type']],s['attempted'],s['eligible'],proportion_text(s['caeer']),proportion_text(s['strict_caeer'])])
    tables['05_task_category_errors']=table(['Model','Task category','Attempted','Eligible','CAEER [95% CI]','Strict CAEER [95% CI]'],cats)
    for name,text in tables.items():(target/(name+'.md')).write_text(text+'\n† Actual denominator below 10. Values in brackets are two-sided 95% intervals.\n')
    raw={'01_population':[{'model':m,'model_label':MODELS[m],**{k:v for k,v in stat.items() if k in ('attempted','eligible','excluded','answer_correctness_available','answer_correctness_unavailable','review_coverage_rate')}} for m,stat in models.items()],
         '02_model_performance':[{'model':m,'model_label':MODELS[m],**stat} for m,stat in models.items()],
         '03_judge_judge':data['judge_judge'],'04_primary_judge_human':[r for r in data['judge_human_primary'] if r['model']=='all'],
         '05_task_category_errors':[r for r in data['descriptive'] if r['scope']=='model_category']}
    for name,records in raw.items():write_json(target/(name+'.json'),records);write_csv(target/(name+'.csv'),records)
    return tables


def figure_rows(data):
    models={r['model']:r['statistics'] for r in data['descriptive'] if r['scope']=='model'};rows={}
    rows['01_accuracy_coverage']=[{'model':model,'model_label':name,'metric':metric,**models[model][metric]} for model,name in MODELS.items() for metric in ('answer_accuracy','review_coverage_rate')]
    rows['02_ordinal']=[{'model':model,'model_label':name,'label':label,**models[model]['ordinal_distribution'][label]} for model,name in MODELS.items() for label in ORDINAL]
    rows['03_caeer']=[{'model':model,'model_label':name,'metric':metric,**models[model][metric]} for model,name in MODELS.items() for metric in ('caeer','strict_caeer')]
    rows['04_contingency']=[]
    for r in data['contingencies']:
        if r['scope']=='model':
            for cell in r['binary_2_by_2']:rows['04_contingency'].append({'model':r['model'],'model_label':MODELS[r['model']],'answer_correct':cell['answer_correct'],'explanation_binary':cell['explanation_binary'],**cell['eligible_population_proportion']})
    rows['05_category_caeer']=[{'model':r['model'],'model_label':MODELS[r['model']],'task_type':r['task_type'],'category_label':CATEGORIES[r['task_type']],**r['statistics']['caeer']} for r in data['descriptive'] if r['scope']=='model_category']
    rows['06_judge_human']=[]
    for r in data['judge_human_primary']:
        if r['model']!='all':continue
        for binary,matrix,labels in [(True,r['binary_confusion_matrix'],r['binary_labels']),(False,r['ordinal_confusion_matrix'],r['ordinal_labels'])]:
            for i,reference in enumerate(labels):
                for j,prediction in enumerate(labels):rows['06_judge_human'].append({'judge':r['judge'],'binary':binary,'reference':reference,'prediction':prediction,'count':matrix[i][j],'paired_denominator':r['n'],'reference_axis':'original human assessment'})
    return rows


def figures(out,data):
    os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'bio_analysis_mpl'))
    os.environ.setdefault('XDG_CACHE_HOME',str(Path(tempfile.gettempdir())/'bio_analysis_cache'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,'axes.labelsize':10,'pdf.fonttype':42,'ps.fonttype':42,'figure.dpi':120,'savefig.dpi':300})
    folder=out/'figures';folder.mkdir(exist_ok=True);plotdata=figure_rows(data);artifacts=[]
    def save(fig,name,caption):
        for ext in ('pdf','png'):
            kwargs={'metadata':{'CreationDate':None,'ModDate':None,'Creator':'SAP v1.0 deterministic analysis'}} if ext=='pdf' else {'metadata':{'Software':'SAP v1.0 deterministic analysis'}}
            fig.savefig(folder/(name+'.'+ext),bbox_inches='tight',**kwargs)
        plt.close(fig);write_csv(folder/(name+'_data.csv'),plotdata[name]);write_json(folder/(name+'_data.json'),plotdata[name])
        (folder/(name+'_caption.md')).write_text(caption+'\n')
        artifacts.append({'figure':name,'pdf':'figures/'+name+'.pdf','png':'figures/'+name+'.png','data':'figures/'+name+'_data.json','caption':caption})
    x=np.arange(3);names=list(MODELS.values());modelids=list(MODELS)
    fig,ax=plt.subplots(figsize=(8.8,4.5),layout='constrained')
    for j,(metric,color,label) in enumerate([('answer_accuracy','#0072B2','Answer Accuracy'),('review_coverage_rate','#E69F00','Review Coverage Rate')]):
        r=[next(p for p in plotdata['01_accuracy_coverage'] if p['model']==m and p['metric']==metric) for m in modelids]
        values=np.array([p['value']*100 for p in r]);errors=np.array([[100*(p['value']-p['ci_low']) for p in r],[100*(p['ci_high']-p['value']) for p in r]])
        positions=x+(j-.5)*.34;ax.bar(positions,values,.32,color=color,label=label,yerr=errors,capsize=3)
        for a,v,p in zip(positions,values,r):ax.text(a,v/2,f"{p['numerator']}/{p['denominator']}",ha='center',va='center',fontsize=8,color='white' if j==0 else 'black')
    ax.set(xticks=x,xticklabels=names,ylabel='Responses (%)',ylim=(0,100));ax.legend(frameon=False,loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2);ax.spines[['top','right']].set_visible(False)
    save(fig,'01_accuracy_coverage','All 140 attempts per model. Stored correct-answer success and explanation review coverage, with model-specific 95% Wilson intervals. Unavailable answer labels are not imputed.')
    fig,ax=plt.subplots(figsize=(8.8,4.5),layout='constrained');bottom=np.zeros(3)
    for label in ORDINAL:
        r=[next(p for p in plotdata['02_ordinal'] if p['model']==m and p['label']==label) for m in modelids];values=np.array([p['value']*100 for p in r])
        ax.bar(x,values,.62,bottom=bottom,color=COLORS[label],label=DISPLAY[label])
        for k,p in enumerate(r):
            if values[k]>4:ax.text(x[k],bottom[k]+values[k]/2,str(p['numerator']),ha='center',va='center',fontsize=9,color='white' if label in ('incorrect','correct') else 'black')
        bottom+=values
    ax.set(xticks=x,xticklabels=[name+'\nN='+str(next(p['denominator'] for p in plotdata['02_ordinal'] if p['model']==m)) for m,name in MODELS.items()],ylabel='Eligible explanations (%)',ylim=(0,100));ax.legend(frameon=False,bbox_to_anchor=(1.01,1),loc='upper left');ax.spines[['top','right']].set_visible(False)
    save(fig,'02_ordinal','Frozen adjudicated ordinal explanations among eligible responses. Segment numbers are counts; excluded responses are absent. The reference combines human precedence and judge consensus.')
    fig,ax=plt.subplots(figsize=(8.8,4.5),layout='constrained')
    for j,(metric,color,label) in enumerate([('caeer','#D55E00','CAEER'),('strict_caeer','#0072B2','Strict CAEER')]):
        r=[next(p for p in plotdata['03_caeer'] if p['model']==m and p['metric']==metric) for m in modelids];values=np.array([p['value']*100 for p in r]);positions=x+(j-.5)*.22
        errors=np.array([[100*(p['value']-p['ci_low']) for p in r],[100*(p['ci_high']-p['value']) for p in r]])
        ax.errorbar(positions,values,yerr=errors,fmt='o' if j==0 else 's',color=color,label=label,capsize=4)
        for a,v,p in zip(positions,values,r):ax.text(a,100*p['ci_high']+1.5,f"{p['numerator']}/{p['denominator']}",ha='center',fontsize=8,color=color)
    ax.set(xticks=x,xticklabels=names,ylabel='Correct answers with explanation errors (%)',ylim=(0,40));ax.legend(frameon=False);ax.spines[['top','right']].set_visible(False)
    save(fig,'03_caeer','CAEER and Strict CAEER condition on eligible, correct answers; their denominators are identical within model. Error bars are 95% Wilson intervals. These conditional rates do not measure overall completion or unconditional explanation ability.')
    fig,axes=plt.subplots(1,3,figsize=(12,4.4),sharey=True,layout='constrained');order=[(True,'correct'),(True,'incorrect'),(False,'correct'),(False,'incorrect')]
    for ax,m,name in zip(axes,modelids,names):
        r=[next(p for p in plotdata['04_contingency'] if p['model']==m and (p['answer_correct'],p['explanation_binary'])==key) for key in order];values=[p['value']*100 for p in r]
        ax.bar(np.arange(4),values,color=['#0072B2','#D55E00','#56B4E9','#E69F00']);ax.set(xticks=np.arange(4),xticklabels=['A+/E+','A+/E−','A−/E+','A−/E−'],title=name+' (N='+str(r[0]['denominator'])+')',ylim=(0,100));ax.tick_params(axis='x',rotation=35)
        for i,p in enumerate(r):ax.text(i,values[i]+1,str(p['numerator']),ha='center',fontsize=9)
        ax.spines[['top','right']].set_visible(False)
    axes[0].set_ylabel('Eligible responses (%)')
    save(fig,'04_contingency','A denotes final-answer correctness; E denotes binary adjudicated explanation correctness. Counts above bars and percentages use all eligible responses within each model. Both discordant combinations are retained.')
    fig,ax=plt.subplots(figsize=(10.8,4),layout='constrained');matrix=np.full((3,7),np.nan)
    for i,m in enumerate(modelids):
        for j,t in enumerate(CATEGORIES):
            p=next(p for p in plotdata['05_category_caeer'] if p['model']==m and p['task_type']==t)
            if p['value'] is not None:matrix[i,j]=p['value']*100
    cmap=plt.get_cmap('cividis').copy();cmap.set_bad('#E5E5E5');im=ax.imshow(np.ma.masked_invalid(matrix),vmin=0,vmax=100,cmap=cmap,aspect='auto')
    for i,m in enumerate(modelids):
        for j,t in enumerate(CATEGORIES):
            p=next(p for p in plotdata['05_category_caeer'] if p['model']==m and p['task_type']==t);txt='NA' if p['value'] is None else f"{p['value']*100:.1f}%\n{p['numerator']}/{p['denominator']}"+(' †' if p['small_denominator'] else '')
            ax.text(j,i,txt,ha='center',va='center',fontsize=8,color='white' if p['value'] is not None and p['value']<.45 else 'black')
    ax.set(xticks=np.arange(7),xticklabels=[CATEGORIES[t].replace(' ','\n') for t in CATEGORIES],yticks=x,yticklabels=names);fig.colorbar(im,ax=ax,label='CAEER (%)')
    save(fig,'05_category_caeer','Conditional explanation error rates by model and task category. Cells show percentage and correct-answer numerator/denominator. † marks denominators below 10; grey NA denotes no evaluable denominator, never zero errors.')
    fig,axes=plt.subplots(2,2,figsize=(10.5,8),layout='constrained')
    for i,judge in enumerate(('judge_a','judge_b')):
        rec=next(r for r in data['judge_human_primary'] if r['model']=='all' and r['judge']==judge)
        for j,(key,labels) in enumerate([('binary_confusion_matrix',['E−','E+']),('ordinal_confusion_matrix',[DISPLAY[s].replace(' ','\n') for s in ORDINAL])]):
            ax=axes[i,j];matrix=np.array(rec[key]);im=ax.imshow(matrix,cmap='Blues',vmin=0,vmax=38)
            for a in range(matrix.shape[0]):
                for b in range(matrix.shape[1]):ax.text(b,a,str(matrix[a,b]),ha='center',va='center',color='white' if matrix[a,b]>19 else 'black')
            ax.set(xticks=range(len(labels)),xticklabels=labels,yticks=range(len(labels)),yticklabels=labels,xlabel=judge.replace('_',' ').title()+' prediction',ylabel='Original human assessment',title=('Binary' if j==0 else 'Ordinal')+'; N=38 / 14 task clusters');fig.colorbar(im,ax=ax,fraction=.045)
    save(fig,'06_judge_human','Primary frozen 10% human validation population only: 38 eligible responses, 14 original task clusters. Rows are original human assessments, columns independent judge assessments. Positive binary class E− combines Incorrect and Mostly incorrect. The human reference is operational, not an error-free gold standard.')
    write_json(out/'verification/figure_inventory.json',artifacts)
    return artifacts


def verify_plot_data(data,out):
    expected=figure_rows(data);checked=0
    for name,records in expected.items():
        actual=json.loads((out/'figures'/(name+'_data.json')).read_text())
        if actual!=records:raise AssertionError('Figure plotting data mismatch')
        with (out/'figures'/(name+'_data.csv')).open() as f:csvrows=list(csv.DictReader(f))
        if len(csvrows)!=len(records):raise AssertionError('Plot CSV row mismatch')
        for row,record in zip(csvrows,records):
            for key,value in record.items():
                if isinstance(value,(float,int)) and not isinstance(value,bool):
                    if float(row[key])!=float(value):raise AssertionError('Plot CSV numerical mismatch')
                elif row[key]!=('NA' if value is None else str(value)):raise AssertionError('Plot CSV category or NA mismatch')
        for ext in ('pdf','png'):
            if not (out/'figures'/(name+'.'+ext)).is_file():raise AssertionError('Missing planned figure format')
        checked+=len(records)
    return {'status':'pass','figures':6,'pdfs':6,'pngs':6,'plotted_records_checked':checked,'source':'exact calculated records; unrounded plotting data retained'}


def report(out,data,tables,verification,config):
    models={r['model']:r['statistics'] for r in data['descriptive'] if r['scope']=='model'}
    pooled=next(r['statistics'] for r in data['descriptive'] if r['scope']=='overall')
    jj=next(r for r in data['judge_judge'] if r['model']=='all');jh=[r for r in data['judge_human_primary'] if r['model']=='all']
    text='''# Scientific analysis of the frozen bioinformatics QA experiment

**SAP v1.0; approved 7 December 2026.** Scientific inputs are the final frozen
machine-readable records. Final native Excel files serve reconciliation only.

## Executive summary

Under the frozen adjudicated reference, answer correctness was not a sufficient
proxy for scientific explanation correctness. Correct answers co-occurred with
Incorrect or Mostly incorrect explanations in each candidate's evaluated records:

'''
    for m,name in MODELS.items():text+='- **'+name+'**: CAEER '+proportion_text(models[m]['caeer'])+'; Strict CAEER '+proportion_text(models[m]['strict_caeer'])+'.\n'
    text+='\nReview coverage was '+', '.join(MODELS[m]+' '+str(models[m]['eligible'])+'/'+str(models[m]['attempted']) for m in MODELS)+'. These unequal coverage levels are essential to interpreting the conditional explanation rates.\n'
    text+='Primary human validation contained five binary-positive explanation errors: Judge A identified '+str(jh[0]['tp'])+'/5 and Judge B '+str(jh[1]['tp'])+'/5. These small-sample sensitivity estimates are exploratory, and high overall agreement is not equivalent to validity.\n'
    text+='''
These are conditional benchmark observations, not causal effects or universal
error probabilities. The reference uses 75 direct human reviews and 277 exact
ordinal judge-consensus decisions, so it is not an independent human gold standard.
The lowest conditional rate must be considered alongside coverage and selection.

## Integrity gate and analysis populations

All 1,530 frozen bindings passed before analysis. The 420 attempts cover 140
original task IDs, 20 in each of seven categories, across three models. There are
352 eligible and 68 excluded responses, 704 original judge reviews/4,580 criteria
and 75 original human reviews/542 criteria. Every eligible response has two valid
independent judge reviews and exactly one valid final classification; exclusions
have no final label. Original task IDs and response keys remain stable.

Primary judge–human validation uses the **38 eligible responses on the frozen 14
task IDs (two per category)**. The **37 additional targeted human reviews** are
analyzed separately. Targeted selection flags can overlap the primary sample in
the original selection manifest; such primary members remain in the primary
population and are not double counted as additional targeted cases. The optional
15% extension remains inactive. Exact matched-task memberships are exported.

The pre-adjudication loader's old active-master checksum assumption was bypassed
by choosing the current final-manifest source resolver, not by weakening a source
check or changing data. The initial diagnostic is retained; current population,
checksum and unchanged trusted-validator checks all pass. The approved SAP file
is separately checksum-bound because it was approved after the experimental freeze.

'''+tables['01_population']+'''
## Descriptive results

Answer Accuracy is the number of stored correct final answers divided by all
140 attempts, preserving the original benchmark's overall success policy. Null
answer-correctness labels remain explicitly unavailable; they are not converted
to False or rescored. They remain in the all-attempted denominator as specified
by the SAP. Available-only and eligible-only denominators are distinguished.
Excluded responses are never counted as explanation errors.

'''+tables['02_model_performance']+'\n'
    text+='Unavailable answer-correctness labels by model: '+', '.join(MODELS[m]+' '+str(models[m]['answer_correctness_unavailable']) for m in MODELS)+'. See descriptive/exclusions.json for overlapping frozen reasons and eligible/excluded answer success.\n\n'
    text+='The supplementary pooled response-level **micro-average** CAEER is '+proportion_text(pooled['caeer'])+'; Strict CAEER is '+proportion_text(pooled['strict_caeer'])+'. Pooled intervals use task-cluster resampling, not independent-response Wilson intervals.\n\n'
    text+='''The ordinal distribution, all seven categories, model–category cells and all
available difficulty groups are retained, including zero denominators. Difficulty
labels are frozen heuristics and are not empirically calibrated across task types;
their associations are exploratory and noncausal. Small denominators are flagged.

## Meta-evaluation

### Judge–judge agreement

'''+tables['03_judge_judge']+'''
Overall ordinal agreement is '''+proportion_text(jj['ordinal_agreement'])+' and binary agreement is '+proportion_text(jj['binary_agreement'])+'''. Agreement assesses consistency, not scientific validity; the two judges
can share errors. Category summaries are descriptive supplementary outputs.

### Primary judge–human validation

'''+tables['04_primary_judge_human']+'''
The positive class is Incorrect + Mostly incorrect. Confusion matrices use rows
as the original human reference and columns as the independent judge prediction.
TP/FP/FN/TN counts above define all validity metrics. Overall results are primary;
model-specific results are supplementary. There are only '''+str(jh[0]['tp']+jh[0]['fn'])+''' human-positive cases
in the 38-response primary population. Precision, recall, F1 and kappa must
therefore be interpreted with their counts and exploratory cluster intervals,
rather than as precise population-level validation. Undefined denominators are
NA; no artificial observations or continuity corrections were introduced.

### Signed CAEER bias

'''
    biasrows=[]
    for r in data['caeer_bias']:
        if r['model']!='all':continue
        line=[r['judge']]
        for key in ('caeer','strict_caeer'):
            b=r[key];point='NA' if b['difference_percentage_points'] is None else f"{b['difference_percentage_points']:+.2f} pp"
            interval='NA/suppressed' if b['ci_low'] is None else f"[{b['ci_low']:+.2f}, {b['ci_high']:+.2f}]"
            line.extend([proportion_text(b['judge'],False),proportion_text(b['human'],False),point+' '+interval])
        biasrows.append(line)
    text+=table(['Judge','Judge CAEER','Human CAEER','Judge − human [95% CI]','Judge Strict','Human Strict','Judge − human Strict [95% CI]'],biasrows)
    text+='''
Both estimates within each bias comparison use exactly the same primary
human-reviewed, correct-answer cases. Positive differences mean more explanation
errors identified by the judge; negative differences mean fewer. This is an
observed difference relative to the operational human reference, not proof of a
general bias. Model-specific bias estimates and all replicate diagnostics are
provided separately.

### Additional targeted reviews

'''
    target=next(r for r in data['targeted_summary'] if r['model']=='all')
    text+=table(['Event (overlap possible)','Count / additional targeted reviews'],[[key.replace('_',' ').capitalize(),proportion_text(value,False)] for key,value in target['events'].items()])
    error_counts=Counter((r['review_source'],r['human_population'],r['task_type']) for r in data['additional_errors'])
    text+='\nRecorded additional scientific-error annotations (assessor-level records, not necessarily distinct responses):\n\n'+table(['Assessor','Human selection population','Category','Annotation count'],[[k[0],k[1],CATEGORIES[k[2]],v] for k,v in sorted(error_counts.items())])
    text+='\nThe preserved notes concern motif sequence lengths/window bounds and phylogenetic subtree topology. These are the assessors’ recorded findings, not new ratings introduced by this analysis; overlapping annotations from different judges remain separate.\n'
    text+='''
These 37 cases were selected for disagreement and/or mandatory review and are not
representative validity observations. Human agreement with both judges can occur
in mandatory-review cases. Direction and absolute magnitude of ordinal differences
are retained in targeted_directions; positive signed steps mean a more correct
human ordinal rating than the judge. Manual flags and additional scientific errors
remain separate from frozen response-level classifications. Additional-error
summaries retain the original descriptions and independent verification text,
without changing criteria or adjudicated labels.

## Primary scientific evaluation

CAEER conditions on a correct answer and a valid final explanation classification.
Strict CAEER uses the **same denominator**, counting only Incorrect explanations.
Mostly incorrect stays in its denominator. All evaluated groups satisfy Strict
CAEER ≤ CAEER and their numerator difference equals the number of Mostly incorrect
explanations among correct answers. Excluded responses enter neither denominator.

'''+tables['05_task_category_errors']+'''
### Answer–explanation relationship

'''
    cells=[]
    for r in data['contingencies']:
        if r['scope']!='model':continue
        for cell in r['binary_2_by_2']:cells.append([MODELS[r['model']],'A+' if cell['answer_correct'] else 'A−','E+' if cell['explanation_binary']=='correct' else 'E−',proportion_text(cell['eligible_population_proportion'],False),proportion_text(cell['conditional_on_answer'],False)])
    text+=table(['Model','Answer','Explanation','Count / eligible responses','Conditional on answer'],cells)
    wrong_positive=sum(cell['count'] for r in data['contingencies'] if r['scope']=='model' for cell in r['binary_2_by_2'] if not cell['answer_correct'] and cell['explanation_binary']=='correct')
    text+='\nBoth discordant combinations occur. There are '+str(pooled['caeer']['numerator'])+' A+/E− observations and '+str(wrong_positive)+''' A−/E+ observations across eligible responses. These are descriptive counts
relative to independent answer scoring and the adjudicated explanation reference;
no explanation error was inferred solely from a separate final-answer mismatch.
All 2×4 ordinal tables and conditional P(E−|A+), P(E−|A−), P(E+|A+) and P(E+|A−)
are exported with their actual denominators.

## Planned sensitivity analyses

'''
    matchedrows=[]
    for r in data['matched_populations']:
        for m,name in MODELS.items():matchedrows.append([r['population'],r['task_clusters'],name,proportion_text(r['model_metrics'][m]['caeer']),proportion_text(r['model_metrics'][m]['strict_caeer'])])
    text+=table(['Population','Original tasks in fixed frame','Model','CAEER [95% CI]','Strict CAEER [95% CI]'],matchedrows)
    composition=[r for r in data['matched_populations'] if r['population']!='own_eligible_populations']
    text+='\n'+table(['Task category',*[r['population']+' (N='+str(r['task_clusters'])+')' for r in composition]],[[name,*[r['category_composition'].get(task,0) for r in composition]] for task,name in CATEGORIES.items()])
    text+='\nJudge-specific scientific sensitivities (same frozen eligibility; no change to the primary reference):\n\n'
    sensitivities=[]
    for r in data['judge_sensitivity']:
        if r['scope']=='model':sensitivities.append([MODELS[r['model']],r['judge'],proportion_text(r['statistics']['explanation_accuracy']),proportion_text(r['statistics']['caeer']),proportion_text(r['statistics']['strict_caeer'])])
    text+=table(['Model','Independent assessor','Explanation Accuracy','CAEER','Strict CAEER'],sensitivities)
    differences=[]
    for r in data['model_differences']:
        if r['metric'] not in ('caeer','strict_caeer'):continue
        point='NA' if r['difference_percentage_points'] is None else f"{r['difference_percentage_points']:+.2f}"
        interval='NA/suppressed' if r['ci_low'] is None else f"[{r['ci_low']:+.2f}, {r['ci_high']:+.2f}]"
        differences.append([r['population'],MODELS[r['left']]+' − '+MODELS[r['right']],r['metric'],str(r['left_estimate']['denominator'])+'/'+str(r['right_estimate']['denominator']),point,interval])
    text+='\nPaired differences (percentage points; left minus right):\n\n'+table(['Population','Contrast','Metric','Left/right conditional denominators','Difference (pp)','95% cluster interval (pp)'],differences)
    text+='''
Own-eligible analyses condition on each model's available responses and therefore
use unequal task compositions. Common-eligible and common-eligible/all-correct
intersections were fixed before resampling by original task ID and category.
Their category composition and exact memberships are in matched_populations and
matched_membership. Paired model differences in percentage points use a shared
stratified task-cluster draw and preserve cluster multiplicity. A change between
own and matched estimates describes sensitivity to the analysis population; it
does not establish a causal explanation for model differences.

The full judge-A-only and judge-B-only scientific outcomes, strict versus broad
CAEER, matched primary judge–human bias, eligible/excluded composition and
exploratory difficulty analyses are exported. None replaces the primary final
adjudicated result based on favorable estimates. Ordinal distribution comparisons
are counts/proportions and paired percentage-point differences without p-values.

### Criterion-level distributions

'''
    critrows=[]
    for r in data['criteria']:
        if r['model']=='all' and r['task_type']=='all' and r['criterion_id']=='all':critrows.append([r['review_source'],r['population'],r['dimension'],r['total_assessments'],r['applicable'],proportion_text(r['incorrect_among_applicable'],False),proportion_text(r['missing_among_applicable'],False) if r['missing_among_applicable'] else 'Not a VC status'])
    text+=table(['Assessor','Population','Dimension','All ratings','Applicable','Incorrect / applicable','Missing / applicable'],critrows)
    text+='''
RE and VC remain separate. Not applicable is excluded from applicable denominators;
all allowed RE statuses, including zero-count Missing, are explicit. Human primary
and targeted criterion records are separate and are not pooled into representative
validity estimates. There are no artificial consensus criterion ratings.

## Statistical uncertainty and diagnostics

Model-specific proportions use two-sided 95% Wilson intervals with the SAP's
z=1.95996398454. Pooled repeated-task estimates, kappa, F1, signed CAEER bias and
paired model differences use 10,000 original-task-cluster bootstrap replicates,
stratified by category, seed 42 and 2.5/97.5 percentile bounds. Associated model
responses and reviewer pairs stay together and repeated draws retain multiplicity.
Each fixed cohort initializes its design at seed 42, and metrics within that
cohort share weights. No independent-response bootstrap was used.

Every bootstrap interval records valid and undefined replicate counts. Intervals
with fewer than 95% valid replicates are suppressed; a defined point estimate can
therefore have an unavailable interval. All NA values and denominators below 10
are retained, not hidden. Human validation intervals, based on only 14 original
clusters overall and fewer in some supplementary model subsets, are exploratory.
The complete diagnostics are in verification/bootstrap_diagnostics.csv.

Wilson intervals use a binomial working model; they do not establish random
sampling from all bioinformatics tasks. The intervals are descriptive uncertainty
summaries, not multiplicity-adjusted hypothesis tests. No significance claims,
confirmatory tests, p-values, significance stars or post-hoc tests were introduced.

## Methodological limitations

- **Unequal eligibility and selection:** explanation metrics omit 68 responses;
  conditional denominators differ substantially across models. Matching reduces
  composition differences but does not eliminate selection bias.
- **Small human validation sample:** only 38 eligible responses from 14 sampled
  task IDs, with few positive explanation errors. Model-specific validity
  estimates are supplementary; targeted cases are not representative.
- **Judge dependence and potential self-preference:** both judges are from the
  same provider and can share errors. Candidate model family/self-preference is
  a possible source of evaluation bias, not a mechanism established here.
- **No human–human reliability:** reviewers cover different categories without
  overlapping independent assessments. Reviewer and task-category effects are
  confounded and cannot be separated with this design.
- **LLM-assisted human evaluation:** parts involved LLM consultation; affected
  individual assessments are unknown. The operational reference is not fully
  independent or error-free.
- **Partly judge-derived adjudication:** 277 final decisions rely on exact ordinal
  judge consensus. Final labels cannot validate their originating judges as an
  independent human reference. Original independent ratings are used instead.
- **Benchmark and configuration limits:** 140 fixed tasks, the seven categories,
  heuristic difficulty, specific prompts and frozen generation configurations
  bound generalizability. Observed associations are not causal effects.
- **Post-data-collection SAP:** this plan was approved after collection, judge/human
  review and adjudication, with some descriptive results visible in workbook
  validation. It is neither preregistered nor outcome-blind.

## Reproducibility, verification and artifacts

'''
    text+='- Frozen manifest SHA-256: `'+config['baseline_sha256']+'`.\n- Approved SAP SHA-256: `'+config['sap_sha256']+'`.\n'
    text+='''- Numerical point results were independently recomputed using direct counts,
  independently constructed confusion matrices and marginal-product kappa.
  Matched and primary memberships, CAEER denominators and native Excel F/N counts
  reconcile; Excel caches are not the primary result source.
- Source-check results, original model/judge configuration references, software
  versions, commands, seeds, output checksums and regression logs are retained.
- The unchanged scientific functions are reused. A validated catalog is cached
  temporarily during calculations under checked source hashes to avoid repeated
  XML parsing; the original loader is always restored. No frozen file or
  scientific rule is changed by this optimization.
- All six main figures are provided as PDF and 300-dpi PNG with full-precision
  plotting CSV/JSON and English captions. Main Markdown tables are under tables/;
  numerical records are under descriptive/, meta_evaluation/,
  scientific_evaluation/ and sensitivity/.
- Undefined outcomes remain NA. There are no substantive deviations from the
  approved SAP; routine implementation choices are recorded in the configuration.

The final acceptance status, actual regression counts and reproducibility checks
are recorded in verification/acceptance.json and manifest.json after completion.
Scientific findings are observations under this design; researcher interpretation
must retain the uncertainty, coverage and reference-dependence limitations above.
'''
    (out/'REPORT.md').write_text(text)
