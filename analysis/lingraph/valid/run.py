"""Cross-folio agreement of neighbours at held-out occurrences."""
from pathlib import Path
from collections import Counter, defaultdict
import re, csv, hashlib
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'experts/data'
OUT = HERE.parent / 'out'
EDITIONS = ('ZL','IT')
DRAWS = 19999

def read(ed,part):
    with (DATA / f'{ed}_{part}_gold.tsv').open(encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            x = r['words'].split()
            assert len(x)==len(r['cuts'])+1 and not set(r['cuts'])-set('.,')
            folio = re.fullmatch(r'(f\d+)[rv]\d*',r['id'].split('.')[0])[1]
            for i in range(1,len(x)-1):
                yield x[i],(folio,x[i-1],x[i+1])

def vocabulary():
    tr = [Counter(w for w,_ in read(ed,'train')) for ed in EDITIONS]
    return sorted(w for w in tr[0] if len(w)>=2 and min(c[w] for c in tr)>=12)

def distance(a,b):
    v=list(range(len(b)+1))
    for i,ai in enumerate(a,1):
        u=[i]
        for j,bj in enumerate(b,1):
            u.append(min(u[-1]+1,v[j]+1,v[j-1]+int(ai!=bj)))
        v=u
    return v[-1]

def pairs(x,y):
    # Directly enumerate occurrence pairs to keep the measure auditable.
    n=letters=words=0
    for f,a,b in x:
        for g,c,d in y:
            if f==g:continue
            n+=1
            letters+=int(a[-1]==c[-1])+int(b[0]==d[0])
            words+=int(a==c)+int(b==d)
    assert n>0
    return n,letters/(2*n),words/(2*n)

def nearest(a):
    s=np.array(a,dtype='d',copy=True)
    np.fill_diagonal(s,-np.inf)
    winners=s==s.max(axis=1,keepdims=True)
    return winners/winners.sum(axis=1,keepdims=True)

def random_scores(tie,measure,rng,draws):
    # Applying one permutation to both endpoints preserves incoming degrees.
    i,j=np.nonzero(tie)
    wt=tie[i,j]
    out=np.empty((draws,2))
    for a in range(0,draws,512):
        sl=slice(a,min(a+512,draws))
        p=rng.random((sl.stop-a,len(tie))).argsort(axis=1)
        out[sl]=np.einsum('bec,e->bc',measure[p[:,i],p[:,j]],wt)
    return out

def mutual(mats,k=5):
    out=np.ones_like(mats[0],dtype=bool)
    for a in mats:
        b=-a.copy()
        np.fill_diagonal(b,np.inf)
        m=np.zeros_like(out)
        np.put_along_axis(m,np.argsort(b,axis=1,kind="stable")[:,:k],True,axis=1)
        out &= m & m.T
    return out

def restricted(groups,links,vals,ed,draws):
    rng=np.random.default_rng(3082)
    perm=np.zeros((draws,2))
    edges=n=ng=0
    base=np.zeros(2)
    total=np.zeros(2)
    for key,ids in groups:
        ix=np.ix_(ids,ids)
        graph=links[ix]
        d=graph.sum(axis=1)
        keep=d>0
        if not keep.any():continue
        n+=int(keep.sum())
        ng+=1
        edges+=int(d.sum())//2
        w=graph/np.maximum(d[:,None],1)
        x=vals[ix]
        avg=x.sum(axis=1,keepdims=True)/(len(ids)-1)
        total+=np.einsum("ij,ijk->k",w,x)
        base+=avg[keep].sum(axis=(0,1))
        perm+=random_scores(w,x-avg,rng,draws)
    if n==0:return []
    gap=total-base
    return [dict(ed=ed,metric=m,groups=ng,n=n,edges=edges,base=base[j]/n,net=total[j]/n,gain=gap[j]/n,
                 p=(1+int(np.sum(perm[:,j]>=gap[j]-1e-10)))/(1+draws),draws=draws)
            for j,m in enumerate(["sign","word"])]

def evaluate(ed,words,sim,links,draws=DRAWS):
    occurrences=defaultdict(list)
    for w,t in read(ed,'test'): occurrences[w].append(t)
    eligible=[i for i,w in enumerate(words) if len(occurrences[w])>=5 and
              len({f for f,_,_ in occurrences[w]})>=2]
    n=len(words)
    vals=np.zeros((n,n,2))
    lev=np.zeros((n,n))
    for p,i in enumerate(eligible):
        x=words[i]
        for j in eligible[:p]:
            y=words[j]
            _,c,b=pairs(occurrences[x],occurrences[y])
            vals[i,j]=vals[j,i]=(c,b)
            lev[i,j]=lev[j,i]=-distance(x,y)
    stats=[]
    choices=[]
    for mode in ['ends','all','ends_length']:
        g=defaultdict(list)
        for i in eligible:
            w=words[i]
            key='' if mode=='all' else w[0]+'*'+w[-1]
            if mode=='ends_length':key+='/'+str(len(w))
            g[key].append(i)
        groups=[(key,ids) for key,ids in sorted(g.items()) if len(ids)>=3]
        if mode=='ends':display=restricted(groups,links,vals,ed,draws)
        rng=np.random.default_rng(3082)
        perm=np.zeros((draws,2))
        count=sum(len(ids) for _,ids in groups)
        assert count>0
        baseline=np.zeros(2)
        total=np.zeros(2)
        edit=np.zeros(2)
        for key,ids in groups:
            ix=np.ix_(ids,ids)
            tie=nearest(sim[ix])
            dit=nearest(lev[ix])
            m=vals[ix]
            means=m.sum(axis=1)/(len(ids)-1)
            ref=np.einsum('ij,ijk->ik',dit,m)
            model=np.einsum('ij,ijk->ik',tie,m)
            baseline+=means.sum(axis=0)
            total+=model.sum(axis=0)
            edit+=ref.sum(axis=0)
            perm+=random_scores(tie,m,rng,draws)
            for i,k in enumerate(ids):
                winners=np.flatnonzero(tie[i])
                targets=' '.join(words[ids[j]] for j in winners)
                row=dict(ed=ed,mode=mode,group=key or '*',word=words[k],n=len(occurrences[words[k]]),
                         candidates=len(ids)-1,nearest=targets,similarity=sim[k,ids[winners[0]]])
                for b,suffix in enumerate(('sign','word')):
                    for metric,name in [(means,'base'),(model,'net'),(ref,'edit')]:
                        row[name+'_'+suffix]=metric[i,b]
                choices.append(row)
        for b,metric in enumerate(['sign','word']):
            p=(1+int(np.sum(perm[:,b]>=total[b]-1e-10)))/(1+draws)
            stats.append(dict(ed=ed,mode=mode,metric=metric,eligible=len(eligible),groups=len(groups),n=count,
                base=baseline[b]/count,net=total[b]/count,edit=edit[b]/count,
                gain=(total[b]-baseline[b])/count,p=p,draws=draws))
    return stats,choices,display

def write(name,items):
    with (HERE/name).open('w',encoding='utf8') as f:
        out=csv.DictWriter(f,fieldnames=items[0].keys(),delimiter='\t',lineterminator='\n')
        out.writeheader()
        for row in items:
            out.writerow({k:f'{v:.10g}' if isinstance(v,float) else v for k,v in row.items()})

def main():
    assert hashlib.sha256((HERE/'PLAN.md').read_bytes()).hexdigest()==(HERE/'PLAN.sha256').read_text().split()[0]
    assert hashlib.sha256((HERE/'DISPLAY.md').read_bytes()).hexdigest()==(HERE/'DISPLAY.sha256').read_text().split()[0]
    words=vocabulary()
    assert len(words)==154
    stats=[]
    choices=[]
    shown=[]
    mats={}
    for ed in EDITIONS:
        with np.load(OUT/f'{ed}.npz',allow_pickle=False) as z:
            assert words==list(z['words'].astype(str))
            a=z['sim'].astype('d')
            assert a.shape==(154,154) and np.isfinite(a).all() and np.allclose(a,a.T,atol=1.e-6)
        mats[ed]=a
    links=mutual(list(mats.values()))
    for ed,a in mats.items():
        measures,rows,display=evaluate(ed,words,a,links)
        shown.extend(display)
        stats.extend(measures)
        choices.extend(rows)
    write('display.tsv',shown)
    write('scores.tsv',stats)
    write('choices.tsv',choices)

if __name__=='__main__':main()
