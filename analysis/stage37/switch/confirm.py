"""Evaluate the frozen tests and descriptive checks. All held-out leaves only."""
from common import *
from pilot import accepts,source,donors,cases
import numpy as np
from math import sqrt

PF=('p','f')
KT=('k','t')
FIX=['P_'+c for c in donors]
models=cases+FIX
Z=2.58

def sample(pp,nearest=False,adverse=False,keep=False):
    for p in pp:
        w=p[0].words[0]
        if not w:continue
        a=[r.words[0] for r in p[1:]]
        if nearest:a=a[:1]
        if not adverse:a=[z for z in a if z]
        if not a:continue
        y=int(w.startswith(PF))
        v=dict(N=1,Y=y,p=int(w.startswith('p')),f=int(w.startswith('f')),
               ka=int(w.startswith(KT)),kb=sum(b.startswith(KT) for b in a)/len(a),
               pb=sum(b.startswith(PF) for b in a)/len(a))
        for c in models:
            d=c.removeprefix('P_')
            free=y and ((c.startswith('P_') and w[0]=='f') or not accepts(d,w[1:]))
            stock=sum((not z) or (keep and z.startswith(PF)) or source(d,z) for z in a)/len(a)
            v[c]=int(free)+stock
            v['free_'+c]=int(free)
        yield p[0],v

def grouped(records,key=leaf):
    h=defaultdict(Counter)
    for r,v in records:h[key(r)].update(v)
    return {k:np.array([a[k] for a in h.values()]) for k in next(iter(h.values()))}

def err(v):return sqrt(len(v))*np.std(v,ddof=1)

def ratio(x,y):
    # Invert the test of sum(X-qY) >= 0. No finite endpoint if denominator weak.
    point=x.sum()/y.sum()
    if len(x)<2 or y.sum()<=Z*err(y):return point,np.inf
    def score(q):
        d=x-q*y
        return d.sum()+Z*err(d)
    l,r=point,point+1
    while score(r)>0:r*=2
    for _ in range(50):
        mid=(l+r)/2
        if score(mid)>0:l=mid
        else:r=mid
    return point,r

def summary(name,R,key=leaf):
    C=grouped(R,key)
    print(f'{name:17s} leaves/groups={len(C["Y"]):3d} n={int(C["N"].sum()):3d} pf={int(C["Y"].sum()):3d}',end=' ')
    for group in [['KT'],FIX,donors,['ADD'],['VARIABLE']]:
        pts=[ratio(C[z],C['Y']) for z in group]
        print('%.3f/%.3f'%tuple(np.max(pts,axis=0)),end=' ')
    print('deltaKT=%.3f'%((C['ka']-C['kb']).sum()/C['N'].sum()))

def full(R):
    C=grouped(R)
    print('GROUPS',len(C['Y']),'SLOTS',[(k,round(float(C[k].sum()),3)) for k in ('N','Y','p','f','ka','kb','pb')])
    print('model  free  available  upper_point  upper_2.58  X-0.5Y  SE  reject')
    for c in models:
        x=C[c];y=C['Y'];f=C['free_'+c].sum()
        d=x-.5*y
        print(f'{c:10s} {f:3d} {x.sum()-f:8.3f}  %.4f  %.4f'%(ratio(x,y)),f'{d.sum():8.3f} {err(d):6.3f} {d.sum()+Z*err(d)<0}')
    d=C['kb']-C['ka']
    print('test 5 (B-A):',d.sum(),err(d),'reject',d.sum()+Z*err(d)<0)
    print('leave-one-leaf-out point range')
    for group in [['KT'],FIX,donors,['ADD'],['VARIABLE']]:
        a=np.array([(C[z].sum()-C[z])/(C['Y'].sum()-C['Y']) for z in group]).max(axis=0)
        print({FIX[0]:'P-fixed',donors[0]:'shared'}.get(group[0],group[0]),a.min(),a.max())
    print('Exploratory: donor enrichment needed for majority (if new KT can arise arbitrarily, if retained KT also needed)')
    print(.5*C['Y'].sum()/C['kb'].sum(),(.5*C['Y'].sum()+C['ka'].sum())/C['kb'].sum())
    Q=grouped(R,lambda x:x.q)
    print('quire PF counts',Q['Y'])
    print('quire standardized D at .5, leave-one-quire-out point range')
    for group in [['KT'],FIX,donors,['ADD'],['VARIABLE']]:
        a=np.array([(Q[z].sum()-Q[z])/(Q['Y'].sum()-Q['Y']) for z in group]).max(axis=0)
        ds=[Q[z]-.5*Q['Y'] for z in group]
        print({FIX[0]:'P-fixed',donors[0]:'shared'}.get(group[0],group[0]),max(d.sum()/err(d) for d in ds),a.min(),a.max())
    print('quire test 5 (B-A)/SE', (Q['kb']-Q['ka']).sum()/err(Q['kb']-Q['ka']))
    print('language x hand, groups with observed PF; point max over donors selected separately')
    ht=defaultdict(list)
    for r,v in R:ht[(r.lang,r.hand)].append((r,v))
    total=0
    for key,rr in sorted(ht.items()):
        M=grouped(rr)
        bound=max(M[z].sum() for z in FIX)
        total+=min(bound,M['Y'].sum())
        if M['Y'].sum()>0:print(key,len(rr),M['Y'].sum(),'KT %.3f FIX %.3f'%(M['KT'].sum()/M['Y'].sum(),bound/M['Y'].sum()))
    print('max fixed donor per language and hand',total/C['Y'].sum())

def inner(pp):
    # Pair exactly by token number in each paragraph.
    source_groups={'PF':PF,'KT':KT,'PFch':('pch','fch'),'KTch':('kch','tch'),
                   'lch':('lch',),'ch':('ch',),'sh':('sh',)}
    pairs=[]
    for p in pp:
        for i,w in enumerate(p[0].words[1:],1):
            if not w:continue
            a=[r.words[i] for r in p[1:] if len(r.words)>i and r.words[i]]
            if a:pairs.append((w,a))
    print('inner matched slots',len(pairs))
    for k,g in source_groups.items():
        na=sum(w.startswith(g) for w,a in pairs)
        nb=sum(sum(z.startswith(g) for z in a)/len(a) for w,a in pairs)
        print(k,na,round(nb,2),'A-B %.2f'%(na-nb))
    for frame in ('','o','qo'):
        a1,a2=Counter(),Counter()
        for w,a in pairs:
            for z,t,h in [(w,1,a1)]+[(s,1/len(a),a2) for s in a]:
                if not z.startswith(frame):continue
                u=z[len(frame):]
                if u.startswith('ch'):h['add']+=t
                if u[1:].startswith('ch'):h[u[0]]+=t
        print('inner frame',repr(frame),'before ch, A/B',[(c,round(a1[c],2),round(a2[c],2)) for c in ('p','f','k','t','l','add')])

def examples(pp):
    print('Illustrative A and exact first-position matches in B of eligible paragraphs, False = same paragraph, True = same page only, capped at 4 per class')
    known=[p for p in pp if p[0].words[0] and any(x.words[0] for x in p[1:])]
    bypage=defaultdict(list)
    for p in known:bypage[p[0].p].extend(r for r in p[1:] if r.words[0])
    h=defaultdict(list)
    for p in known:
        w=p[0].words[0]
        if not w.startswith(PF):continue
        u=w[1:]
        for d in ['','k','t','d','y','s']:
            if not u:continue
            matches=[r for r in bypage[p[0].p] if r.words[0]==d+u]
            if matches:
                r=min(matches,key=lambda r:abs(r.line-p[0].line))
                h[d or 'ADD'].append((r not in p,p[0].name,w,r.name,r.words[0]))
        if accepts('VARIABLE',u) and not any(r.words[0]==u or r.words[0][1:]==u for r in bypage[p[0].p]):
            h['no exact support'].append(('without',p[0].name,w,[(r.name,r.words[0]) for r in p[1:] if r.words[0]]))
    for k,x in h.items():
        print(k,len(x))
        for item in sorted(x)[:4]:print(item)

def main():
    pp=paras(rows(False))
    print('all P0 paragraphs',len(pp),'lengths',Counter(map(len,pp)))
    R=list(sample(pp))
    full(R)
    print('checks: KT, P-fixed/f-free, shared source, ADD, VARIABLE. Each point/upper')
    summary('main',R)
    summary('quire',R,lambda r:r.q)
    n=Counter()
    for r,v in R:n[r.q]+=v['Y']
    biggest=n.most_common(1)[0][0]
    summary('omit quire '+biggest,[(r,v) for r,v in R if r.q!=biggest])
    summary('nearest',list(sample(pp,nearest=True)))
    summary('missing eligible',list(sample(pp,adverse=True)))
    summary('allow unchanged',list(sample(pp,keep=True)))
    summary('both',list(sample(pp,keep=True,adverse=True)))
    for book,join in [('ZL',True),('IT',False),('IT',True)]:
        summary(book+(' joined' if join else ''),list(sample(paras(rows(False,book,join)))))
    inner(pp)
    examples(pp)

if __name__=='__main__':main()
