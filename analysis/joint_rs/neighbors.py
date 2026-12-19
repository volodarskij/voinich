"""Exploratory test. Allow a new nearest-neighbour step on each recurrence."""
import numpy as np
from manuscript import *

def links(lines,n):
    last={};seq=[]
    for j,(w,z) in enumerate(zip(sum(lines,[]),marks(lines))):
        if j>=n+36:break
        if not w:continue
        if w in last:
            seq.append((last[w],j,z[7]-3*z[8]))
        last[w]=j
    assert [code for _,_,code in seq if code]==[1,-3]
    return seq

def check(s,seq,n,m,model):
    bad=[];known=correct=0
    for i,j,code in seq:
        if j>=len(s):break
        delta=(ord(s[j])-ord(s[i]))%m
        ok=delta in (0,1,m-1)
        if code and model!='step':ok=(model=='free' or delta==code%m)
        if not ok:bad.append(j+1)
        if i<n<=j:known+=1;correct+=ok
    return bad,known,correct

def scan(qs,library,m):
    lib=native(library,m)
    ids=list(lib)
    # Discard matches crossing a separator after the filter. All genuine
    # windows are seen, even the last possible start in the last segment.
    endpos=np.cumsum([len(s)+1 for s in lib.values()])-1
    totals=[];hits=[]
    for d in (1,-1):
        strings='#'.join(s[::d] for s in lib.values())
        v=np.frombuffer(strings.encode(),dtype=np.int8)
        cache={}
        for case,(ls,n) in qs.items():
            seq=links(ls,n)
            fixed=[(i,j) for i,j,c in seq if not c and j<n]
            assert fixed[0]==(6,7)
            sig=tuple(fixed[:2])
            def adjacent(diff):
                x=np.abs(diff)
                return (x<=1)|(x==m-1)
            if sig not in cache:
                if () not in cache:cache[()]=np.flatnonzero(adjacent(v[7:]-v[6:-1]))
                ix=cache[()]
                i,j=sig[1]
                ix=ix[ix+j<len(v)]
                cache[sig]=ix[adjacent(v[ix+j]-v[ix+i])]
            ix=cache[sig]
            ix=ix[ix+n<=len(v)]
            for i,j in fixed[2:]:
                ix=ix[adjacent(v[ix+j]-v[ix+i])]
            counts=defaultdict(Counter)
            for x in ix:
                x=int(x)
                h=int(np.searchsorted(endpos,x))
                end=int(endpos[h])
                if x+n>end:continue
                k=ids[h]
                p=x+len(lib[k])-end if d==1 else end-x-n
                s=strings[x:min(end,x+n+36)]
                assert s==sourcepart(lib[k],p,n,d)
                ds=[(ord(s[j])-ord(s[i]))%m for i,j,c in seq if c]
                for model in ['free','step','swap']:
                    bad,known,correct=check(s,seq,n,m,model)
                    if bad and bad[0]<=n:
                        assert model!='free'
                        continue
                    full=len(s)==n+36
                    success=full and not bad and known>=5
                    distinct=len(set(s[:n]))
                    cnt=counts[model]
                    cnt['fit']+=1;cnt['rich']+=int(distinct>4)
                    cnt['tested']+=full
                    cnt['pass']+=success
                    hits.append((m,d,case,model,k,p,*ds,distinct,len(s)-n,known,correct,len(bad),int(success)))
            for model in ['free','step','swap']:
                totals.append((m,d,case,model,*[counts[model][k] for k in ['fit','rich','tested','pass']]))
    return totals,hits
def run():
    lib=library();qs=templates()
    rows=[];hits=[]
    for m in (26,23,22):
        t,h=scan(qs,lib,m)
        rows+=t;hits+=h
    table('neighbor_queries.tsv','mod dir case model fits above4 full passed',rows)
    table('neighbor_hits.tsv','mod dir case model source offset0 shedy_change ol_change distinct available linked correct errors passed',hits)
    totals=[]
    for m in (26,23,22):
        for model in ['step','swap','free']:
            sel=[r for r in rows if r[0]==m and r[3]==model]
            totals.append([m,model,*[sum(r[j] for r in sel) for j in range(4,8)]])
    table('neighbors.tsv','mod model fits above4 full passed',totals)
    print(totals)
    # Rerun the old Pliny anchor, including the same breaks.
    anchors=[]
    for m in (26,23):
        src=native(lib,m)
        for k,s in src.items():
            if k.split(':')[0].split('@')[0]!='west.pliny_XVIII':continue
            alphabet=LAT if m==23 else AZ
            p=s.find('arborisstella'.translate(str.maketrans(alphabet,AZ[:m])))
            if p==-1:continue
            for case,(ls,n) in qs.items():
                if case[1:2]=='0':continue
                seq=links(ls,n)
                bad,_,_=check(s[p:p+n],seq,n,m,'swap')
                anchors.append([m,case,k,p,len(bad),bad[0] if bad else '',','.join(str(z) for z in bad)])
    assert len(anchors)==34
    table('neighbor_pliny.tsv','mod case book offset0 errors first_bad all_bad',anchors)
if __name__=='__main__':run()
