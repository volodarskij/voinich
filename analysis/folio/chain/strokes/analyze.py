from extract import *
from source import load
from math import comb

def analyze():
    rows=load(out/'glyphs.tsv')
    names={'111':'separate','222':'joined','000':'absent'}
    summary=[]
    for g in ('ch','sh'):
        for split in ('all','even','odd'):
            a=[r for r in rows if r['form']==g and (split=='all' or int(r['page'][1:].split('r')[0].split('v')[0])%2==int(split=='odd'))]
            b=[r for r in a if r['clear']=='1' and r['states'] in ('111','222')]
            stats=dict(form=g,split=split,N=len(a),pages=len(set(r['page'] for r in a)),stable_marks=len(b))
            for k,name in names.items():
                group=[r for r in a if r['clear']=='1' and r['states']==k]
                stats[name]=len(group)
                stats[name+'_pages']=len(set(r['page'] for r in group))
            stats['other']=len(a)-len(b)-stats['absent']
            stats['loop']=sum(int(r['loop']) for r in b)
            stats['loop_pages']=len({r['page'] for r in b if int(r['loop'])})
            summary.append(stats)
    write(out/'counts.tsv',summary)
    sh=[r for r in rows if r['form']=='sh' and r['clear']=='1' and r['states'] in ('111','222')]
    for r in sh:r['connected']=int(r['states']=='222')
    metrics=['height','center','angle','connected','loop']
    tests=[]
    rng=np.random.default_rng(42)
    for name in ('opening','initial'):
        for same in (False,True):
            groups=defaultdict(list)
            for r in sh:
                if name=='opening' and int(r['initial']):continue
                if same and not int(r['agree']):continue
                groups[(r['page'],r['opening'] if name=='initial' else '')].append(r)
            pages=defaultdict(list)
            n=0
            for key,rs in groups.items():
                a,b=([r for r in rs if int(r[name])==i] for i in [0,1])
                if not a or not b:continue
                n+=len(rs)
                w=len(a)*len(b)/len(rs)
                means=[np.array([[float(r[m]) for m in metrics] for r in s]).mean(0) for s in (a,b)]
                pages[key[0]].append(w*np.r_[1,means[1]-means[0]])
            t=np.array([np.sum(v,axis=0) for v in pages.values()])
            obs=t.sum(0)[1:]/t[:,0].sum()
            rep=rng.multinomial(len(t),np.full(len(t),1/len(t)),size=4999)@t
            lo,hi=np.quantile(rep[:,1:]/rep[:,:1],[.025,.975],axis=0)
            for m,u,l,h in zip(metrics,obs,lo,hi):tests.append(dict(test=name,agree=int(same),metric=m,N=n,pages=len(t),difference=u,low=l,high=h))
    write(out/'context.tsv',tests)
    stats=[]
    for kind in ['111','222','all']:
        a=[r for r in sh if kind=='all' or r['states']==kind]
        for m in metrics:
            x=[float(r[m]) for r in a]
            stats.append(dict(state=kind,metric=m,N=len(a),mean=np.mean(x),q25=np.quantile(x,.25),median=np.median(x),q75=np.quantile(x,.75)))
    write(out/'geometry.tsv',stats)
if __name__=='__main__':analyze()
