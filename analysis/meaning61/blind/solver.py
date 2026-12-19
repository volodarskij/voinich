"""Слепое сопоставление текстов с бинарной разметкой страниц."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import json
from pathlib import Path
from collections import Counter
import numpy as np
ROOT=Path(__file__).resolve().parent
REPS=1999

def profile(words):
    known=Counter(words)
    feats=Counter()
    for i,w in enumerate(words):
        feats['w',w]+=1
        feats['loc',str(min(2,3*i//len(words))),w]+=1
        if i<6: feats['loc','first',w]+=1
        if i+6>=len(words): feats['loc','last',w]+=1
        feats['shape','len',len(w)]+=1
        feats['shape','rep',len(w)-len(set(w))]+=1
        for k in (1,2,3,4):
            if k<len(w):
                feats['edge','l',w[:k]]+=1
                feats['edge','r',w[-k:]]+=1
        for k in (1,2,3,4,5):
            for j in range(len(w)+1-k): feats['char',w[j:j+k]]+=1
        if i:
            u=words[i-1]
            feats['pair',u,w]+=1
            for k in (1,2):
                feats['pair','l',u[:k],w[:k]]+=1
                feats['pair','r',u[-k:],w[-k:]]+=1
                feats['pair','m',u[-k:],w[:k]]+=1
            if u==w: feats['shape','repeat']+=1
            if u[:1]==w[:1]: feats['shape','start']+=1
            if u[-1:]==w[-1:]: feats['shape','end']+=1
    return feats

def arrays(doc,n):
    profiles=[profile(p['words']) for p in doc]
    df=Counter(k for row in profiles[:n] for k in row)
    keys=[k for k in df if df[k]>=3]
    x=np.array([[row[k] for k in keys] for row in profiles],dtype=np.float32)
    return keys,x

def candidates(keys,x,n):
    # Двоичные правила по одному признаку. Одинаковые на обучении правила объединяются.
    cols=[]; names=[]
    for threshold in (1,2,3,4,5,7,10):
        count=(x[:n]>=threshold).sum(axis=0)
        take=np.where((count>=6)&(count<=n-6))[0]
        cols.append((x[:,take]>=threshold))
        names.extend((keys[j],threshold) for j in take)
    c=np.hstack(cols)
    _,keep=np.unique(np.packbits(c[:n].T,axis=1),axis=0,return_index=True)
    return [names[j] for j in keep], c[:,keep].astype(np.float32)

def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-8)

def kernels(keys,x,n):
    for group in ('w','loc','char','edge','pair','shape'):
        cols=[i for i,k in enumerate(keys) if k[0]==group]
        a=x[:,cols]
        if not len(cols):continue
        for label,mat in [('tf',np.sqrt(a)),('has',(a>0).astype(float))]:
            z=unit(mat.astype(float))
            z-=z[:n].mean(axis=0)
            k=z@z.T
            yield group+'_'+label,k/max(1e-8,k[:n,:n].trace()/n)

def permutation_scores(doc,y,local=False):
    n=len(y)
    rng=np.random.default_rng(411027)
    Y=np.tile(y,(REPS+1,1))
    step=8 if local else n
    for start in range(0,n,step):
        v=Y[1:,start:start+step]
        rng.permuted(v,axis=1,out=v)
    Y=unit(Y-Y.mean(axis=1,keepdims=True))
    keys,x=arrays(doc,n)
    names,c=candidates(keys,x,n)
    C=unit((c-c[:n].mean(axis=0)).T[:,:n])
    score=Y.astype(np.float32)@C.T
    valid=np.abs(score[0])
    j=valid.argmax()
    print('Сильнейшее правило',names[j],round(float(valid[j]),3),'количество',len(names),flush=True)
    # Ансамбль близких по величине связи двоичных признаков.
    take=np.argsort(-valid)[:20]
    signs=np.sign(score[0,take])
    weights=np.exp(40*(valid[take]-valid[j]))
    sparse=(2*c[n:,take]-1)@(signs*weights)/weights.sum()
    stats={'single':np.abs(score).max(axis=1)}
    preds={'single':sparse}
    # Поддержка обеих меток разными словами. Присутствие даёт один голос.
    # Компактный словарь с несколькими индикаторами на класс.
    word=(x[:,[j for j,k in enumerate(keys) if k[0]=='w']]>0).astype(np.float32)
    W=unit((word[:n]-word[:n].mean(axis=0)).T)
    assoc=Y.astype(np.float32)@W.T
    top=np.sort(assoc,axis=1)
    stats['words']=top[:,-1]-top[:,0]
    stats['vocab']=np.sum((top[:,-4:]-top[:,:4][:,::-1])**2,axis=1)
    v=assoc[0]
    rows=np.argsort(np.abs(v))[::-1][:12]
    votes=word[n:,rows]@(v[rows]**5)
    preds['words']=preds['vocab']=np.sign(votes)
    for label,K in kernels(keys,x,n):
        for reg in (0.25,4.0):
            inv=np.linalg.inv(K[:n,:n]+reg*np.eye(n))
            # Исключаем влияние свободного члена при расчёте leave-one-out.
            A=inv-np.ones((n,n))/(n*reg)
            loo=np.eye(n)-A/np.diag(A)[:,None]
            name=label+'_'+str(reg)
            stats[name]=np.sum((Y@loo.T)*Y,axis=1)
            pred=K[n:,:n]@A@Y[0]
            preds[name]=pred/max(1e-8,np.std(loo@Y[0]))
    S=np.stack(list(stats.values()),axis=1)
    Z=(S-S.mean(axis=0))/np.maximum(1e-8,S.std(axis=0))
    M=Z.max(axis=1)
    p=float(np.mean(M>=M[0]-1e-6))
    winner=list(stats)[Z[0].argmax()]
    votes=np.stack(list(preds.values()),axis=1)
    w=np.exp(3*(Z[0]-M[0]))
    pred=votes@w/w.sum()
    return dict(p=p,best=winner,z=round(float(M[0]),3),rule=str(names[j]),r=round(float(valid[j]),3)),pred

def run(book):
    doc=sorted(book['pages'],key=lambda p:p['y'] is None)
    y=np.array([p['y'] for p in doc if p['y'] is not None],dtype=float)
    info,pred=permutation_scores(doc,y)
    trend=max(abs(np.corrcoef(y[:-1],y[1:])[0,1]),abs(np.corrcoef(y,np.arange(len(y)))[0,1]))
    p=info['p']
    if trend>0.35:
        extra,_=permutation_scores(doc,y,True)
        info['local_p']=extra['p']
        p=max(p,extra['p'])
    print(book['id'],info,flush=True)
    return dict(id=book['id'],linked=p<=.05,bits=(pred>0).astype(int).tolist()),dict(id=book['id'],**info)

if __name__=='__main__':
    import sys
    books=json.loads((ROOT/'task.json').read_text())
    out,report=zip(*(run(book) for book in books))
    assert len(out)==16 and all(len(r['bits'])==28 for r in out)
    if '--lock' in sys.argv:
        with (ROOT/'predictions.json').open('x') as f: json.dump(out,f,indent=2)
        (ROOT/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
