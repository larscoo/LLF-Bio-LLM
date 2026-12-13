"""Additional report figures from sealed estimates only; no metric/LLM execution."""
import argparse,csv,hashlib,json,math,os,platform,sys,tempfile
from pathlib import Path
from .analysis_inputs import BASELINE,MODELS,CATEGORIES,verify_bindings
from .analysis_outputs import COLORS,write_json,write_csv,figure_rows

NAMES=('07_accuracy_explanation_coverage','08_category_caeer_annotated')
METRICS=(('answer_accuracy','Answer Accuracy',COLORS['correct']),
         ('explanation_accuracy','Explanation Accuracy',COLORS['mostly correct']),
         ('review_coverage_rate','Review Coverage',COLORS['mostly incorrect']))
STYLE={'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,'axes.labelsize':10,
       'pdf.fonttype':42,'ps.fonttype':42,'figure.dpi':120,'savefig.dpi':300,
       'figure.facecolor':'white','axes.facecolor':'white','savefig.facecolor':'white'}
CAPTIONS={NAMES[0]:'Comparison of answer accuracy, explanation accuracy and review coverage across candidate models. Answer accuracy and review coverage are calculated across all attempted responses, whereas explanation accuracy is conditional on response eligibility. Bar labels show point estimates to two decimal places; no new estimates or uncertainty intervals were calculated.',
NAMES[1]:'Correct-answer explanation error rate (CAEER) by candidate model and bioinformatics task category. Each cell reports the percentage and the corresponding numerator and denominator. The numerator counts eligible, correctly answered responses with Incorrect or Mostly incorrect explanations; the denominator counts eligible, correctly answered responses with any valid final explanation classification. Grey NA cells denote undefined estimates, distinct from observed 0.0%; none of the 21 current estimates is undefined. A dagger marks denominators below 10. These are frozen adjudicated classifications, not an independent human gold standard.'}

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def checked_metric(m):
    n,d,v=m['numerator'],m['denominator'],m['value']
    if type(n) is not int or type(d) is not int or not 0<=n<=d:raise ValueError('Invalid plotted counts')
    if d==0:
        if v is not None:raise ValueError('Zero denominator must remain undefined')
    elif type(v) not in (int,float) or not math.isfinite(v) or not math.isclose(v,n/d,rel_tol=0,abs_tol=1e-15):
        raise ValueError('Unrounded estimate does not reconcile to counts')
    return m

def plot_records(data):
    """Reuse original plotting projection and extend only the requested metric."""
    base=figure_rows({'descriptive':data,'contingencies':[],'judge_human_primary':[]})
    a=[];b=[]
    def unique(seq):
        if len(seq)!=1:raise ValueError('Missing or duplicate source estimate')
        return seq[0]
    for model,label in MODELS.items():
        source=unique([r for r in data if r['scope']=='model' and r['model']==model])
        for metric,display,color in METRICS:
            p=checked_metric(source['statistics'][metric])
            if metric!='explanation_accuracy':assert unique([r for r in base['01_accuracy_coverage'] if r['model']==model and r['metric']==metric])['value']==p['value']
            a.append({'model':model,'model_label':label,'metric':metric,'metric_label':display,
                      'population':'eligible_responses' if metric=='explanation_accuracy' else 'all_attempted_responses',**p})
    for task,category in CATEGORIES.items():
        for model,label in MODELS.items():
            p=unique([r for r in base['05_category_caeer'] if r['model']==model and r['task_type']==task]);checked_metric(p)
            b.append(p)
    return {NAMES[0]:a,NAMES[1]:b}

def heatmap_matrix(records):
    import numpy as np
    matrix=np.full((len(CATEGORIES),len(MODELS)),np.nan)
    for i,task in enumerate(CATEGORIES):
        for j,model in enumerate(MODELS):
            p=[p for p in records if p['model']==model and p['task_type']==task]
            if len(p)!=1:raise ValueError('Missing or duplicate heatmap cell')
            m=checked_metric(p[0]);matrix[i,j]=np.nan if m['value'] is None else m['value']*100
    return matrix

def cell_labels(m):
    checked_metric(m)
    return ('NA',f"{m['numerator']}/{m['denominator']}") if m['value'] is None else (f"{100*m['value']:.1f}%",f"{m['numerator']}/{m['denominator']}"+(' †' if m['denominator']<10 else ''))

def contrast_text(rgba):
    rgb=rgba[:3]
    linear=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    luminance=sum(v*w for v,w in zip(linear,(.2126,.7152,.0722)))
    black=(luminance+.05)/.05;white=1.05/(luminance+.05)
    return ('black',black) if black>=white else ('white',white)

def render(out,plots):
    """Render only existing points; caller supplies already reconciled records."""
    os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'bio_report_figures_mpl'))
    os.environ.setdefault('XDG_CACHE_HOME',str(Path(tempfile.gettempdir())/'bio_analysis_cache'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    import numpy as np
    if out.exists():raise FileExistsError('Figure output already exists: '+str(out))
    out.mkdir(parents=True)
    diagnostics=[]
    with plt.rc_context(STYLE):
        fig,ax=plt.subplots(figsize=(8.8,4.8),layout='constrained')
        y=np.arange(len(MODELS));labels=[]
        for k,(metric,display,color) in enumerate(METRICS):
            rec=[next(p for p in plots[NAMES[0]] if p['model']==m and p['metric']==metric) for m in MODELS]
            if any(p['value'] is None for p in rec):raise ValueError('Unexpected undefined Figure A estimate')
            values=[100*p['value'] for p in rec];positions=y+(k-1)*.24
            bars=ax.barh(positions,values,height=.205,color=color,label=display,zorder=2)
            for bar,v in zip(bars,values):
                labels.append(ax.annotate(f'{v:.2f}%',xy=(v,bar.get_y()+bar.get_height()/2),xytext=(5,0),textcoords='offset points',ha='left',va='center',fontsize=9,annotation_clip=False))
        ax.set(yticks=y,yticklabels=list(MODELS.values()),xlim=(0,100),ylim=(2.5,-.5),xlabel='Responses (%)')
        ax.xaxis.set_major_formatter(PercentFormatter(xmax=100,decimals=0));ax.set_xticks(range(0,101,20))
        ax.spines[['top','right']].set_visible(False)
        ax.legend(frameon=False,loc='lower center',bbox_to_anchor=(.5,1.02),ncol=3,fontsize=9,handlelength=1.5,columnspacing=1.4)
        diagnostics.append(save(fig,out,NAMES[0],plots[NAMES[0]],labels,{'bars':len(ax.patches),'x_limits':list(ax.get_xlim()),'group_order':list(MODELS.values()),'metric_colors':{a:c for a,b,c in METRICS}}))
        plt.close(fig)
        fig,ax=plt.subplots(figsize=(8.8,6.6),layout='constrained')
        matrix=heatmap_matrix(plots[NAMES[1]])
        cmap=plt.get_cmap('cividis_r').copy();cmap.set_bad('#E5E5E5')
        im=ax.imshow(np.ma.masked_invalid(matrix),vmin=0,vmax=100,cmap=cmap,aspect='auto')
        labels=[];contrasts=[]
        for i,task in enumerate(CATEGORIES):
            for j,model in enumerate(MODELS):
                p=next(p for p in plots[NAMES[1]] if p['model']==model and p['task_type']==task)
                percent,count=cell_labels(p);rgba=cmap(im.norm(matrix[i,j])) if p['value'] is not None else matplotlib.colors.to_rgba('#E5E5E5')
                color,contrast=contrast_text(rgba);contrasts.append(contrast)
                labels.extend([ax.text(j,i-.12,percent,ha='center',va='center',color=color,fontsize=11),
                               ax.text(j,i+.18,count,ha='center',va='center',color=color,fontsize=9)])
        ax.set(xticks=np.arange(3),xticklabels=list(MODELS.values()),yticks=np.arange(7),yticklabels=list(CATEGORIES.values()))
        ax.tick_params(axis='both',length=0,pad=8);ax.xaxis.tick_top();ax.spines[:].set_visible(False)
        colorbar=fig.colorbar(im,ax=ax,label='CAEER (%)',fraction=.043,pad=.035)
        colorbar.set_ticks([0,20,40,60,80,100]);colorbar.ax.yaxis.set_major_formatter(PercentFormatter(xmax=100,decimals=0))
        fig.get_layout_engine().set(rect=(0,.045,1,1))
        fig.text(.5,.012,'† Denominator below 10.   Grey NA = undefined; 0.0% = observed zero errors.',ha='center',fontsize=8,color='#333333')
        diagnostics.append(save(fig,out,NAMES[1],plots[NAMES[1]],labels,{'heatmap_shape':list(matrix.shape),'color_scale':[0,100],'colormap':'cividis_r','undefined_cells':int(np.isnan(matrix).sum()),'minimum_cell_text_contrast_ratio':min(contrasts),'category_order':list(CATEGORIES.values()),'model_order':list(MODELS.values())}))
        plt.close(fig)
    return diagnostics

def save(fig,out,name,records,annotations,info):
    fig.canvas.draw();renderer=fig.canvas.get_renderer()
    boxes=[x.get_window_extent(renderer) for x in annotations]
    # Check data annotations for pairwise collisions and document/export bounds.
    overlaps=int(sum(a.overlaps(b) for i,a in enumerate(boxes) for b in boxes[i+1:]))
    if overlaps:raise AssertionError('Overlapping figure annotations')
    for ext in ['pdf','png']:
        meta={'CreationDate':None,'ModDate':None,'Creator':'SAP v1.0 deterministic analysis'} if ext=='pdf' else {'Software':'SAP v1.0 deterministic analysis'}
        fig.savefig(out/(name+'.'+ext),bbox_inches='tight',metadata=meta,facecolor='white')
    write_json(out/(name+'_data.json'),records);write_csv(out/(name+'_data.csv'),records)
    (out/(name+'_caption.md')).write_text(CAPTIONS[name]+'\n')
    return {'figure':name,'annotation_boxes':len(boxes),'annotation_overlaps':overlaps,**info}

def source_check(root):
    source=root/'results/analysis/v1';manifest=read(source/'manifest.json')
    for p,h in manifest['files_sha256'].items():
        if digest(source/p)!=h:raise ValueError('Existing analysis checksum mismatch: '+p)
    baseline=read(root/BASELINE)
    if digest(root/BASELINE)!=manifest['frozen_baseline']['sha256']:raise ValueError('Frozen authority mismatch')
    if digest(root/manifest['approved_sap']['path'])!=manifest['approved_sap']['sha256']:raise ValueError('Approved SAP mismatch')
    if (root/BASELINE).with_suffix('.sha256').read_text().split()[0]!=digest(root/BASELINE):raise ValueError('Frozen detached checksum mismatch')
    count=verify_bindings(root,baseline)
    return {'frozen_bindings':count,'baseline_sha256':digest(root/BASELINE),'analysis_manifest_sha256':digest(source/'manifest.json'),'sap_sha256':manifest['approved_sap']['sha256']}

def reconcile(root,plots):
    """Compare plotted points to independent already-verified output views."""
    source=root/'results/analysis/v1';rates=read(source/'scientific_evaluation/error_rates.json');old=read(source/'figures/05_category_caeer_data.json')
    checked=0
    for p in plots[NAMES[0]]:
        if p['metric']=='review_coverage_rate':
            expected=next(x for x in read(source/'figures/01_accuracy_coverage_data.json') if x['model']==p['model'] and x['metric']==p['metric'])
        else:
            expected=next(x for x in rates if x['model']==p['model'] and x['task_type']=='all' and x['difficulty']=='all')
            # Answer accuracy is descriptive, so use the original figure view.
            expected=(next(x for x in read(source/'figures/01_accuracy_coverage_data.json') if x['model']==p['model'] and x['metric']==p['metric']) if p['metric']=='answer_accuracy' else expected['explanation_accuracy'])
        for k in ['numerator','denominator','value']:assert p[k]==expected[k]
        checked+=1
    for p in plots[NAMES[1]]:
        oldcell=next(x for x in old if x['model']==p['model'] and x['task_type']==p['task_type'])
        rate=next(x for x in rates if x['model']==p['model'] and x['task_type']==p['task_type'] and x['difficulty']=='all')['caeer']
        for k in ['numerator','denominator','value']:assert p[k]==oldcell[k]==rate[k]
        checked+=1
    return {'status':'pass','plotted_estimates_checked':checked,'accuracy_metrics':9,'caeer_cells':21,'caeer_numerators_and_denominators_checked':21,'unrounded_source_values_preserved':True,'undefined_values_replaced_with_zero':False}

def verify_exports(out,plots):
    from PIL import Image
    for name,rec in plots.items():
        assert read(out/(name+'_data.json'))==rec
        with (out/(name+'_data.csv')).open() as f:rs=list(csv.DictReader(f))
        assert len(rs)==len(rec)
        for a,b in zip(rec,rs):
            for k,v in a.items():
                if v is None:assert b[k]=='NA'
                elif type(v) in [int,float]:assert float(b[k])==v
                else:assert b[k]==str(v)
        with Image.open(out/(name+'.png')) as im:
            im.verify()
        with Image.open(out/(name+'.png')) as im:
            assert im.mode=='RGBA' and min(im.size)>1000 and all(abs(x-300)<1 for x in im.info['dpi'])
            assert im.getpixel((0,0))==(255,255,255,255)
        assert (out/(name+'.pdf')).read_bytes().startswith(b'%PDF-')
    return {'status':'pass','plot_json_csv_roundtrip':'pass','pdf_png_pairs':2,'png_dpi':300,'white_background':'pass'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=Path('results/analysis/report_figures_v1'));args=parser.parse_args()
    root=Path(__file__).resolve().parents[1];out=args.output.resolve()
    if out.exists():raise FileExistsError('Refuse to replace any previous figure artifacts')
    # Record all existing analysis files, including earlier qualitative support.
    preserved={str(p.relative_to(root)):digest(p) for p in (root/'results/analysis').rglob('*') if p.is_file()}
    before=source_check(root);plots=plot_records(read(root/'results/analysis/v1/descriptive/descriptive.json'));reconciliation=reconcile(root,plots)
    info=render(out,plots);exports=verify_exports(out,plots)
    for p,h in preserved.items():
        if digest(root/p)!=h:raise AssertionError('Existing analysis file changed: '+p)
    after=source_check(root);assert before==after
    write_json(out/'verification.json',{'status':'pass','source_before':before,'source_after':after,'existing_analysis_files_unchanged':len(preserved),'existing_analysis_sha256':preserved,'reconciliation':reconciliation,'exports':exports,'layout':info,'native_Word_rendering':'Not independently tested; standard white-background PDF/PNG exports','visual_inspection':'Pending explicit visual inspection','statistical_analysis_or_scientific_evaluation_performed':False})
    import matplotlib,numpy
    write_json(out/'manifest.json',{'version':'1.0','purpose':'Additional visualizations of existing verified estimates only','source':before,'source_files_sha256':{p:digest(root/p) for p in ['results/analysis/v1/descriptive/descriptive.json','results/analysis/v1/scientific_evaluation/error_rates.json','results/analysis/v1/figures/01_accuracy_coverage_data.json','results/analysis/v1/figures/05_category_caeer_data.json']},'code_sha256':{str(Path(__file__).relative_to(root)):digest(__file__)},'command':sys.argv,'style':STYLE,'software':{'python':platform.python_version(),'matplotlib':matplotlib.__version__,'numpy':numpy.__version__},'files_sha256':{p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()},'status':'Data/export checks passed; visual inspection and regression checks pending'})
    print(json.dumps({'output':str(out),'reconciliation':reconciliation,'layout':info,'preservation':after},indent=2))

if __name__=='__main__':main()
