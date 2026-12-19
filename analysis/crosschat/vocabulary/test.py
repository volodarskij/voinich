import os,sys
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
D=Path(__file__).resolve().parent
S=D.parents[1]/'stage38'
sys.path.insert(0,str(S))
from source import read,load,fol,write
from collections import Counter,defaultdict
import numpy as np
from itertools import combinations
def grams(ws):
    return Counter(w[i:i+3] for w in sorted(ws) for i in range(len(w)-2))
def cosine(a,b):
    return sum(a[k]*b[k] for k in sorted(a.keys()&b.keys()))/max(1,np.sqrt(sum(v*v for v in a.values())*sum(v*v for v in b.values())))
L=S/'theme'
labels=[{r['id']:r for r in load(L/s/'labels.tsv')} for s in ['observer','second']]
def run(ed):
    rng=np.random.default_rng(411)
    pages=[r['leaf']+r['side'] for r in load(D.parent/f'state_{ed}.tsv')]
    words=defaultdict(set);meta={}
    for r in read(ed):
        if r.kind=='P0':
            words[r.p].update(w for w in r.words if w)
            meta[r.p]=(r.q,r.hand,r.lang,r.ill)
    sheets=[fol(p)['bifolio'] for p in pages[::2]]
    groups=defaultdict(list)
    for i,p in enumerate(pages[::2]):
        assert meta[p]==meta[pages[2*i+1]]
        groups[meta[p]].append(i)
    df=Counter(w for p in pages for w in words[p])
    rows=[]
    for i,p in enumerate(pages[::2]):
        a,b=words[p],words[pages[2*i+1]]
        rows.append(dict(leaf=p[:-1],sheet=sheets[i],r=len(a),v=len(b),shared=len(a&b),forms=' '.join(sorted(a&b,key=lambda w:(df[w],w)))))
    write(D/(ed+'_words.tsv'),rows)
    idx=np.arange(len(sheets))
    perm=np.zeros((19999,len(idx)),int)
    for g in groups.values():perm[:,g]=rng.permuted(np.broadcast_to(g,(len(perm),len(g))),axis=1)
    for mode in ['words','rare','no_dy','distinct_triples']:
        V=[{w for w in words[p] if (mode!='rare' or df[w]<=11) and (mode!='no_dy' or not w.endswith('dy'))} for p in pages]
        def sim(a,b):
            if mode=='distinct_triples':return cosine(grams(a-b),grams(b-a))
            return len(a&b)/max(1,np.sqrt(len(a)*len(b)))
        mat=np.array([[sim(a,b) for b in V[1::2]] for a in V[::2]])
        hits=np.zeros(len(idx)); swaps=[]
        for g in groups.values():
            for i in g:
                best=mat[i,g].max()
                if mat[i,i]==best:hits[i]=1/sum(mat[i,g]==best)
            for i,j in combinations(g,2):
                if sheets[i]==sheets[j]:swaps.append(np.sign(mat[i,i]+mat[j,j]-mat[i,j]-mat[j,i]))
        obs=mat.trace()/len(idx);null=mat[idx,perm].mean(1)
        print(ed,mode,'top',round(hits.sum(),2),'expected',len(groups),'cos',round(obs,4),'null',round(null.mean(),4),'p',(1+sum(null>=obs-1e-10))/20000,'same parchment',Counter(swaps))
    # Compare two drawings on the same leaf. Learn the text contrast on other quires.
    key={r['p']:r['id'] for r in load(L/'list.tsv')}
    examples=[]
    for feat in ['heads','blue','red','sides','root']:
        def label(p):
            if p not in key:return None
            a,b=[t[key[p]][feat] for t in labels]
            if a==b and a.isdigit():return int(a)
        ix=[]; diffs=[]
        for i,p in enumerate(pages[::2]):
            a,b=label(p),label(pages[2*i+1])
            if None in [a,b] or a==b:continue
            ix.append(i);d=Counter()
            for s in range(2):
                W=words[pages[2*i+s]]
                for w in W:d[w]+=(1-2*s)*np.sign(a-b)/np.sqrt(len(W))
            diffs.append(d)
        n=len(ix)
        sheets2=sorted(set(sheets[i] for i in ix))
        if not n:continue
        K=np.zeros((n,n))
        for i,j in combinations(range(n),2):
            if sheets[ix[i]][0]!=sheets[ix[j]][0]:
                K[i,j]=K[j,i]=sum(diffs[i][w]*diffs[j][w] for w in sorted(diffs[i]))
        z=K.sum(1)
        signs=rng.choice([-1,1],(19999,len(sheets2)))[:,[sheets2.index(sheets[i]) for i in ix]]
        stat=lambda x: (x>1e-10).sum(-1)+.5*(abs(x)<=1e-10).sum(-1)
        print(ed,feat,'n',n,'win',stat(z),'p',(1+sum(stat((signs@K)*signs)>=stat(z)))/20000)
        for i,t in zip(ix,z):examples.append(dict(feature=feat,leaf=pages[2*i][:-1],sheet=sheets[i],signed_score=t))
    write(D/(ed+'_pictures.tsv'),examples)
if __name__=='__main__':
    for ed in ['ZL','IT']:run(ed)
