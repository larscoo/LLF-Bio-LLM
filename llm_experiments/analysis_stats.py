"""SAP v1.0 statistics: frozen point metrics and task-cluster uncertainty."""
from collections import Counter
import math
import numpy as np
from . import human_metrics
from dataset_pipeline import rubric_v20 as rubric

ORDINAL=human_metrics.ORDINAL
Z=1.95996398454


def wilson(x,n):
    if n<0 or x<0 or x>n:raise ValueError('Invalid binomial counts')
    if not n:return (None,None)
    p=x/n;z2=Z*Z;center=(p+z2/(2*n))/(1+z2/n)
    half=Z*math.sqrt(p*(1-p)/n+z2/(4*n*n))/(1+z2/n)
    return (0. if x==0 else max(0.,center-half)),(1. if x==n else min(1.,center+half))


def fraction(x,n,*,ci=None):
    return {'numerator':int(x),'denominator':int(n),'value':x/n if n else None,
            'small_denominator':n<10,'ci_low':None,'ci_high':None,'ci_method':None,**(ci or {})}


class ClusterBootstrap:
    """Resample original task IDs within category, retaining all paired rows."""
    def __init__(self,rows,replicates=10000,seed=42):
        categories={}
        for r in rows:
            if r['task_id'] in categories and categories[r['task_id']]!=r['task_type']:raise ValueError('Inconsistent category within task cluster')
            categories[r['task_id']]=r['task_type']
        self.ids=sorted(categories);self.index={k:i for i,k in enumerate(self.ids)}
        self.replicates=replicates;self.seed=seed
        self.weights=np.zeros((replicates,len(self.ids)),dtype=np.int16)
        rng=np.random.default_rng(seed);self.strata={}
        for category in sorted(set(categories.values())):
            ix=np.array([i for i,k in enumerate(self.ids) if categories[k]==category]);n=len(ix)
            draws=rng.integers(0,n,size=(replicates,n))
            np.add.at(self.weights,(np.repeat(np.arange(replicates),n),ix[draws].ravel()),1)
            self.strata[category]=n
        self.clusters=len(self.ids)

    def sum(self,rows,values):
        counts=np.zeros(self.clusters,dtype=np.int64)
        for r,value in zip(rows,values):counts[self.index[r['task_id']]]+=int(value)
        return self.weights@counts

    def ratio(self,rows,numerator,denominator):
        x=self.sum(rows,numerator);n=self.sum(rows,denominator)
        return np.divide(x,n,out=np.full(self.replicates,np.nan),where=n>0)

    def interval(self,values):
        valid=np.asarray(values,dtype=float);valid=valid[np.isfinite(valid)];n=len(valid)
        out={'ci_method':'stratified_task_cluster_bootstrap','bootstrap_replicates':self.replicates,
             'valid_replicates':n,'undefined_replicates':self.replicates-n,'task_clusters':self.clusters,
             'ci_low':None,'ci_high':None,'ci_suppressed':n<.95*self.replicates,
             'small_cluster_count':self.clusters<10,'seed':self.seed}
        if n>=.95*self.replicates:out['ci_low'],out['ci_high']=[float(x) for x in np.quantile(valid,[.025,.975],method='linear')]
        return out

    def confusion(self,rows,pairs,binary=False):
        labels=('incorrect','correct') if binary else ORDINAL;k=len(labels)
        matrix=np.zeros((self.clusters,k*k),dtype=np.int64)
        for r,(a,b) in zip(rows,pairs):
            if binary:a,b=rubric.binary_label(a),rubric.binary_label(b)
            matrix[self.index[r['task_id']],labels.index(a)*k+labels.index(b)]+=1
        return (self.weights@matrix).reshape(self.replicates,k,k)


def proportion(rows,numerator,denominator,*,bootstrap=None,method='wilson'):
    x=sum(numerator);n=sum(denominator)
    if method=='wilson':
        lo,hi=wilson(x,n);ci={'ci_low':lo,'ci_high':hi,'ci_method':'wilson_95'}
    else:ci=bootstrap.interval(bootstrap.ratio(rows,numerator,denominator))
    return fraction(x,n,ci=ci)


def caeer(rows,label_field='final_explanation_classification',*,strict=False,bootstrap=None,method='wilson'):
    eligible=[r for r in rows if r['eligible'] and r.get(label_field) in ORDINAL]
    data=[{'answer_correctness':r['final_answer_correctness'],'explanation_label':r[label_field]} for r in eligible]
    point=rubric.caeer(data,strict=strict)
    den=[r['final_answer_correctness'] is True for r in eligible]
    num=[a and (r[label_field]=='incorrect' if strict else rubric.binary_label(r[label_field])=='incorrect') for r,a in zip(eligible,den)]
    result=proportion(eligible,num,den,bootstrap=bootstrap,method=method)
    if (point['numerator'],point['denominator'],point['value'])!=(result['numerator'],result['denominator'],result['value']):raise AssertionError('Frozen CAEER adapter changed semantics')
    return result


def matrix_kappa(matrix,weighted=False):
    matrix=np.asarray(matrix,dtype=float);scalar=matrix.ndim==2
    if scalar:matrix=matrix[None,:,:]
    k=matrix.shape[-1];n=matrix.sum(axis=(1,2));w=1-np.abs(np.arange(k)[:,None]-np.arange(k)[None,:])/(k-1) if weighted else np.eye(k)
    with np.errstate(divide='ignore',invalid='ignore'):
        observed=np.einsum('bij,ij->b',matrix,w)/n
        expected=np.einsum('bi,ij,bj->b',matrix.sum(axis=2),w,matrix.sum(axis=1))/(n*n)
        values=(observed-expected)/(1-expected)
    values[(n==0)|(np.abs(1-expected)<1e-14)]=np.nan
    return float(values[0]) if scalar else values


def paired_metrics(rows,pairs,*,bootstrap,model_specific=False):
    binary=human_metrics.agreement(pairs,binary=True);ordinal=human_metrics.agreement(pairs,weighting='linear')
    n=len(pairs);bm=binary['confusion_matrix'];om=ordinal['confusion_matrix']
    boot_binary=bootstrap.confusion(rows,pairs,binary=True);boot_ordinal=bootstrap.confusion(rows,pairs)
    totals=boot_binary.sum(axis=(1,2));tp,fn,fp,tn=(int(bm[0][0]),int(bm[0][1]),int(bm[1][0]),int(bm[1][1]))
    def rate(num,den,bootnum,bootden):
        if model_specific:
            lo,hi=wilson(num,den);ci={'ci_method':'wilson_95','ci_low':lo,'ci_high':hi}
        else:ci=bootstrap.interval(np.divide(bootnum,bootden,out=np.full(bootstrap.replicates,np.nan),where=bootden>0))
        return fraction(num,den,ci=ci)
    bd=np.trace(boot_binary,axis1=1,axis2=2);od=np.trace(boot_ordinal,axis1=1,axis2=2)
    result={'n':n,'task_clusters':len({r['task_id'] for r in rows}),'binary_labels':['incorrect','correct'],
        'ordinal_labels':list(ORDINAL),'binary_confusion_matrix':bm,'ordinal_confusion_matrix':om,
        'matrix_orientation':'rows=reference, columns=prediction; positive=incorrect or mostly incorrect',
        'tp':tp,'fp':fp,'fn':fn,'tn':tn,
        'binary_agreement':rate(tp+tn,n,bd,totals),
        'ordinal_agreement':rate(sum(om[i][i] for i in range(4)),n,od,totals),
        'precision':rate(tp,tp+fp,boot_binary[:,0,0],boot_binary[:,0,0]+boot_binary[:,1,0]),
        'recall':rate(tp,tp+fn,boot_binary[:,0,0],boot_binary[:,0,0]+boot_binary[:,0,1])}
    result['binary_accuracy']=dict(result['binary_agreement'])
    bd_f1=2*boot_binary[:,0,0]+boot_binary[:,1,0]+boot_binary[:,0,1]
    f1b=np.divide(2*boot_binary[:,0,0],bd_f1,out=np.full(bootstrap.replicates,np.nan),where=bd_f1>0)
    result['f1']=fraction(2*tp,2*tp+fp+fn,ci=bootstrap.interval(f1b))
    result['f1']['small_denominator']=n<10 or 2*tp+fp+fn<10
    for key,point,values in [('binary_kappa',binary['kappa'],matrix_kappa(boot_binary)),('linear_weighted_ordinal_kappa',ordinal['kappa'],matrix_kappa(boot_ordinal,weighted=True))]:
        result[key]={'value':point,'paired_denominator':n,'small_denominator':n<10,**bootstrap.interval(values)}
    for key,label in [('precision','precision'),('recall','recall'),('f1','f1')]:
        expected=binary['by_label']['incorrect'][label]
        if expected is not None and not math.isclose(result[key]['value'],expected,abs_tol=1e-13):raise AssertionError('Frozen positive-class metric mismatch')
    return result


def common_tasks(rows,*,all_correct=False):
    models=sorted({r['candidate_alias'] for r in rows});sets=[]
    for model in models:sets.append({r['task_id'] for r in rows if r['candidate_alias']==model and r['eligible'] and (not all_correct or r['final_answer_correctness'] is True)})
    return set.intersection(*sets) if sets else set()


def validated_metric_context():
    """Cache only an already validated immutable catalog during a calculation.

    Frozen metric function bodies are reused unchanged. Their repeated catalog
    loader is temporarily served an equal deep copy under the same source byte
    hashes; source metadata changes trigger an immediate checksum check. The
    original function is always restored and both sources checked again on exit.
    No file, aggregation rule, rating, mapping or scientific formula is changed.
    """
    from contextlib import contextmanager
    from copy import deepcopy
    from unittest.mock import patch
    from . import judge_review_runtime as rt
    @contextmanager
    def snapshot():
        paths=(rubric.CATALOG_FILE,rubric.TEMPLATE)
        hashes={p:rt.digest(p) for p in paths}
        catalog=rubric.load_catalog()
        stats={p:(p.stat().st_mtime_ns,p.stat().st_size) for p in paths}
        def cached():
            for p in paths:
                current=(p.stat().st_mtime_ns,p.stat().st_size)
                if current!=stats[p]:
                    if rt.digest(p)!=hashes[p]:raise ValueError('Frozen rubric source changed during calculation')
                    stats[p]=current
            return deepcopy(catalog)
        try:
            with patch.object(rubric,'load_catalog',cached):yield
        finally:
            if any(rt.digest(p)!=hashes[p] for p in paths):raise ValueError('Frozen rubric changed during cached calculation')
    return snapshot()
