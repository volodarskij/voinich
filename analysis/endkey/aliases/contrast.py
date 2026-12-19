"""Exact stratified exchangeability tests. No fitted language model or simulation."""
from samples import *
from math import comb,fsum
import numpy as np
ROOTS=['qok','ok','qot','ot']
SPECS=['ee_d','ee_o','t_d','t_ee','t_o','other_ee_d','other_ee_o']
def rows(data,external):
    for a,r in data.items():
        if external and fol(a) in {'f66','f96'}:continue
        for j,w in enumerate(r):
            if not w or '?' in w:continue
            m=re.fullmatch(r'(.+?)(ee?)(o?d?)y',w)
            if not m:continue
            p,h,t=m.groups()
            if p.endswith('e') or t=='o':continue
            place='first' if not j else 'last' if j==len(r)-1 else 'inside'
            left='?' if not j or not r[j-1] or '?' in r[j-1] else 'y' if r[j-1].endswith('y') else 'else'
            yield (a.split('.')[0],place,left),p,int(h=='ee'),int(t.endswith('d')),int(t=='od')
def entries(data,test,strict):
    by=defaultdict(Counter)
    for group,p,e,d,o in data:
        if (p not in ROOTS)!=test.startswith('other'):continue
        if test.endswith('_o'):
            if not d:continue
        elif o:continue
        t=int(p.endswith('t'));q=int(p.startswith('q'))
        if test.endswith('ee_d'):anchor,x,y=p,e,d
        if test.endswith('ee_o'):anchor,x,y=p,e,o
        if test=='t_d':anchor,x,y=(q,e),t,d
        if test=='t_ee':anchor,x,y=(q,d),t,e
        if test=='t_o':anchor,x,y=(q,e),t,o
        by[group if strict else group[:1],anchor][x,y]+=1
    return [tuple(v[x,y] for x in (1,0) for y in (1,0)) for v in by.values()]
def exact(cells):
    start=0;dist=np.array([1.],dtype=float)
    use=[];stat=0;ea=[];left=[];right=[]
    for a,b,c,d in cells:
        n=a+b+c+d;x=a+b;y=a+c
        lo=max(0,x+y-n);hi=min(x,y)
        if hi==lo:continue
        use.append((a,b,c,d));stat+=a;ea.append(x*y/n)
        den=comb(n,x)
        row=np.array([comb(y,z)*comb(n-y,x-z)/den for z in range(lo,hi+1)])
        start+=lo
        dist=np.convolve(dist,row)
        left.append(a*d/n);right.append(b*c/n)
    assert abs(dist.sum()-1)<1e-10
    ix=stat-start; assert 0<=ix<len(dist)
    p=min(1.,float(min(dist[:ix+1].sum(),dist[ix:].sum()))*2)
    assert abs(fsum(ea)-sum(i*n for i,n in enumerate(dist,start)))<1e-7
    odds=fsum(left)/fsum(right) if fsum(right) else float('inf') if fsum(left) else float('nan')
    return [sum(sum(t) for t in cells),len(use),sum(sum(t) for t in use),stat,round(fsum(ea),4),round(odds,5),'%.9g'%p,'%.9g'%min(1,p*len(SPECS)),*[sum(row[i] for row in cells) for i in range(4)]]
def main():
    result=[]
    for lab,src in sources():
        data=list(rows(src,lab!='open56'))
        for strict in (0,1):
            for test in SPECS:
                z=[lab,strict,test,*exact(entries(data,test,strict))]
                if lab=='strict' and strict:print(*z)
                result.append(z)
    write('contrast.tsv','sample position question n groups movable observed expected MH_OR p Bonf7 yes_yes yes_no no_yes no_no',result)
    assert exact([(1,9,11,3)])[6]=='0.00275945619'
if __name__=='__main__':main()
