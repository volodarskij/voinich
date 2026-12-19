"""Second-token test at obstacle breaks. python3 test.py [pilot|holdout|both]"""
import re,sys
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import iv
DEV='ACEGIMS'
TEST='BDFHJNOQT'
def head(w):
    return w[:2] if w[:2] in ('ch','sh','qo') else w[:1] if w[:1] in ('y','d','s','o') else 'other'
def features(w):
    h=head(w)
    return [int(h=='other')-int(h=='o'),int(h in ('ch','sh'))-int(h in ('d','s','y')),int(h=='other'),int(h=='o')]
def make(rows,kind,match):
    stores=defaultdict(lambda:[[],[]])
    for r in rows:
        if r.kind!='P0':continue
        if kind=='line' and r.start:continue
        for j in range(1,len(r.words)-1):
            if not r.words[j] or not r.words[j-1] or r.cuts[j-1:j+1]!=['.','.']:continue
            v,w=r.words[j-1:j+1]
            if j==1:position='line'
            elif r.cuts[j-2]=='<->':position='cut'
            elif r.cuts[j-2]=='.':position='mid'
            else:continue
            if position not in ('mid',kind):continue
            if match=='clean' and position=='mid' and '<->' in r.cuts[max(j-4,0):j+1]:continue
            page=r.p
            dist=next((k-j for k in range(j+1,len(r.words)-1) if r.cuts[k]=='<->'),len(r.words)-1-j)
            end='y' if v.endswith('y') else 'nrl' if v[-1] in 'nrl' else '?'
            disp=1 if dist==1 else 2
            key= {'page':(page,), 'clean':(page,), 'adj':(page,end,disp), 'end':(page,v[-1]),'dist':(page,min(dist,4)),
                  'first':(page,head(v)), 'word':(page,v)}[match]
            stores[key][int(position==kind)].append((features(w),r.q))
    by_leaf=defaultdict(list)
    by_quire=defaultdict(list)
    total=np.zeros((2,4))
    n=nc=0
    for key,(c,e) in stores.items():
        if not c or not e:continue
        a,b=[np.mean([x[0] for x in g],axis=0) for g in (c,e)]
        leaf=re.match('f[0-9]+',key[0]).group()
        by_leaf[leaf].append(np.r_[len(e),len(e)*(b-a)])
        by_quire[e[0][1]].append(np.r_[len(e),len(e)*(b-a)])
        n+=len(e)
        nc+=len(c)
        total+=len(e)*np.stack([a,b])
    if n==0:return None
    return np.stack([sum(g) for g in by_leaf.values()]), {q:sum(g) for q,g in by_quire.items()},total/n,nc
def infer(data,k):
    ns=data[:,0]
    z=data[:,k+1]
    est=z.sum()/ns.sum()
    rng=np.random.default_rng(32152)
    bits=rng.choice(np.array([-1.,1.]),(49999,len(ns)))
    p=(1+np.count_nonzero((bits*z).sum(1)>=z.sum()-1e-10))/50000
    weights=rng.multinomial(len(ns),np.ones(len(ns))/len(ns),size=20000)
    ci=np.quantile((weights*z).sum(1)/(weights*ns).sum(1),[.025,.975])
    return f'{est:+.4f} [{ci[0]:+.4f},{ci[1]:+.4f}] p+={p:.5f}'
def run(split,book,join):
    print(f'\n{split} {book} join={join}  C=control, E=exposed, O=other, o=EVA o')
    rows=[r for r in iv.read(book,join=join) if (r.q in DEV)==(split=='pilot')]
    for kind in ('cut','line'):
        for match in ('page','adj','clean','end','dist','first','word') if kind=='cut' else ('page','adj'):
            if (book,join)!=('ZL',True) and match not in ('page','adj'):continue
            result=make(rows,kind,match)
            if result is None:continue
            data,by_q,means,nc=result
            print(f'{kind:4s} {match:5s} leaves={len(data):2d} C={nc:5d} E={int(data[:,0].sum()):4d} O={means[0,2]:.3f}/{means[1,2]:.3f} o={means[0,3]:.3f}/{means[1,3]:.3f} SCORE {infer(data,0)}')
            if match in ['page','adj'] and (book,join)==('ZL',True):
                print(f'  line-like score {infer(data,1)} | quire, n, score, line-like', ' '.join(f'{q} {int(t[0])} {t[1]/t[0]:+.2f} {t[2]/t[0]:+.2f}' for q,t in by_q.items()))
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'both'
    for split in ('pilot','holdout'):
        if mode in (split,'both'):
            for book,join in [('ZL',True),('IT',True),('ZL',False)]:
                run(split,book,join)
