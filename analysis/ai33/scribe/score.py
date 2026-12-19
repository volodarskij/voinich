"""Recompute all scores with one vote per position, averaging probabilities over seeds."""
from collections import Counter, defaultdict
import csv, json
from itertools import product
import numpy as np
from prepare import HERE, FOLDS, CHOICES, hide
from net import CONFIGS, CONTROL

def tsv(path,lines):
    with open(path,'w') as stream:
        writer=csv.DictWriter(stream,fieldnames=lines[0].keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(lines)
def getrows(folder):
    with open(folder/'positions.tsv') as stream:
        return list(csv.DictReader(stream,delimiter='\t'))
def baseline(rows, folds, target):
    # Fixed interpolation with empirical tables. Each hierarchy starts from the task prior.
    def keys(r):
        first=int(r['i']=='0')
        condition=(first,r['start'],r['gap'])
        mask=r['mask']
        pre,post=mask.split('*')
        return [(),(r['lang'],),condition,(condition,r['left'][-1:]),(condition,pre[-1:],post[:2]),(condition,mask)]
    keys_all=[[(r['task'],level,k) for level,k in enumerate(keys(r))] for r in rows]
    predictions=np.zeros((len(rows),6))
    major=np.zeros_like(predictions)
    for f in range(4):
        stats=defaultdict(lambda:np.zeros(6))
        for i in np.flatnonzero(folds!=f):
            for k in keys_all[i]:stats[k][target[i]]+=1
        for i in np.flatnonzero(folds==f):
            p=np.array([.5,.5,0,0,0,0] if rows[i]['task']=='0' else [0,0,.25,.25,.25,.25])
            for k,weight in zip(keys_all[i],[2,50,40,25,15,12]):
                counts=stats[k]
                p=(counts+weight*p)/(counts.sum()+weight)
                if k[1]==0:major[i]=p
            predictions[i]=p
    return major,predictions

def flip(delta,q):
    # Exact two-sided Rademacher randomization, preserving all rows from each quire together.
    v=np.array([delta[q==k].sum() for k in np.unique(q)],dtype=np.float64)
    sims=np.array([0.])
    for b in v:sims=np.r_[sims+b,sims-b]
    prob=np.mean(abs(sims)>=abs(v.sum())-1.e-10)
    drops=[(v.sum()-x)/(len(q)-(q==k).sum()) for x,k in zip(v,np.unique(q))]
    return dict(p=round(float(prob),6),wins=int((v>0).sum()),quires=len(v),omit_min=round(min(drops),6),omit_max=round(max(drops),6))
def evaluate(edition):
    folder=HERE/edition
    rows=getrows(folder)
    n=len(rows)
    raw=np.load(folder/'input.npz')
    q=np.array([r['q'] for r in rows])
    assert all(r['q'] in FOLDS[f] for r,f in zip(rows,raw['f']))
    assert len({(r['task'],r['id']) for r in rows})==n
    y=raw['y'].astype(int)
    valid=raw['valid'].astype(bool)
    for r,label in zip(rows,y):
        t=int(r['task'])
        assert hide(r['word'],t)==(r['mask'],label-2*t)
        for k,part in enumerate(CHOICES[t]):
            assert hide(r['mask'].replace('*',part),t)==(r['mask'],k)
    ks=CONFIGS+(CONTROL if edition=='ZL' else [])
    scores={}
    scores['prior'],scores['table']=baseline(rows,raw['f'],y)
    outcomes={}
    arrays={}
    for mode in ks:
        a=np.load(folder/(mode+'.npz'))
        outcomes[mode]=a['y']
        if not mode.endswith('pos'):assert np.array_equal(a['y'],y)
        arrays[mode]=a['v'].astype(float)
        scores[mode]=arrays[mode][:,:,:6].mean(0)
    bits={}
    acc={}
    for m,p in scores.items():
        labels=outcomes.get(m,y)
        assert np.isfinite(p).all() and np.all(p>=0.) and np.allclose(p.sum(1),1) and not p[~valid].any()
        bits[m]=-np.log2(np.maximum(1e-10,p[np.arange(n),labels]))
        acc[m]=p.argmax(1)==labels
    measures=[]
    marginal=[]
    details=[]
    quire=[]
    ab=raw['sp'][:,0,1]
    same=raw['sp'][:,1,1]
    gap=raw['z'][:,4].astype(bool)
    summary={}
    for t,name in enumerate(['kt','prefix']):
        idx=(y>=2)==bool(t)
        conflict=idx&(ab>0)&(same>0)&(ab!=same)
        exact=idx&np.array([int(r['source'])>0 for r in rows])
        sets={'all':idx,'after_gap':idx&gap,'disagree':conflict,'exact':exact,'no_exact':idx&~exact}
        for subset,k in sets.items():
            for m in scores:
                a=bits[m][k]
                b='basepos' if m.endswith('pos') else 'base'
                delta=bits[b][k]-a
                rec=dict(task=name,set=subset,model=m,n=len(a),bits=round(a.mean(),6),
                         accuracy=round(acc[m][k].mean()*100,3),gain=round(delta.mean(),6))
                if subset=='all' and m in ['SPAM','S','P','A','M','Spos','table']:
                    rec.update(flip(delta,q[k]))
                measures.append(rec)
        top=sorted(CONFIGS,key=lambda m:bits[m][idx].mean())
        for letter in 'SPAM':
            pairs=[(u,v) for u in CONFIGS for v in CONFIGS if set(v)==set(('' if u=='base' else u)+letter) and letter not in u]
            assert len(pairs)==8
            ds=np.array([bits[u][idx]-bits[v][idx] for u,v in pairs])
            marginal.append(dict(task=name,block=letter,mean=round(ds.mean(),6),wins=int((ds.mean(1)>0).sum()),minimum=round(ds.mean(1).min(),6),maximum=round(ds.mean(1).max(),6)))
        for key in np.unique(q):
            pick=idx&(q==key)
            quire.append(dict(task=name,q=key,n=pick.sum(),**{m:round(bits[m][pick].mean(),6) for m in scores}))
        summary[name]=dict(total=int(idx.sum()),best=top[0],above_correct=int(((ab==y+1)&conflict).sum()),ordinal_correct=int(((same==y+1)&conflict).sum()),conflicts=int(conflict.sum()))
        for mode in ('M','SPAM'):
            # Expert identities are free to permute. Do not average their IDs across runs.
            rt=arrays[mode][:,:,12:15]
            ent=-(rt*np.log2(rt.clip(1e-10))).sum(-1)
            cond=[]
            for h in range(2):
                for f in range(4):
                    k=idx&(raw['f']==f)
                    avg=rt[h,k].mean(0)
                    cond.append([ent[h,k].mean(),-(avg*np.log2(avg)).sum()-ent[h,k].mean(),*sorted(avg)])
            summary[name][mode+'_route_entropy_MI_sizes']=np.round(np.mean(cond,0),4).tolist()
        for mode in ['P','SPAM']:
            summary[name][mode+'_copy_weights']=np.round(arrays[mode][:,idx,-3:].mean((0,1)),4).tolist()
        for mode in ['base','A','SPAM']:
            pp=arrays[mode].mean(0)
            k=idx&gap
            summary[name][mode+'_gap_on_off']=np.round(np.stack((pp[k,:6].mean(0),pp[k,6:12].mean(0)))[:,2*t:2*t+len(CHOICES[t])],4).tolist()
        for i in np.where(idx)[0]:
            r=rows[i]
            rec=dict(id=r['id'],task=name,q=r['q'],mask=r['mask'],word=r['word'],gap=r['gap'],
                     above=r['above'],ordinal=r['ordinal'],conflict=int(conflict[i]))
            for m in ['table','base','S','P','A','M','SPAM']:
                rec[m]=r['mask'].replace('*',CHOICES[t][scores[m][i].argmax()-2*t])
                rec['p_'+m]=round(scores[m][i,y[i]],4)
            rec['p_options_SPAM']=','.join(str(round(x,5)) for x in scores['SPAM'][i,valid[i]])
            rec['p_switch_SPAM']=','.join(str(round(x,5)) for x in arrays['SPAM'][:,i,6:12].mean(0)[valid[i]])
            details.append(rec)
    for rec in measures:
        for col in ('p','wins','quires','omit_min','omit_max'):rec.setdefault(col,'')
    tsv(folder/'metrics.tsv',measures)
    tsv(folder/'marginal.tsv',marginal)
    tsv(folder/'by_quire.tsv',quire)
    tsv(folder/'answers.tsv',details)
    (folder/'diagnostics.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(edition,summary,flush=True)
if __name__=='__main__':
    for e in ('ZL','IT'):evaluate(e)
