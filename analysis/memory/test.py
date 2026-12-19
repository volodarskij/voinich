from pathlib import Path
from collections import Counter, defaultdict
import sys, csv, math
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read

def events(book):
    prev=None; prior_line=[]
    para=[]
    for r in read(book):
        if r.kind not in ('P0','P1'):
            prev=None; prior_line=[]
            continue
        if not prev or prev.p!=r.p or prev.line+1!=r.line or prev.end or r.start:
            prev=None; prior_line=[]
            para=[]
        w=r.words
        for i,y in enumerate(w):
            if not y: continue
            if i:
                if r.cuts[i-1]!='.': continue
                left=w[:i]
                older=prev.words if prev else []
                rest=para[:-len(older)] if older else []
                if i>1 and r.cuts[i-2]!='.':continue
            elif prev:
                left=prev.words
                older=[]
                rest=para[:-len(left)]
                if prev.cuts and prev.cuts[-1]!='.':continue
            else:continue
            if len(left)<2 or not all((left[0],left[-1],left[-2])):continue
            x=left[-1]
            keys=[0,r.lang,(r.lang,i==len(w)-1),x[-1],x[-2:],x,(x,left[-2]),left[0][0]]
            keys[3:]=[(keys[2],key) for key in keys[3:]]
            keys.append((keys[7],x[-1]))
            yield ('inside' if i else 'wrap'),(r.q,y[0],keys,[left[:-2],older,rest,prior_line])
        prior_line=prev.words if prev else []
        para.extend(w)
        prev=r

def run(book,kind,data,k):
    total=Counter()
    for q,y,keys,_ in data:
        for j,key in enumerate(keys):
            for group in (None,q):
                total[group,j,key,y]+=1
                total[group,j,key,None]+=1
    scores=defaultdict(Counter)
    n=Counter()
    n2=Counter()
    for q,y,keys,hist in data:
        n[q]+=1
        def step(p,j):
            def count(t):
                return total[None,j,keys[j],t]-total[q,j,keys[j],t]
            s=10 if j<3 else k
            return (count(y)+s*p)/(count(None)+s)
        p=1/19
        def gain(label,a,b):
            scores[label][q]+=math.log2(b/a)
        for j,label in enumerate(['global','language','position','last','suffix2','word','pair']):
            new=step(p,j)
            if j==2: base=new
            if j>=3:gain(label,p,new)
            p=new
        if kind=='wrap':
            head=step(base,7)
            gain('head',base,head)
            gain('last_after_head',head,step(head,8))
        else:
            def cache(words,p):
                c=[a[0] for a in words if a]
                return (c.count(y)+100*p)/(len(c)+100)
            if hist[3]:
                first=cache(hist[0],p)
                gain("lag1_vs_lag2",cache(hist[3],first),cache(hist[1],first))
                n2[q]+=1
            prior=cache(hist[2],cache(hist[0],p))
            gain('previous_after_rest',prior,cache(hist[1],prior))
            for label,words in zip(['line','previous_line','earlier_paragraph'],hist):
                chars=[a[0] for a in words if a]
                new=(chars.count(y)+100*p)/(len(chars)+100)
                gain(label,p,new)
                p=new
    for label,v in scores.items():
        counts=n2 if label=="lag1_vs_lag2" else n
        a=np.array(list(counts.values()))
        idx=np.random.default_rng(501).integers(len(a),size=(5000,len(a)))
        b=np.array([v[q] for q in counts])
        lo,hi=np.quantile(b[idx].sum(1)/a[idx].sum(1),[.025,.975])
        out.writerow([book,kind,k,label,a.sum(),len(a),*(round(z,5) for z in (b.sum()/a.sum(),lo,hi))])

with (D/'scores.tsv').open('w') as f:
    out=csv.writer(f,delimiter='\t')
    out.writerow('book kind strength feature N quires bits low high'.split())
    for book in ['ZL','IT']:
        groups=defaultdict(list)
        for kind,e in events(book):groups[kind].append(e)
        for kind,data in groups.items():
            for k in (50,200,10):run(book,kind,data,k)
