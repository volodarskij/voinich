from lex import *
from difflib import SequenceMatcher
from itertools import combinations
def corpus(ed=None,join=False):
    it={r.name:r for r in read('IT') if r.kind=='P0'}
    words=[];loc=[];starts=defaultdict(list);pools=defaultdict(list)
    for r in read(ed or "ZL",join=join):
        if r.kind!='P0' or (not ed and r.name not in it):continue
        s=r if ed else it[r.name]
        for i,j,n in SequenceMatcher(None,r.words,s.words,autojunk=False).get_matching_blocks():
            run=0
            for k in range(n):
                a=i+k;b=j+k;w=r.words[a]
                if not w or not ed and any(',' in t.cuts[max(0,z-1):z+1] for t,z in [(r,a),(s,b)]):
                    run=0;continue
                if k and (r.cuts[a-1] not in (".",",") or s.cuts[b-1] not in (".",",")):run=0
                run+=1
                pos=(min(a,1),min(len(r.words)-1-a,2))
                pools[r.p,pos].append(len(words))
                words.append(w);loc.append((r.p,r.q,r.name,a+1))
                for size in range(1,min(8,run)+1):starts[size].append(len(words)-size)
    return words,loc,starts,pools
W,L,S,P=corpus()
ids={w:i for i,w in enumerate(sorted(set(W)))}
A=np.array([ids[w] for w in W],dtype=np.int64)
I=np.array(S[3]);N=len(ids)
print('tokens, windows',len(W),{k:len(v) for k,v in S.items()})
def groups(v):
    u={x:i for i,x in enumerate(sorted(set(v)))}
    return np.array([u[x] for x in v])
leaf=groups([re.match('f[0-9]+',L[i][0])[0] for i in I])
quire=groups([L[i][1] for i in I])
def score(a,b,c):
    x=(a*N+b)*N+c
    order=x.argsort();hits=order[1:][np.diff(x[order])==0]
    if not len(hits):return np.zeros(2,dtype=int)
    keep=np.isin(x,x[hits],kind='sort')
    def pair(z):
        count=np.unique(z,return_counts=True)[1]
        return (count@(count-1))//2
    y=x[keep];total=pair(y)
    return np.array([total-pair(y*1000+g[keep]) for g in [leaf,quire]])
def repeats():
    out=[]
    for n,indices in S.items():
        if n<3:continue
        seen=defaultdict(list)
        for i in indices:seen[tuple(W[i:i+n])].append(i)
        for seq,v in seen.items():
            for i,j in combinations(v,2):
                if re.match('f[0-9]+',L[i][0])[0]==re.match('f[0-9]+',L[j][0])[0]:continue
                out.append(dict(n=n,phrase=' '.join(seq),line1=L[i][2],at1=L[i][3],line2=L[j][2],at2=L[j][3],cross=int(L[i][1]!=L[j][1])))
    write(D/'repeat.tsv',sorted(out,key=lambda r:-r['n']))
    print(Counter(r['n'] for r in out))
    assert np.array_equal(score(A[I],A[I+1],A[I+2]),[sum(r['n']==3 for r in out),sum(r['n']==3 and r['cross'] for r in out)])
def shuffle(g,rng):
    ix=np.argsort(g,kind='stable')
    return np.lexsort((rng.random(len(g)),g))[np.argsort(ix)]
def test(a,b,c,g,mode,n=999):
    rng=np.random.default_rng(814);obs=score(a,b,c);null=[]
    for _ in range(n):
        idx=shuffle(g,rng)
        if mode=='pos':
            y=A[idx];null.append(score(y[I],y[I+1],y[I+2]))
        else:null.append(score(a,b,c[idx]))
    null=np.array(null)
    print(mode,obs,null.mean(0),np.quantile(null,[.025,.975],axis=0),(1+(null>=obs).sum(0))/(n+1),flush=True)
if __name__=='__main__':
    repeats()
    g=np.zeros(len(A),int)
    for j,v in enumerate(P.values()):g[v]=j
    a,b,c=A[I],A[I+1],A[I+2]
    test(a,b,c,g,'pos')
    m=groups([(L[i][0],W[i+1]) for i in I])
    print('movable',sum(np.bincount(m)[m]>1))
    test(a,b,c,m,'middle')
    fake=c.copy()
    for x in np.unique(a,return_counts=True)[0]:
        if (a==x).sum()>=40:fake[a==x]=x
    test(a,b,fake,m,'synthetic',199)
