from pathlib import Path
import sys,re,csv,math
from collections import Counter,defaultdict
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
rules={'q':('^q?o','o','qo'),'d':('^d?a','a','da'),'ch':('^[cs]h','ch','sh'),
       'kt':('[kt]','k','t'),'ed':('e[de]','ed','ee'),
       'dy':('(?<!d)d?y$','y','dy'),'iin':('(?<!i)ii?n$','in','iin')}
def pair(w,rule):
    pattern,a,b=rules[rule]
    m=re.search(pattern,w)
    if m:
        return w[:m.start()]+'_'+w[m.end():],int(m.group()==b)
def table(name,cols,rows):
    with (D/(name+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t')
        out.writerow(cols.split());out.writerows(rows)
summary=[]; signs=[]; transfers=[]; normalized=[]
confusion=Counter(); matched=[]
for book in ('ZL','IT'):
    rows=[r for r in read(book) if r.kind in ('P0','P1') and r.lang in 'AB']
    vocab=Counter(w for r in rows for w in r.words if w)
    for rule in rules:
        data=[]; variants=defaultdict(set); norm=Counter()
        for w,n in vocab.items():
            p=pair(w,rule)
            if p:
                family,y=p
                assert all(pair(family.replace('_',t),rule)==(family,j) for j,t in enumerate(rules[rule][1:]))
                variants[family].add(y)
                w=family.replace('_',rules[rule][1])
            norm[w]+=n
        normalized.append([book,rule,len(vocab),len(norm),sum(len(w)*n for w,n in vocab.items())-sum(len(w)*n for w,n in norm.items())])
        for r in rows:
            for i,w in enumerate(r.words):
                p=pair(w,rule)
                if not p or not i or not r.words[i-1] or r.cuts[i-1]!='.':continue
                right=r.words[i+1][0] if i<len(r.cuts) and r.cuts[i]=='.' and r.words[i+1] else ''
                data.append((r.q,r.lang,*p,r.words[i-1][-1],right,i==1,i==len(r.cuts)))
        counts=defaultdict(lambda:[0,0])
        def keys(q,l,f,x,z,first,last):
            for a in (None,q):
                for b in (None,f):
                    for c in (None,l):
                        for h in ((),(first,last),(first,last,x),(first,last,x,z)):
                            counts[a,b,c,h][y]+=1
        for q,l,f,y,x,z,first,last in data:keys(q,l,f,x,z,first,last)
        for l in 'AB':
            for x in sorted(set(e[4] for e in data)):
                sample=[e[3] for e in data if e[1]==l and e[4]==x]
                if sample:signs.append([book,rule,l,x,len(sample),sum(sample),round(np.mean(sample),4)])
        for mode in ('same','A>B','B>A'):
            results=[]
            for q,l,f,y,x,z,first,last in data:
                if mode!='same' and l!=mode[-1]:continue
                train=l if mode=='same' else mode[0]
                def predict(h,p,s):
                    a,b=[counts[None,None,train,h][j]-counts[q,None,train,h][j]-counts[None,f,train,h][j]+counts[q,f,train,h][j] for j in (0,1)]
                    assert min(a,b)>=0
                    return (b+s*p)/(a+b+s)
                majority=predict((),.5,1)
                base=predict((first,last),majority,20)
                left=predict((first,last,x),base,20)
                both=predict((first,last,x,z),left,20) if z else left
                def gain(p):return math.log2((p if y else 1-p)/(base if y else 1-base))
                if mode=="same" and rule in ("q","d"):confusion[book,rule,l,y,int(left>=.5)]+=1
                results.append((q,len(variants[f])==2,[1,y,*[int((p>=.5)==y) for p in (majority,base,left,both)],gain(left),gain(both)]))
            for subset in ('all','paired'):
                groups=defaultdict(lambda:np.zeros(8))
                for q,paired,v in results:
                    if paired or subset=='all':groups[q]+=v
                if not groups:continue
                a=np.array(list(groups.values()))
                s=a.sum(0)
                b=a[np.random.default_rng(53).integers(len(a),size=(3000,len(a)))].sum(1)
                lo,hi=np.quantile(b[:,6]/b[:,0],[.025,.975])
                summary.append([book,rule,mode,subset,int(s[0]),*np.round(s[1:]/s[0],5),int(s[4]-s[3]),round(lo,5),round(hi,5)])
table('scores','book rule mode subset n share1 majority position left both bitsLeft bitsBoth netLeft low high',summary)
table('signs','book rule language last n second rate',signs)
table('normalized','book rule before after removed',normalized)
table('confusion','book rule language actual predicted n',[(*k,v) for k,v in sorted(confusion.items())])
for book in ('ZL','IT'):
    cells=defaultdict(Counter)
    for r in read(book):
        if r.kind not in ('P0','P1') or r.lang not in ('A','B'):continue
        for a,b,c in zip(r.words,r.words[1:],r.cuts):
            if not a or c!='.' or a[-1] not in 'yr':continue
            for rule in ('q','d'):
                p=pair(b,rule)
                if p:cells[rule,r.lang,r.p,p[0]][a[-1],p[1]]+=1
    for (rule,l,page,w),v in cells.items():
        a,b,c,d=[v[x,z] for x in 'yr' for z in (1,0)]
        if (a+b)*(c+d):matched.append([book,rule,l,page,w,a,b,c,d,a*d-b*c])
table('matched','book rule language page family y1 y0 r1 r0 difference',matched)
