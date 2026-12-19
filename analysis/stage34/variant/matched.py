"""Exploratory pairwise matched discrimination in held-out quires.
All comparisons use only same-stratum triplets of target and both reference endings.
"""
from suffix import *
def auc(x,y):
    # Normalize floating roundoff when conditioning removes common factors.
    d=np.array(x)[:,None]-np.array(y)[None,:]
    return np.mean((d>1e-8)+.5*(np.abs(d)<=1e-8))
def compare(rows,tag):
    cases=[r for r in rows if r.end and r.c in ['m','g','r','l','n','in','iin','y','s','d','other']]
    predict=fit(rows,cases,classes,prior_extra=extra)
    x=np.zeros((len(cases),len(classes)))
    for q in sorted({r.q for r in cases}):
        ix=np.array([r.q==q for r in cases])
        x[ix]=np.log2(predict(q)[ix])
    output=[]
    for t,a,b in [('m','r','l'),('m','r','iin'),('m','l','iin'),('m','r','in'),('m','n','in'),('m','in','iin'),
                  ('g','y','s'),('g','y','d'),('g','y','other')]:
        for spec in ['basic','hand','prefix','prefix_len']:
            groups=defaultdict(lambda: defaultdict(list))
            for i,r in enumerate(cases):
                if r.c not in [t,a,b]:continue
                key=(r.q,r.end,r.hand if spec!='basic' else '-')
                if spec.startswith('prefix'):key+=(r.stem[-1],)
                if spec=='prefix_len':key+=(len(r.stem),)
                groups[key][r.c].append(x[i,classes.index(a)]-x[i,classes.index(b)])
            used=[]
            for key,vals in groups.items():
                target,left,right=vals[t],vals[a],vals[b]
                if not target or not left or not right:continue
                used.append(dict(q=key[0],prefix=key[3] if len(key)>3 else 'none',nt=len(target),na=len(left),nb=len(right),
                                 AB=auc(left,right),AT=auc(left,target),TB=auc(target,right)))
            if not used:continue
            for filt in ['ALL','equal_q','nonT']+(['a','o','i'] if t=='m' and spec.startswith('prefix') else []):
                rs=[v for v in used if filt in ['ALL','equal_q'] or (filt=='nonT' and v['q']!='T') or v['prefix']==filt]
                if not rs:continue
                weights=np.array([r['nt'] for r in rs],float)
                qs=sorted(set(r['q'] for r in rs))
                if filt=='equal_q':
                    for q in qs:
                        iq=np.array([r['q']==q for r in rs])
                        weights[iq]/=weights[iq].sum()
                perf={k:np.average([v[k] for v in rs],weights=weights) for k in ('AB','AT','TB')}
                output.append(dict(dataset=tag,target=t,A=a,B=b,strata=spec,subset=filt,
                                   n_target=sum(v['nt'] for v in rs),n_A=sum(v['na'] for v in rs),n_B=sum(v['nb'] for v in rs),
                                   n_quire=len(qs),**perf))
    return output
if __name__=='__main__':
    out=[]
    for label,book,join in [('ZL','ZL',False),('IT','IT',False),('ZLjoin','ZL',True)]:
        rows=list(expand(tokens(book,join)))
        out+=compare(rows,label)
    write(HERE/'matched.tsv',out)
