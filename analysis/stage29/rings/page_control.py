"""Exploratory control eliminating the angular proxy. Run after rings.py."""
from rings import DIR, Z, I, TEST, load, clean, eligible, candidates, lev, stats, rx
import numpy as np
import csv, itertools

def check(src):
    raw=load(src)
    rows=list(csv.DictReader((DIR/'targets.tsv').read_text().splitlines(),delimiter='\t'))
    cc=[m[1] for l in Z.read_text().splitlines() if (m:=rx.match(l)) and m[3]=='Cc' and m[2] in TEST]
    ms=[[],[],[]]
    page_scores=np.zeros((len(TEST),len(TEST)),dtype=int)
    page_labels=[[clean(raw[r['label']]).replace('.','') for r in rows if r['page']==pg] for pg in TEST]
    exact=[]
    for page in TEST:
        rings=[c for c in cc if c.split('.')[0]==page]
        R=[r for r in rows if r['page']==page]
        n=len(R)
        own=[rings.index(r['cc']) for r in R]
        assert len(rings)==max(own)+2
        G=np.zeros((n,len(rings)),int)
        for j,c in enumerate(rings):
            words=[w.replace('.','') for w,_ in candidates(clean(raw[c]),0,1)]
            for i,r in enumerate(R):
                y=clean(raw[r['label']]).replace('.','')
                if eligible(y):
                    G[i,j]=[16,4,1,0][min(lev(y,w) for w in words)]
                    if G[i,j]==16: exact.append((r['label'],y,c,j-own[i]))
        # Full page to full page, no sector or ring information.
        allwords={w.replace('.','') for c in rings for w,_ in candidates(clean(raw[c]),0,1)}
        for i,labels in enumerate(page_labels):
            page_scores[i,TEST.index(page)] = sum([16,4,1,0][min(lev(y,w) for w in allwords)]
                for y in labels if eligible(y))
        # Within each page, rotate concatenated rows of labels across their slots.
        outer=G[:,own]; inner=G[:,np.array(own)+1]
        for part,M in zip(ms,[outer,inner,np.maximum(outer,inner)]):
            part.append(M)
    for ix in (list(range(len(TEST))),[k for k,pg in enumerate(TEST) if pg!='f72r3']):
        scores=np.array([page_scores[ix,list(order)].sum() for order in itertools.permutations(ix)])
        print(src.name,'full page',len(ix),'diagrams',int(scores[0]),float(scores.mean()),float(np.mean(scores>=scores[0])))
    for name,block in zip(['outer','inner','either'],ms):
        print(src.name,name,stats(block))
    print('all exact label–Cc pairs, index 0=outer, 1=inner, other=unrelated',exact)
if __name__=='__main__':
    for src in (Z,I): check(src)
