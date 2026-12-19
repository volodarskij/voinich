"""Generate machine-checkable counts and catch geometry errors by a second, scalar sweep."""
from common import *
from itertools import permutations
import base64,math,hashlib
from pathlib import Path
import sys
def verify_showthrough():
    count=pairs=near=0
    words=[]
    def clean(d,M):
        ls=defaultdict(list)
        for w in d['words']:
            if d['lines'][w[1]][1]=='P':ls[w[1]].append(w)
        result=[]
        for group in ls.values():
            for w in group[1:-1]:
                if not w[8] or not good(w[3]):continue
                l,t,r,b=w[8];x=(l+r)/2;y=(t+b)/2
                if M is not None:
                    X=d['width']-x
                    x,y=X*M[0,0]+y*M[1,0]+M[2,0],X*M[0,1]+y*M[1,1]+M[2,1]
                result.append((x,y,w[3],w[0]))
        return result
    for n,r,v,M in maps():
        for ys,dy in [(clean(v,M),50)]:
            xs=clean(r,None)
            for x,y,w,rid in xs:
                for X,Y,u,vid in ys:
                    if abs(x-X)>100 or abs(y-Y)>dy:continue
                    pairs+=1
                    if w==u:words.append((rid,vid,w))
                    if min(len(w),len(u))<4:continue
                    # Dynamic programming, independent of the short predicate.
                    z=list(range(len(u)+1))
                    for i,t in enumerate(w):
                        nxt=[i+1]
                        for j,s in enumerate(u):
                            nxt.append(min(z[j]+(t!=s),z[j+1]+1,nxt[-1]+1))
                        z=nxt
                    near+=z[-1]==1
        count+=1
    assert (count,pairs,len(words),near)==(80,11727,88,236)
    assert set(words)=={(r['recto'],r['verso'],r['word']) for r in read(B/'S1_hits.tsv')}
    print('Independent positions and edit counts',count,pairs,len(words),near)

def scalar(d,i,inds,gs):
    row=d['lines'][i];f=row[4];h=f[4]
    def y(x):
        if not f[5]:return f[0]+x*f[1]
        z=(x-f[6])/f[7]
        return f[8]+f[9]*z+f[10]*z*z
    down={};up={};r=None
    for j in inds:
        if not gs[j]:r=None
        for g in gs[j]:
            if g[3]!='T1' or not g[2]:r=None;continue
            u,t,v,b=g[2]
            if u>=v or t>=b:r=None;continue
            if r is not None and 0<=u-r<=3*h:
                for x in range((r+4)//5*5,u,5):down.setdefault(x,0);up.setdefault(x,0)
            for x in range((u+4)//5*5,v,5):
                mid=y(x)
                down[x]=max(down.get(x,0),min(2.5,(b-mid)/h))
                up[x]=max(up.get(x,0),min(4.5,(mid-t)/h))
            r=v
    return down,up
def verify_primary():
    pri=read(B/'puzzle_rows.tsv'); ords={w['start']:w for w in read(B/'order_rows.tsv')if w['mode']=='R1'}
    wins=order=0;seen=set();p0=None
    for r in pri:
        if r['p']!=p0:
            d=data(r['p']);lines,G=index(d);p0=r['p']
        q=range(int(r['i']),int(r['i'])+4)
        assert len(set(d['lines'][i][2]for i in q))==1
        assert not any((p0,i)in seen for i in q)
        seen.update((p0,i) for i in q)
        edges=[scalar(d,i,lines[i],G) for i in q]
        points=sorted(set.intersection(*(set(u)for u,v in edges)))
        assert len(points)==int(r['xcount'])
        U=np.array([[a[x]for x in points]for a,b in edges])
        V=np.array([[b[x]for x in points]for a,b in edges])
        cov=np.cov(np.r_[U,V],ddof=0)[:4,4:]
        value=cov[0,3]+cov[2,1]-cov[0,1]-cov[2,3]
        assert abs(float(r['C'])-value)<1.e-10
        wins+=value>0
        C=-np.corrcoef(np.r_[U,V])[:4,4:]
        s=[sum(C[x,y]for x,y in zip(t,t[1:]))for t in permutations(range(4))]
        item=ords[r['start']]
        assert all(abs(v-float(item['s'+str(j)]))<1e-8 for j,v in enumerate(s))
        order+=int(s[0]>=max(s)-1e-10)
    assert (len(pri),len(seen),wins,order)==(428,1712,301,64)
    print('Independent contours, disjoint lines, wins and full orders',len(pri),len(seen),wins,order)

def verify_packet():
    examples=json.loads((B/'silhouettes.json').read_text())
    assert len(examples)==428
    found=set()
    for page,numbers,value,pred,rank,profiles in examples:
        found.add(page+'.'+numbers[0])
        vv=[]
        for b64,limit in zip(profiles,[2.5,4.5,2.5,4.5]):
            x=np.frombuffer(base64.b64decode(b64),dtype='uint8')
            a=np.repeat(x[1::2],x[::2]);vv.append(a[a!=255].astype(float)*limit/254)
        v=np.cov(vv,ddof=0)
        assert np.sign(v[0,3]+v[2,1]-v[0,1]-v[2,3])==np.sign(value)
    assert found==set(r['start']for r in read(B/'originals.tsv'))
    print('All 428 display decisions agree after rounding')
def verify_support():
    opt=read(B/'optical_rows.tsv');c=read(B/'core_rows.tsv')
    assert set(x['start']for x in opt)==set(x['start']for x in c)
    assert sum(float(x['R6'])>0 for x in opt)==0 and sum(float(x['network'])>0 for x in c)==233
    n=sum(int(x['n']) for x in opt); sep=sum(int(x['separate'])for x in opt)
    print('Positions eligible for both raw strips, separate for both pairs',n,sep)
    for name in ['puzzle_rows.tsv','matched_rows.tsv','type_rows.tsv']:
        assert len(read(B/name))==428
    assert len(read(B/'text_rows.tsv'))==670
    reg=read(ST/'refined.tsv')
    print('Median error among median distances on consistent patches',np.median([float(x['median_px'])for x in reg]))
    assert sum(int(x['hold1'])+int(x['hold2'])for x in reg)==2235
    assert sum(int(x['hold1'])+int(x['hold2'])for x in read(ST/'unrelated.tsv'))==15
    assert hashlib.sha256(REF.read_bytes()).hexdigest()=='ab1a2a3d9d559a04412c9c694636c92eedcbcd67dcf467a6bf56312b5af59fc6'
if __name__=='__main__':
    verify_showthrough();verify_primary();verify_packet();verify_support()
