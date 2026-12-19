"""Exact placements of the two eight-letter labels; length-conditioned randomizations."""
import csv
from collections import defaultdict, Counter
from itertools import combinations, permutations
from math import perm
import numpy as np
from stars import groups, table, BASE, RDIR, EDGE, N
from loci import info
ORDER=list(dict.fromkeys(r['ring'].split('.')[0] for r in csv.DictReader((RDIR/'key.tsv').open(),delimiter='\t')))
assert len(ORDER)==12

def panel(address):return ORDER.index(address.split('.')[0])


def length(t):return len(t.replace(' ',''))


def stratum(addr,t,by_num,by_scan):
    return length(t),t.count(' ') if by_num else 0,info(addr.split('.')[0])['service'] if by_scan else ''


def exact():
    group=groups('strict')
    top=[t for t,ps in group.items() if len(ps)>1 and length(t)>=8]
    assert set(top)=={'okeey ary','otaraldy'}
    ids=[a for t in top for a in group[t]]
    avail={a:t for t,ps in group.items() for a in ps if length(t)==8}
    assert len(avail)==18 and len(set(ids))==4
    results=[]
    for by_num in [0,1]:
        for by_scan in [0,1]:
            strata=defaultdict(list)
            for a,t in avail.items():strata[stratum(a,t,by_num,by_scan)].append(a)
            options=[strata[stratum(a,avail[a],by_num,by_scan)] for a in ids]
            count=Counter()
            for a,b,c,d in __import__('itertools').product(*options):
                if len({a,b,c,d})<4:continue
                l=sorted([panel(a),panel(b)]);r=sorted([panel(c),panel(d)])
                count['total']+=1
                for circle in [0,1]:
                    adj=[j-i==1 or circle and j-i==11 for i,j in [l,r]]
                    count['any',circle]+=int(all(adj))
                    count['same',circle]+=int(all(adj) and l==r)
                    count['one',circle]+=int(adj[top.index('otaraldy')])
            for circle in [0,1]:
                n=count['total']
                if by_num==by_scan==0:assert n==perm(18,4)
                for k in ['same','any','one']:
                    m=count[k,circle]
                    results.append([by_num,by_scan,circle,k,m,n,round(m/n,8)])
    table('adjacent_exact.tsv','groups scan wrap event hits total fraction',results)
    return results


def all_pairs(mode,num,scan,n=N):
    g=groups(mode)
    addr=[a for t in g for a in g[t]]
    index={a:i for i,a in enumerate(addr)}
    assert len(addr)==len(index)
    ol=defaultdict(list);pairs=[]
    for t,ls in g.items():
        for a in ls:ol[stratum(a,t,num,scan)].append(index[a])
        pairs.extend((index[a],index[b],length(t)) for a,b in combinations(ls,2))
    names=np.array(list(map(panel,addr)),np.int16)
    rng=np.random.default_rng(726481)
    vals=np.empty((n+1,len(addr)),np.int8)
    vals[0]=names
    for ls in ol.values():vals[1:,ls]=names[ls][np.argsort(rng.random((n,len(ls))),axis=1)]
    pairs=np.array(pairs)
    dx=np.abs(vals[:,pairs[:,0]]-vals[:,pairs[:,1]])
    out=[]
    for label,which in [('all',np.ones(len(pairs),bool)),('short',pairs[:,2]<8),('eight',pairs[:,2]>=8)]:
        for name,flag in [('adjacent',dx==1),('wrap',(dx==1)|(dx==11)),('same',dx==0),('near',dx<=1),('neg_dist',-dx)]:
            s=flag[:,which].sum(axis=1)
            ge=int((s[1:]>=s[0]).sum())
            out.append([mode,num,scan,label,name,int(which.sum()),int(s[0]),round(float(s[1:].mean()),4),ge,n,round((ge+1)/(n+1),6)])
    return out


if __name__=='__main__':
    print(ORDER)
    for r in exact():
        if not r[2]:print(*r)
    out=[]
    for mode in ('strict','ZL','IT'):
        for i,j in [(0,0),(1,0),(1,1)]:
            out+=all_pairs(mode,i,j)
    table('adjacent_null.tsv','mode groups scan subset event pairs observed mean ge n tail',out)
