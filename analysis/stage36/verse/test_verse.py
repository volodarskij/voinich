"""Directed transfer from ordinary four-word windows to line transitions in M."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key]='1'
import sys
sys.dont_write_bytecode=True
from collections import Counter, defaultdict
from pathlib import Path
from functools import lru_cache
import re, csv
import numpy as np
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent))
import iv

def write(name,items):
    with open(B/name, 'w', encoding='utf-8', newline='') as f:
        out=csv.DictWriter(f, fieldnames=items[0], delimiter='\t', lineterminator='\n')
        out.writeheader()
        for item in items:
            out.writerow({k:f'{v:.8g}' if isinstance(v,(float,np.floating)) else v for k,v in item.items()})

def bifolios(book):
    d={}
    for s in iv.FILES[book].read_text().splitlines():
        if s.startswith('<f') and '$Q=M' in s:
            d[re.match('<(f[^>]+)>',s)[1]]=int(re.search(r'\$B=(\d)',s)[1])
    return d

def quads(r):
    for i in range(len(r.words)-3):
        q=r.words[i:i+4]
        if all(q) and r.cuts[i:i+3]==['.']*3:
            yield i,q

@lru_cache(None)
def feats(w):
    # No boundary marks and no isolated glyphs.
    return frozenset(['='+w]+[w[i:i+n] for n in (2,3) for i in range(len(w)-n+1)])

def cosine(w,t):
    if not w or not t: return None
    a,b=feats(w),feats(t)
    return len(a&b)/np.sqrt(len(a)*len(b))

def model(rows):
    train=[q for r in rows if r.q!='M' and r.lang=='B' for _,q in quads(r)]
    count=Counter(f for q in train for w in q for f in feats(w))
    # Filter vocabulary using training data only.
    vocab={f:i for i,f in enumerate(sorted(f for f,n in count.items() if n>=10))}
    @lru_cache(None)
    def vector(w):
        x=np.zeros(len(vocab))
        idx=[vocab[f] for f in feats(w) if f in vocab]
        x[idx]=1/np.sqrt(len(feats(w)))
        return x
    # E[(a-c)(b-d)^T], whitening of both sides with ridge.
    def diff(j):
        return np.stack([vector(q[j])-vector(q[j+2]) for q in train])
    u,v=diff(0),diff(1)
    n=len(train)
    R=np.eye(len(vocab))*.01*n
    l=np.linalg.solve(u.T@u+R,u.T@v)
    W=np.linalg.solve(v.T@v+R,l.T).T*n
    mu=sum((vector(w) for q in train for w in q))/(n*4)
    @lru_cache(None)
    def left(w):return (vector(w)-mu)@W
    @lru_cache(None)
    def score(w,t):
        if not w or not t: return None
        return float(left(w)@(vector(t)-mu))
    return score,len(train),len(vocab)

def diffval(a,b):
    if a is not None and b is not None: return a-b

def invert_p(totals,seed):
    # Whole-block random reversals. Enumerate short series exactly.
    x=np.asarray(totals)
    x=x[x!=0]
    m=len(x)
    rng=np.random.default_rng(seed)
    if m<=17:
        bits=(np.arange(2**m)[:,None]>>np.arange(m))&1
        return float(np.mean((1-2*bits)@x>=x.sum()-1e-10))
    n=100000
    hits=0
    for _ in range(10):
        signs=1-2*rng.integers(2,size=(n//10,m),dtype=np.int8)
        hits+=np.count_nonzero(signs@x>=x.sum()-1e-10)
    return (hits+1)/(n+1)

def analyze(book,join,stats):
    rows=[r for r in iv.read(book,join) if r.kind.startswith('P')]
    score,nfit,p=model(rows)
    name=book+('_join' if join else '')
    bif=bifolios(book)
    paragraphs=[]
    pages=defaultdict(list)
    for r in rows:
        if r.q!='M': continue
        if not pages[r.p] or r.start or pages[r.p][-1].end or pages[r.p][-1].kind!=r.kind:
            paragraphs.append([])
        paragraphs[-1].append(r)
        pages[r.p].append(r)
    counts=defaultdict(list)
    def add(what,par,v):
        if v is not None:
            counts[what].append((par[0].name,par[0].p,bif[par[0].p],v))
    def connect(a,b,l=0,r=0):
        if len(a.words)>l and len(b.words)>r:
            return score(a.words[-1-l],b.words[r])
    def rev(a,b,l=0,r=0):
        return diffval(connect(a,b,l,r),connect(b,a,l,r))
    index={}
    bridge={}
    for par in paragraphs:
        for i,row in enumerate(par):
            index[row.name]=(par,i)
            # One positive control per row.
            q=min(quads(row),key=lambda t:abs(2*t[0]+4-len(row.words)),default=None)
            if q:
                a,b,c,d=q[1]
                add('quad',par,(score(a,b)+score(c,d)-score(a,d)-score(c,b))/2)
        mid=par[1:-1]
        for j,(a,b) in enumerate(zip(mid,mid[1:]),start=2):
            for l in range(3):
                for r in range(3):
                    add('line' if l==r==0 else f'offset_{l}{r}',par,rev(a,b,l,r))
            add('inside_pair' if j%2 else 'outside_pair',par,rev(a,b))
        pairs=[(par[i],par[i+1]) for i in range(2,len(par)-2,2)]
        for (a,b),(c,d) in zip(pairs,pairs[1:]):
            effect=diffval(connect(b,c),connect(d,a))
            bridge[b.name]=(d.name,a.name,connect(d,a),effect)
            add('couplet',par,effect)
        # Reversal of the odd-length block interchanges the two phases.
        odd=mid if len(mid)%2 else mid[:-1]
        for key,idx in [('rhyme',-1),('onset',0)]:
            extra=[[],[]]
            for j,(a,b) in enumerate(zip(odd,odd[1:]),start=2):
                v=cosine(a.words[idx],b.words[idx])
                if v is not None:extra[j%2].append(v)
            if all(extra):
                add(key,par,np.mean(extra[1])-np.mean(extra[0]))
    for test,data in counts.items():
        bypar=defaultdict(float)
        bypage=defaultdict(float)
        bybif=defaultdict(list)
        for g,pg,k,v in data:
            bypar[g]+=v
            bypage[pg]+=v
            bybif[k].append(v)
        x=np.array([v for _,_,_,v in data])
        means=[np.mean(bybif[k]) if bybif[k] else np.nan for k in range(1,6)]
        stats.append(dict(data=name,test=test,fit=nfit,features=p,N=len(data),
                    paragraphs=len(bypar),mean=x.mean(),positive=np.mean(x>0),ties=np.mean(x==0),
                    p_par=invert_p(list(bypar.values()),19675),
                    p_page=invert_p(list(bypage.values()),19675),
                    p_bif=invert_p([sum(bybif[k]) for k in range(1,6)],19675),
                    **{f'b{k+1}':v for k,v in enumerate(means)}))
    table=[]
    for page,rs in pages.items():
        for a,b in zip(rs,rs[1:]):
            par,i=index[a.name]
            par2,j=index[b.name]
            inside=par is par2
            core=inside and i>=1 and j<len(par)-1
            d,c,reversed_pair,delta_pair=bridge.get(a.name,(None,)*4)
            table.append(dict(left=a.name,right=b.name,page=page,bif=bif[page],
                left_kind=a.kind,right_kind=b.kind,skipped=b.line-a.line-1,
                left_par=par[0].name,right_par=par2[0].name,i=i+1,j=j+1,
                n_left=len(par),n_right=len(par2),same_par=int(inside),
                odd=int((i+1)%2) if inside else None,interior=int(core),
                left_n=len(a.words),right_n=len(b.words),
                left_first=a.words[0],left_last=a.words[-1],right_first=b.words[0],right_last=b.words[-1],
                score=connect(a,b),reverse=connect(b,a),delta=rev(a,b),
                pair_alt_left=d,pair_alt_right=c,pair_alt=reversed_pair,pair_delta=delta_pair,
                rhyme=cosine(a.words[-1],b.words[-1]),onset=cosine(a.words[0],b.words[0]),
                x1=rev(a,b,1,0),y1=rev(a,b,0,1),x1y1=rev(a,b,1,1),
                left_text=a.raw,right_text=b.raw))
    write('transitions'+('' if name=='ZL' else '_'+name)+'.tsv',table)
    print(name,len(table),'transitions',len(paragraphs),'paragraphs',flush=True)

if __name__=='__main__':
    stats=[]
    for name in ('ZL','IT'):
        for join in (False,True):
            analyze(name,join,stats)
            write('tests.tsv',stats)
