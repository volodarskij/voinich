"""Test a fixed order without using the later Latin-script inscriptions."""
import numpy as np
from math import lcm
from core import *
N=19999
def paths(n):
    # Every effect of relative rotation is represented. Midpoints can be
    # absorbed into phase. Only phases in 1/lcm(n,12) can change a bin.
    L=lcm(n,12)
    phases=[(i,d) for d in (1,-1) for i in range(L)]
    path=np.array([[(i+d*j*(L//n))%L//(L//12) for j in range(n)] for i,d in phases])
    assert len(path)==len(set(map(tuple,path)))
    return phases,path
def compare(src,z):
    vals=np.zeros((2,len(src),10))
    hits=[]
    for i,(a,w) in enumerate(src):
        if '?' in w:continue
        fragments=sorted({w[b:e] for b in range(len(w)) for e in range(b+1,len(w)+1)},key=lambda s:(-len(s),s))
        for j,dd in enumerate(z):
            strings='?'.join(map(flat,dd.values()))
            vals[0,i,j]=int(w in strings)
            vals[1,i,j]=next((len(p)/len(w) for p in fragments if p in strings),0)
            if vals[0,i,j]:
                for target,s in dd.items():
                    v=flat(s)
                    for m in re.finditer('(?='+w+')',v):
                        k=m.start()
                        ind=[n for n,c in enumerate(s) if c not in '.,']
                        b,e=ind[k],ind[k+len(w)-1]+1
                        kind=('full' if b==0 and e==len(s) else 'whole' if (b==0 or s[b-1]=='.') and (e==len(s) or s[e]=='.') else 'part')
                        hits.append((a,w,SIGNS[j],target,k+1,kind,s[max(0,b-8):b]+'['+s[b:e]+']'+s[e:e+8]))
    vals[1]-=vals[1].mean(axis=1,keepdims=True)
    return vals,hits
def design(X,valid,path,start=0,stop=10):
    # Linear score on 10x10 permutations. Include every surviving label once.
    H=np.eye(12)[path][:,:,start:stop]
    denom=H.sum(axis=2)@valid
    assert denom.min()>0
    return np.einsum('pnb,nc->pbc',H,X[:,start:stop])/denom[:,None,None],denom
def score(W,perms):
    out=np.zeros((len(W),len(perms)))
    for j in range(W.shape[1]):out+=W[:,j,perms[:,j]]
    return out
def random_orders(n,rng):
    mat=np.tile(np.arange(10),(n+1,1))
    mat[1:]=rng.permuted(mat[1:],axis=1)
    return mat
def best(x):
    return np.where(x>=x.max()-1e-11)[0]
def pvalue(x):
    return np.mean(x>=x[0]-1e-11)
def stats(x):
    return (x[0],x[1:].mean(),np.quantile(x[1:],.95),pvalue(x))
def run():
    rng=np.random.default_rng(4081612)
    perms=random_orders(N,rng)
    out=[]; grids=[]; exact=[]; each=[]; test=[]; held=[]; compare_ed=[]; sims=[]
    for ed in FILES:
        z=zodiac(data(ed));d=data(ed)
        for si,series in enumerate(SERIES):
            src=source(d,series)
            valid=np.array(['?' not in x for _,x in src])
            phases,path=paths(len(src))
            vals,hits=compare(src,z)
            for row in hits:exact.append((ed,series,*row))
            for i,(a,w) in enumerate(src):
                for j in range(10):
                    each.append((ed,series,a,w,int(valid[i]),SIGNS[j],int(vals[0,i,j]),vals[1,i,j]))
            for f,typ in enumerate(['full','part']):
                X=vals[f]
                W,den=design(X,valid,path)
                S=score(W,perms)
                maxima=S.max(axis=0)
                pick=best(S[:,0])
                row=(ed,series,typ,len(src),sum(valid),len(path),len(pick),*stats(maxima))
                out.append(row)
                sims.append(maxima)
                tr,train_n=design(X,valid,path,0,5)
                te,test_n=design(X,valid,path,5,10)
                tr0=tr.trace(axis1=1,axis2=2)
                ix=best(tr0)
                # Rerank the five withheld sign blocks with training orientation frozen.
                import itertools
                held_orders=np.array(list(itertools.permutations(range(5))))
                h=score(te[ix],held_orders).mean(axis=0)
                held.append((ed,series,typ,len(ix),tr0.max(),h[0],h.mean(),h.max(),int(np.sum(h>=h[0]-1e-11))))
                test.append(h)
                if ed=='ZL':compare_ed.append((series,typ,pick))
                else:
                    series0,typ0,pi=compare_ed[si*2+f]
                    assert (series,typ)==(series0,typ0)
                    out[-1]=(*row,len(set(pi)&set(pick)),S[pi,0].mean())
                for r,(phase,di) in enumerate(phases):
                    grids.append((ed,series,typ,r,phase,lcm(len(src),12),di,int(den[r]),S[r,0],int(r in pick),int(r in ix),
                        ' '.join(SIGNS[k] if k<10 else '-' for k in path[r])))
            del S
        for j,typ in enumerate(('full','part')):
            combined=np.max(sims[-12+j::2],axis=0)
            out.append((ed,'ALL',typ,'-','-',288,'-',*stats(combined)))
    write('scores.tsv','edition series rule n legible rotations ties score shuffled_mean q95 p shared_max_ZL IT_at_ZL', [(*r,'','') if len(r)==11 else r for r in out])
    write('orientations.tsv','edition series rule id offset step_denominator direction available score best best_training target_order',grids)
    write('matches.tsv','edition series query original sign target position level context',exact)
    write('by_sign.tsv','edition series query original legible sign full centered_longest',each)
    write('transfer.tsv','edition series rule training_ties training_score test_score test_mean test_max at_least_of_120',held)
    for row in out:
        print(row[0],row[1],row[2],*(round(float(x),5) for x in row[7:11]))
def control():
    rng=np.random.default_rng(11022)
    rows=[]
    ed='ZL';z=zodiac(data(ed))
    # Actual series, every introduced caption in its own locus, no joining.
    for s in SERIES:
        src=source(data(ed),s); phases,path=paths(len(src))
        val=np.array(['?' not in t for a,t in src])
        orig,_=compare(src,z)
        for frac in (.25,.5,1):
            allmeasures=[]
            for _ in range(100):
                ix=int(rng.integers(len(path)))
                labels=np.where(val & (path[ix]<10))[0]
                idx=rng.choice(labels,size=round(frac*len(labels)),replace=False)
                X=orig[0].copy()
                for i in idx:
                    for j,(_,w) in enumerate(src):
                        if w in src[i][1]:X[j,path[ix,i]]=1
                W,_=design(X,val,path)
                t=W.trace(axis1=1,axis2=2);win=best(t)
                allmeasures.append([len(idx),t.max(),ix in win,len(win),1/len(win) if ix in win else 0])
            rows.append((s,frac,100,*map(float,np.mean(allmeasures,axis=0))))
    write('power.tsv','series fraction n inserted mean_best true_among_best mean_ties top1_tie_weighted',rows)
if __name__=='__main__':run();control()
