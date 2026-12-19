from pathlib import Path
import sys,ctypes,re,tempfile,subprocess
from collections import defaultdict
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage38'))
from source import read,load,write
tmp=tempfile.TemporaryDirectory()
so=tmp.name+'/align.so'
subprocess.run(['g++','-O3','-shared','-fPIC',str(D/'alignment.cpp'),'-o',so],check=True)
fn=ctypes.CDLL(so).score
fn.argtypes=[ctypes.c_int]*3+[ctypes.c_void_p]*3
fn.restype=None
def norm(w):return re.sub('i+n$','n',w.replace('t','k').replace('sh','ch'))
def matrix(a,b,soft):
    return np.array([[0 if not u or not v else 3 if u==v else 2 if soft and norm(u)==norm(v) else 0 for v in b] for u in a],np.int32)
def score(S,P):
    P=np.ascontiguousarray(P,dtype=np.int32)
    result=np.empty((len(P),2),np.int32)
    fn(*S.shape,len(P),S.ctypes.data,P.ctypes.data,result.ctypes.data)
    return result
def path(S,a,b,local):
    n,m=S.shape
    x=np.zeros((n+1,m+1),int);g=int(local)
    for i in range(1,n+1):
        for j in range(1,m+1):
            t=S[i-1,j-1]
            x[i,j]=max(0,x[i-1,j]-g,x[i,j-1]-g,x[i-1,j-1]+(t or -2*g))
    i,j=np.unravel_index(x.argmax(),x.shape) if local else (n,m)
    out=[]
    while i*j and x[i,j]>0:
        t=S[i-1,j-1]
        if x[i,j]==x[i-1,j-1]+(t or -2*g):
            i-=1;j-=1
            if t:out.append((a[i],b[j],t))
        elif x[i,j]==x[i-1,j]-g:i-=1
        else:j-=1
    return out[::-1]
if __name__=='__main__':
    results=[]; links=[]; rivals=[]
    for ed,join in [('ZL',False),('IT',False),('ZL',True)]:
        tag=ed+('join' if join else '')
        rng=np.random.default_rng(8755)
        pages=defaultdict(list)
        for r in read(ed,join):
            if r.kind=='P0':
                for j,w in enumerate(r.words):pages[r.p].append((r.name,j+1,w))
        def select(p):
            return [(l,j,w)for l,j,w in pages[p] if not re.search('cheai*n$',w)]
        a,b=select('f8r'),select('f8v')
        words=lambda seq:[z[2] for z in seq]
        def cuts(p):return [i for i,w in enumerate(words(pages[p])) if re.search('cheai*n$',w)]
        cr,cv=cuts('f8r'),cuts('f8v')
        print(tag,len(a),len(b),cr,cv)
        def perms(rows,N):
            blocks=defaultdict(list)
            for i,(l,j,w) in enumerate(rows):blocks[l].append(i)
            groups=list(blocks.values())
            return np.array([np.arange(len(rows))]+[[i for k in rng.permutation(len(groups))for i in groups[k]]for _ in range(N)])
        P=perms(b,1999)
        for soft in [False,True]:
            S=matrix(words(a),words(b),soft)
            def record(test,scores):
                for j,name in enumerate(['global','local']):
                    x=scores[:,j]
                    results.append(dict(ed=tag,soft=int(soft),test=test,method=name,score=x[0],null=round(x[1:].mean(),2),threshold95=np.quantile(x[1:],.95),p=np.mean(x>=x[0])))
            scores=score(S,P);record('lines',scores)
            for j in [0,1]:
                z=path(S,a,b,j)
                for u,v,t in z:links.append(dict(ed=tag,soft=int(soft),method=['global','local'][j],r=u[0],pos_r=u[1],word_r=u[2],v=v[0],pos_v=v[1],word_v=v[2],points=t))
            # Controls preserve word counts, or entire lines plus their internal order.
            Q=rng.permuted(np.broadcast_to(np.arange(len(b)),(2000,len(b))),axis=1);Q[0]=np.arange(len(b))
            record('words',score(S,Q))
            if len(cr)==len(cv)==3:
                scoreparts=[]
                for h,(r,v) in enumerate(zip(np.split(np.arange(len(a)),np.array(cr)-np.arange(3)),np.split(np.arange(len(b)),np.array(cv)-np.arange(3)))):
                    print(tag,h,len(r),len(v)) if not soft else None
                    if len(r)*len(v):
                        sub=np.ascontiguousarray(S[np.ix_(r,v)])
                        part=score(sub,perms([b[i] for i in v],1999))
                        scoreparts.append(part)
                record('forced',np.stack([np.sum(scoreparts,0)[:,0],np.max(scoreparts,0)[:,1]],1))
            # Randomize background and implant an ordered block copied from the front.
            for n in (6,12,24):
                sim=[]
                for k in range(200):
                    f=rng.integers(len(a)-n+1);j=rng.integers(len(b)-n+1)
                    clone=S[:,P[k+1]].copy()
                    clone[:,j:j+n]=matrix(words(a),words(a[f:f+n]),soft)
                    sim.append(score(clone,P[:1])[0])
                print(tag,soft,n,'detection',np.mean(np.array(sim)>np.quantile(scores[1:],.95,axis=0),axis=0))
            for t in load(D.parent/'state_ZL.tsv'):
                if t['q']!='A' or t['side']!='v':continue
                y=select(t['leaf']+'v')
                sm=matrix(words(a),words(y),soft)
                vv=score(sm,perms(y,499))
                rivals.append(dict(ed=tag,soft=int(soft),page=t['leaf']+'v',score=vv[0,0],fraction=round(vv[0,0]/(3*min(len(a),len(y))),4),local=vv[0,1],p=np.mean(vv[:,0]>=vv[0,0])))
    write(D/'scores.tsv',results);write(D/'matches.tsv',links);write(D/'rivals.tsv',rivals)
