"""Enumerate the 7! unambiguous single captions under f99r.18."""
from itertools import permutations
from collections import Counter
import numpy as np
from placement import assignable,table,BASE,locations
from rings import close


def distance(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        curr=[i]
        for j,y in enumerate(b,1):
            curr.append(min(prev[j]+1,curr[-1]+1,prev[j-1]+int(x!=y)))
        prev=curr
    return prev[-1]


def main():
    a,b,_=assignable('f99r','plant','wide')
    ls=[r for r in a if 20<=int(r[0].split('.')[1])<=27]
    ps=[r for r in b if r[0]=='f99r.18']
    assert len(ls)==7 and len(ps)==10
    x,y,ranks,loc,h=locations(ls,ps)
    best=np.argmin(x,axis=1)
    assert all(ranks[i,j]==1 for i,j in enumerate(best))
    out=[];dist=np.zeros((len(ls),len(ls)),int)
    for i,(l,k) in enumerate(zip(ls,best)):
        p=ps[k]
        d=distance(l[1],p[1])
        out.append([l[0],l[1],p[7],p[1],x[i,k],y[i,k],d])
        for j,m in enumerate(ls):
            dist[i,j]=distance(m[1],p[1])
            assert bool(dist[i,j]<=1)==close(m[1],p[1])
    table('row99.tsv','label text prose word dx dy distance',out)
    stats=[]
    for group in ('all','without_okeoly','without_both','similar_length'):
        w=[i for i,l in enumerate(ls) if group in ('all','similar_length') or l[1]!='okeoly' and (group!='without_both' or l[1]!='choky')]
        search=[p for p in permutations(w) if group!='similar_length' or all(len(ls[i][1])//2==len(ls[j][1])//2 for i,j in zip(w,p))]
        d=dist[np.array(w),np.array(search)]
        for name,val in [('exact',(d==0).sum(axis=1)),('near',(d<=1).sum(axis=1)),('total_distance',d.sum(axis=1))]:
            above=np.sum(val<=val[0]) if name=='total_distance' else np.sum(val>=val[0])
            stats.append([group,len(w),name,int(val[0]),round(float(np.mean(val)),4),int(above),len(val),round(float(above/len(val)),6)])
    table('row99_test.tsv','selection n measure actual average exceed permutations fraction',stats)
    for r in stats:print(*r)


if __name__=='__main__':main()
