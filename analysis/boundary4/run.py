from pathlib import Path
from collections import Counter,defaultdict
import csv,sys,math
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read

def chunks(book):
    for r in read(book):
        if r.kind not in ('P0','P1') or r.lang not in ('A','B'):continue
        part=[]
        for i,w in enumerate(r.words):
            if not w or (i and r.cuts[i-1]!='.'):
                if len(part)>1:yield r.q,r.lang,part
                part=[]
            if w:part.append(w)
        if len(part)>1:yield r.q,r.lang,part

def transform(orig,m):
    words=orig.copy()
    marks=['']*len(words)
    if m!='A':
        for i in range(1,len(words)):
            if words[i].startswith(('qo','da')):
                marks[i],words[i]=words[i][0],words[i][1:]
                if m=='B':words[i-1]+=marks[i]
    tokens=[];side=[]
    for i,w in enumerate(words):
        if i and m in 'BC' and w[0] in 'oa':
            x=words[i-1]
            if m=='C' or (len(x)>1 and x[-1]==dict(o='q',a='d')[w[0]]):
                side.append((i,w[0],x[-1],w[:2],int(bool(marks[i]))))
        if m=='D' and marks[i]:tokens.append(marks[i].upper())
        tokens.append(w)
    # Decode using only tokens and decisions in order.
    decoded=[];op=''
    bits=iter(t[-1] for t in side)
    for w in tokens:
        if w in ('Q','D'):
            op=w.lower();continue
        if decoded and m in 'BC' and w[0] in 'oa':
            x=decoded[-1];tag='q' if w[0]=='o' else 'd'
            # Use encoded length, before any prefix was restored.
            if m=='C' or (len(prev)>1 and prev[-1]==tag):
                if next(bits):
                    op=tag
                    if m=='B':decoded[-1]=x[:-1]
        prev=w
        decoded.append(op+w);op=''
    assert decoded==orig and next(bits,None) is None
    stream=' '.join(tokens).replace(' Q ','Q').replace(' D ','D')+'$'
    return tokens,stream,side

# Summed out-of-quire log loss. Keys are nested suffixes of context.
def loss(events,alphabet,depth,levels):
    acc=defaultdict(Counter)
    for (q,ctx,y),n in events.items():
        for j in range(depth+1):
            h=ctx[-j:] if j else ()
            acc[h][y]+=n;acc[h][None]+=n
            acc[q,h][y]+=n;acc[q,h][None]+=n
    result=defaultdict(Counter)
    for (q,ctx,y),n in events.items():
        p=1/alphabet
        for j in range(depth+1):
            h=ctx[-j:] if j else ()
            a,b=acc[h],acc[q,h]
            s=10
            p=(a[y]-b[y]+s*p)/(a[None]-b[None]+s)
            if j in levels:result[q][j]-=n*math.log2(p)
    return result

def write(name,cols,rows):
    with (D/(name+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t')
        out.writerow(cols.split());out.writerows(rows)

totals=[];folds=[];stats=[];examples=[]
for book in ('ZL','IT'):
    corpus=list(chunks(book))
    sizes=Counter()
    for q,l,w in corpus:sizes[q]+=len(' '.join(w))
    qs=sorted(sizes)
    for mode in 'ABCD':
        chars=Counter();side=Counter();edges=Counter();pairs=Counter()
        vocab={'A':Counter(),'B':Counter()}
        for q,l,w in corpus:
            t,stream,aux=transform(w,mode)
            if book=='ZL' and len(w)<=10 and any(x.startswith('qo') for x in w[1:]) and any(x.startswith('da') for x in w[1:]) and not any(r[0]==mode for r in examples):
                examples.append([mode,' '.join(w),' '.join(t),''.join(str(v[-1]) for v in aux)])
            vocab[l].update(t)
            seq='^^^^^^'+stream
            for i in range(6,len(seq)):chars[q,seq[i-6:i],seq[i]]+=1
            for _,a,x,b,y in aux:side[q,(b,x,l,a),y]+=1
            for x,y in zip(t,t[1:]):
                edges[q,(x[-1],l),y[0]]+=1
                pairs[x,y]+=1
        a=loss(chars,23 if mode=='D' else 21,6,[2,4,6])
        b=loss(side,2,4,[4])
        e=loss(edges,21,2,[1,2])
        for q in qs:
            folds.append([book,mode,q,sizes[q],a[q][2],a[q][4],a[q][6],b[q][4],e[q][1]-e[q][2]])
        v,u=vocab.values();mix=v+u
        js=sum(n/s.total()*math.log2(2*n/s.total()/(v[k]/v.total()+u[k]/u.total()))/2 for s in (v,u) for k,n in s.items())
        stats.append([book,mode,len(mix),mix.total(),pairs.total(),round(1-len(pairs)/pairs.total(),5),round(js,5),round(sum(e[q][1]-e[q][2] for q in qs)/pairs.total(),5),side.total(),sum(n for (_,_,y),n in side.items() if y)])
    arr=np.array([r[3:] for r in folds if r[0]==book]).reshape(4,len(qs),6)
    idx=np.random.default_rng(54).integers(len(qs),size=(4000,len(qs)))
    for mode,z in zip('ABCD',arr):
        d=z[:,2]+z[:,4]-arr[0,:,2]
        lo,hi=np.quantile(d[idx].sum(1)/z[idx,0].sum(1),[.025,.975])
        n=z[:,0].sum();s=z.sum(0)/n
        totals.append([book,mode,int(n),*np.round([s[2],s[4],*(s[1:4]+s[4]),d.sum()/n,lo,hi],6)])
write('scores','book mode original main4 side total2 total4 total6 delta4 low high',totals)
write('stats','book mode types tokens pairs repeat JS edge flags ones',stats)
write('folds','book mode quire n main2 main4 main6 side edgeGain',folds)
write('examples','mode original transformed flags',examples)
checks=[]
for book in ('ZL','IT'):
    corpus=list(chunks(book))
    for mode in 'AC':
        for subset in ('oa','other'):
            counts=Counter()
            for q,l,w in corpus:
                t,_,_=transform(w,mode)
                for i,(x,y) in enumerate(zip(t,t[1:]),1):
                    if (y.startswith(('o','a','qo','da')))==(subset=='oa'):
                        counts[q,(x[-1],i==1,i==len(t)-1,l),y[0]]+=1
            r=loss(counts,19,4,[3,4])
            checks.append([book,mode,subset,counts.total(),round(sum(v[3]-v[4] for v in r.values())/counts.total(),6)])
write('residual','book mode subset n bits',checks)
