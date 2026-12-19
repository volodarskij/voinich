"""All pairings of the twelve sectors. Mask fit is independent of word shape."""
from sky import *
from core import data,flat,units
import math,itertools,functools
N=12
V=range(N)
ALL=list(combinations(V,2))
PLANETS='TJVMm'
def pairs(code):
    return tuple(sorted(tuple(i for i,x in enumerate(code) if x==p) for p in PLANETS))
ORD=list(dict.fromkeys(orient(home,k,d) for k,d in product(V,(1,-1))))
P=tuple(dict.fromkeys(pairs(o) for o in ORD))
def analysis():
    fits=rows('fit')
    A=[orient(home,int(z['offset'])-1,int(z['direction'])) for z in fits]
    assert len(A)==2 and len(set(map(pairs,A)))==1
    return A[0]
def pmatch(v):
    if not v:yield ();return
    for i in range(1,len(v)):
        for p in pmatch(v[1:i]+v[i+1:]):
            yield ((v[0],v[i]),)+p
def allpairs():
    for x,y in ALL:
        yield from pmatch(tuple(i for i in V if i not in (x,y)))
def ident(a):return ' '.join(f'{i+1}-{j+1}' for i,j in a)
def permsets(real):
    A,B=observations()
    sel=[i for i,c in enumerate(A) if c=='1']
    rest=[i for i in V if i not in sel]
    fixed={i for i in V if not any(i in z for z in real)}
    first=[i for i in sel if i not in fixed]
    both=[tuple(sorted(tuple(sorted(pair)) for pair in zip(first,r))) for r in itertools.permutations(rest)]
    yield 'full',list(allpairs())
    yield 'marks',both
    yield 'colour',[a for a in both if all(B[x]!=B[y] for x,y in a)]
    yield 'axes',P
def subs(s):
    return set(s[i:j] for i in range(len(s)) for j in range(i+1,len(s)+1) if '?' not in s[i:j])
def distance(a,b):
    t=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        z=[i]
        for j,d in enumerate(b,1):
            z.append(min(t[j]+1,t[j-1]+int(c!=d or c=='?'),z[-1]+1))
        t=z
    return t[-1]
def quant(words):
    w=[subs(s) for s in words]
    counts=Counter(s for k in w for s in k)
    fields=[];details=[]
    for i,j in ALL:
        a,b=words[i],words[j];c=w[i]&w[j]
        unique=sorted([s for s in c if len(s)>=2 and counts[s]==2],key=lambda s:(-len(s),s))
        l=max(map(len,c),default=0)
        eq=int(a==b and '?' not in a)
        z=distance(a,b)
        fields.append([eq,1-z/max(len(a),len(b)),l,int(bool(unique))])
        details.append([i+1,j+1,a,b,z,*fields[-1],' '.join(s for s in sorted(c) if len(s)==l),unique[0] if unique else ''])
    return np.array(fields),details
def corpus(ed,series,merge):
    d=data(ed)
    if series=='line':
        tx=d['f67r2.72'][2].split('.')
    else:
        start=1 if series=='red' else 52
        tx=[flat(d['f67r2.'+str(i)][2]) for i in range(start,start+12)]
    assert len(tx)==12
    return [units(s,merge) for s in tx]
def indexes():
    A=np.full((N,N),-1,int)
    for v,(i,j) in enumerate(ALL):A[i,j]=A[j,i]=v
    return A
def packed(M):
    return np.array([[ALL.index(p) for p in q] for q in M])
def controls():
    real=pairs(analysis())
    controls={k:packed(M) for k,M in permsets(real)}
    assert list(map(len,controls.values()))[:3]==[62370,120,24]
    for k,M in controls.items():
        assert np.sum((M==packed([real])).all(1))==1
    return real,controls
def main():
    real,samples=controls()
    print('pairs',ident(real),analysis(),len(P))
    generator=np.random.default_rng(671252)
    perm=generator.random((19999,12)).argsort(axis=1)
    z=np.array(P)
    scan=indexes()[perm[:,z[:,:,0]],perm[:,z[:,:,1]]]
    report=[];detail=[];trial=[];shuf=[]
    for ed,series,merge in product(('ZL','IT'),('red','face','line'),(0,1)):
        words=corpus(ed,series,merge)
        vals,log=quant(words)
        scores=vals[packed([real])[0]].mean(0)
        tag=[ed,series,merge]
        for pair,row in zip(ALL,log):detail.append([*tag,int(pair in real),*row])
        axes=vals[samples['axes']].mean(1)
        for i,a in enumerate(P):trial.append([*tag,ident(a),int(a==real),*axes[i]])
        colnames=['equal','similar','fragment','unique']
        for i,c in enumerate(colnames):
            score=scores[i]
            for category,v in samples.items():
                v=vals[v,i].mean(1)
                ge=int((v>=score-1e-10).sum())
                report.append([*tag,c,category,len(v),score,float(v.mean()),float(v.std()),float(v.max()),ge,ge/len(v)])
                if merge==0 and c=='similar' and category in ('full','marks'):
                    print(ed,series,category,'%.4f vs %.4f'%(score,v.mean()),'ge %s/%s'%(ge,len(v)))
            best=axes[:,i].max()
            vv=vals[scan,i].mean(-1).max(-1)
            ge=int((vv>=best-1e-10).sum())
            shuf.append([*tag,c,score,best,ident(P[axes[:,i].argmax()]),ge,len(vv),(1+ge)/(1+len(vv))])
    table('word_pairs','edition series merge expected a b left right distance equal similar fragment unique common exclusive',detail)
    table('axes','edition series merge pairs expected equal similar fragment unique',trial)
    table('matching','edition series merge score control n observed average sd best ge p',report)
    table('scanning','edition series merge score observed best axis ge n p',shuf)
    strengths=[r for r in report if r[4]=='full' and r[1]!='line']
    print('best',sorted(strengths,key=lambda r:r[-1])[:2])
def positive():
    real,samples=controls()
    # Generated independently of any assignment of Latin letters. Ten
    # duplicated labels, two unique, words drawn as strings of 4-8 EVA units.
    K=120
    rng=np.random.default_rng(6700)
    books=[]
    base=analysis()
    for jj in range(K):
        names={k:''.join(rng.choice(list('aocdehiylstkmnr'),size=rng.integers(4,9))) for k in sorted(set(base))}
        for altered in (0,1,2):
            labels=[names[c] for c in base]
            for i,j in real:
                v=list(labels[j])
                for n in rng.choice(len(v),altered,replace=False):
                    v[n]=rng.choice(sorted(set('aocdehiylstkmnr')-{v[n]}))
                labels[j]=''.join(v)
            books.append([jj,altered,' '.join(labels),quant(labels)[0][:,1]])
    out=[];checks=[]
    for lo in range(0,len(books),16):
        mass=books[lo:lo+16]
        M=np.stack([b[-1] for b in mass],axis=1)
        obs=M[packed([real])[0]].mean(0)
        p=[]
        for k in ['full','marks']:
            S=M[samples[k]].mean(1)
            p.append((S>=obs[None,:]-1e-10).mean(0))
        out.extend([*b[:3],obs[i],p[0][i],p[1][i],int(max(p[0][i],p[1][i])<=.025)] for i,b in enumerate(mass))
    for a in range(3):
        v=[q for q in out if q[1]==a]
        checks.append([a,len(v),sum(q[-1] for q in v)])
    print('positive',checks)
    table('control_pairing','trial changes words observed full marks success',out)
    table('control_counts','changes n passed',checks)
if __name__=='__main__':main();positive()
