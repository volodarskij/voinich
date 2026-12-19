"""Fixed d rules outside the fourteen starters and the open56 folios."""
from pathlib import Path
import sys, json, csv, re
from collections import Counter, defaultdict
from math import comb
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'context'))
import predict as old

def parse(w):
    t=re.findall(r'c[ktpf]h|[cs]h|i{1,3}n|ee+|.', w)
    if len(t)<3 or t[-1]!='y':return
    d=int(t[-2]=='d')
    if len(t)<3+d or t[-2-d] not in ('e','ee'):return
    p=''.join(t[:-2-d])
    if p not in old.P:return p,t[-2-d],d

def feat(l,r):
    return l,l[-2:],r,r[:2]
lut=defaultdict(Counter)
ys=Counter()
for s,_,_,_,p,y,l,r in old.rows:
    if s=='open56' and y<4:
        ys[y%2]+=1
        for z in enumerate(feat(l,r)):lut[z][y%2]+=1
base=(ys[1]+.5)/(sum(ys.values())+1)
def pred(l,r):
    left='@' if parse(l) else old.features(l)
    right='@' if parse(r) else old.features(r)
    counts=[lut[z] for z in enumerate(feat(left,right))]
    return sum((c[1]+10*base)/(sum(c.values())+10) for c in counts)/4
skip={old.folio(a) for section in json.loads((old.A/'open56/data.json').read_text()) for par in section for a in par}
def data(s):
    for line in old.iv.read(s):
        f=old.folio(line.p)
        if f in skip or not line.kind.startswith('P'):continue
        row=line.words
        n=len(row)
        for i,w in enumerate(row):
            dec=parse(w)
            if not dec:continue
            p,e,d=dec
            pos='first' if i==0 else 'last' if i==n-1 else (3*(2*i-1))//(2*(n-2))
            l=row[i-1] if i else '^'
            r=row[i+1] if i<n-1 else '$'
            yield (p,f,e,pos),d,l,r,line.name,i+1,pred(l,r)

def rule(rows,name):
    g=defaultdict(Counter)
    count=hits=inform=cases=0
    dist=np.ones(1)
    for k,d,l,r,*_ in rows:
        if name=='al_vs_ol' and not l.endswith(('al','ol')):continue
        selected=l.endswith('al') if name.startswith('al') else (r.startswith('k') and (name=='k_all' or r not in old.TARGET))
        g[k]['n']+=1
        g[k]['d']+=d
        g[k]['m']+=selected
        count+=selected
        hits+=d*selected
    for v in g.values():
        n,m,x=v['n'],v['m'],v['d']
        if m==0:continue
        if m<n and 0<x<n:
            inform+=1
            cases+=m
        dist=np.convolve(dist,[comb(x,t)*comb(n-x,m-t)/comb(n,m) for t in range(m+1)])
    assert np.isclose(dist.sum(),1)
    low=name.startswith('k')
    tail=dist[:hits+1].sum() if low else dist[hits:].sum()
    endpoints=dist[dist>0]
    print(name,'N',count,'D',hits,'expected',round(np.arange(len(dist))@dist,3),'groups',inform,'movable selected',cases,'one-sided p',round(tail,6),'min p',round(endpoints[0 if low else -1],7))
    if name=='al_vs_ol':
        ol=[d for _,d,l,*_ in rows if l.endswith('ol')]
        print('ol N',len(ol),'D',sum(ol))

def model(rows):
    y=np.array([x[1] for x in rows])
    probs=np.array([x[-1] for x in rows])
    strata=defaultdict(list)
    for i,x in enumerate(rows):strata[x[0]].append(i)
    rng=np.random.default_rng(20261215)
    values=np.full(5000,np.log2((1-probs)/(1-base)).mean())
    slope=np.log2(probs*(1-base)/((1-probs)*base))/len(y)
    active=0
    for ids in strata.values():
        labels=y[ids]
        v=labels@slope[ids]
        if len(set(labels))>1:
            active+=len(ids)
            values[1:]+=rng.permuted(np.tile(labels,(4999,1)),axis=1)@slope[ids]
            values[0]+=v
        else:values+=v
    print('model N',len(y),'d',y.sum(),'prefixes',len({x[0][0] for x in rows}),'active',active,'baseline',sum(y==(base>.5)),'context',sum(y==(probs>.5)),'gain bits',round(values[0],6),'shuffle mean',round(values[1:].mean(),6),'ge',sum(values[1:]>=values[0]-1e-12),'/4999')
with (D/'predictions.tsv').open('w') as stream:
    out=csv.writer(stream,delimiter='\t',lineterminator='\n')
    out.writerow('source prefix folio e position d left right line index p_d'.split())
    print('train',ys,'p_d',base)
    for s in ('ZL','IT'):
        arr=list(data(s))
        print(s)
        for k,d,l,r,a,j,prob in arr:out.writerow([s,*k,d,l,r,a,j,round(prob,8)])
        for name in ['al','k','al_vs_ol','k_all']:rule(arr,name)
        model(arr)
