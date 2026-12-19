"""Fully orient the 20-form keys. The tests below introduce no new symbol."""
from unbounded import *
from itertools import product
ADD=['qokeeody','qokeody','oteody','oteeody','qoteody','qoteeody','okeeody','okeody','qokeeo','okeeo','oteeo','qoteeo','qokeed','okeed','oteed','qoteed']
def variants(data):
    for line in data:
        q,o,k,t,e,b,d,y=line.split()
        for u,v in [(k,t),(t,k)]:
            for a,r in [(e,b),(b,e)]:yield q,o,u,v,a,r,d,y
def main():
    c=banks()
    ext={w:[] for w in ADD}
    counts=Counter();seen=Counter();succ=Counter()
    rare=[];total=0
    with gzip.open(B/'cores.txt.gz','rt') as f:
        for fields in variants(f):
            q,o,k,t,e,b,d,y=fields
            starts=(q+o+k,o+k,q+o+t,o+t)
            ends=(y,e+y,b+y,e+d+y,b+d+y)
            flag=15
            for p in starts:
                for s in ends:flag&=c[p+s]
            u=tuple(p+v for p in starts for v in (b+o+d+y,e+o+d+y,b+o,b+d))
            # Order in this list follows starts then continuations.
            vals=(u[0],u[1],u[13],u[12],u[9],u[8],u[4],u[5],u[2],u[6],u[14],u[10],u[3],u[7],u[15],u[11])
            h=[c.get(w,0) for w in vals]
            inj=len(set(fields))==8
            if h[0]:
                mapping=dict(zip(SIGNS,fields))
                assert all(dec(a,mapping)==b for a,b in zip(ADD,vals))
                rare.append([*fields,int(inj),*[f'{s}/{n}' for s,n in zip(vals,h)]])
            for name,m in [('union',0),('original',1),('paradigms',2),('attested',4),('medieval',8)]:
                if m and not (m&flag):continue
                for restrict in range(1+int(inj)):
                    counts[name,restrict]+=1
                    for i,x in enumerate(h):
                        if x and (not m or x&m):
                            seen[name,restrict,i]+=1
                            if h[0] and (not m or h[0]&m):succ[name,restrict,i]+=1
            total+=1
    print('20-form oriented counts',total,counts)
    obs=Counter(''.join(w) for w in original())
    result=[]
    for (name,inj),n in sorted(counts.items()):
        for i,w in enumerate(ADD):
            item=[name,inj,n,w,obs[w],seen[name,inj,i],succ[name,inj,i]]
            result.append(item)
            if name=='union' and inj==0:print(*item)
    print('with qokeeody',len(rare))
    write('extra.tsv','bank injective all_keys extra occurrences survives also_qokeeody',result)
    write('rare.tsv',' '.join(SIGNS[:8])+' injective '+' '.join(ADD),rare)
if __name__=='__main__':main()
