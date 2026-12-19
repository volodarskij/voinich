from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
import csv,sys
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
abc='oeaydiklrtnqshcpfmg'
def save(name,cols,rows):
    with (D/(name+'.tsv')).open('w') as f:
        w=csv.writer(f,delimiter='\t')
        w.writerow(cols.split())
        w.writerows(rows)

def cluster(rows,book):
    events=[(r.q,(r.lang,i==0,i==len(r.cuts)-1),a[-1],b[0])
            for r in rows for i,(a,b,c) in enumerate(zip(r.words,r.words[1:],r.cuts))
            if a and b and c=='.']
    qs=sorted(set(e[0] for e in events))
    strata=sorted(set(e[1] for e in events))
    data=np.zeros((len(qs),19,len(strata),19))
    for q,s,x,y in events:data[qs.index(q),abc.index(x),strata.index(s),abc.index(y)]+=1
    total=data.sum(0)
    scores=[]; partitions=[]; tables=[]
    def ll(a):
        return (a*np.log2(np.maximum(a,1)/np.maximum(a.sum(-1,keepdims=True),1))).sum((-1,-2))
    for j,q in enumerate(qs+['ALL']):
        train=total if q=='ALL' else total-data[j]
        base=train.sum(0)+.5
        base/=base.sum(-1,keepdims=True)
        groups=list(abc)
        test=total if q=='ALL' else data[j]
        ref=(test*np.log2(base)).sum()
        while True:
            k=len(groups)
            partitions.append([book,q,k,' '.join(groups)])
            if q!='ALL':
                gains=[]
                for strength in [10,50,200]:
                    p=(train+strength*base)/(train.sum(-1,keepdims=True)+strength)
                    gains.append((test*np.log2(p)).sum()-ref)
                scores.append([book,q,k,int(test.sum()),*gains])
            else:
                for g,a in zip(groups,train.sum(1)):
                    tables.append([book,k,g,int(a.sum()),*map(int,a)])
            if k==1:break
            i,h=np.triu_indices(k,1)
            v=ll(train)
            best=np.argmax(ll(train[i]+train[h])-v[i]-v[h])
            u,t=i[best],h[best]
            groups[u]+=groups.pop(t)
            train=train.copy();test=test.copy()
            train[u]+=train[t];test[u]+=test[t]
            train=np.delete(train,t,0);test=np.delete(test,t,0)
    save(book+'_groups','book fold k groups',partitions)
    save(book+'_counts','book k group n '+' '.join(abc),tables)
    save(book+'_folds','book fold k n gain10 gain50 gain200',scores)
    a=np.array([r[3:] for r in scores]).reshape(len(qs),19,4)
    idx=np.random.default_rng(52).integers(len(qs),size=(5000,len(qs)))
    out=[]
    for i,b in enumerate(a.transpose(1,0,2)):
        d=b[:,2]-a[:,0,2]
        lo,hi=np.quantile(d[idx].sum(1)/b[idx,0].sum(1),[.025,.975])
        out.append([book,19-i,int(b[:,0].sum()),*np.round([*(b.sum(0)[1:]/b[:,0].sum()),d.sum()/b[:,0].sum(),lo,hi],6)])
    save(book+'_scores','book k n bits10 bits50 bits200 delta50 low high',out)

def squares(rows,book,width):
    freq=Counter(w for r in rows for w in r.words if w)
    rng=np.random.default_rng(52)
    out=[]; examples=[]
    for prefix in 'qd':
        for minimum in [1,2]:
            words=sorted(w for w,n in freq.items() if n>=minimum and len(w)>=4 and not w.startswith(prefix))
            stems=defaultdict(list); bins=defaultdict(list)
            flags=np.array([freq[prefix+w]>=minimum for w in words])
            for i,w in enumerate(words):
                stems[w[:-2]].append(i)
                bins[w[:width],w[-2:],len(w),min(freq[w].bit_length(),4)].append(i)
            left,right=np.array([p for v in stems.values() for p in combinations(v,2)]).T
            hit=flags[left]&flags[right]
            for i,j in zip(left[hit],right[hit]):
                a,b=words[i],words[j]
                corners=[a,prefix+a,b,prefix+b]
                examples.append([book,prefix,minimum,*corners,*[freq[x] for x in corners]])
            sim=np.tile(flags,(999,1))
            movable=0
            for v in bins.values():
                if 0<flags[v].sum()<len(v):
                    movable+=len(v)
                    sim[:,v]=rng.permuted(sim[:,v],axis=1)
            counts=np.concatenate([(z[:,left]&z[:,right]).sum(1) for z in np.array_split(sim,20)]).ravel()
            out.append([book,prefix,minimum,len(words),movable,len(left),hit.sum(),round(counts.mean(),2),*np.quantile(counts,[.025,.975]),(1+sum(counts>=hit.sum()))/1000])
    save(book+str(width)+'_squares','book prefix minimum bases movable pairs squares mean low high p',out)
    save(book+'_examples','book prefix minimum a pa b pb n1 n2 n3 n4',examples)
for book in ('ZL','IT'):
    rows=[r for r in read(book) if r.kind in ('P0','P1')]
    cluster(rows,book)
    for width in (1,2):squares(rows,book,width)

# Compare y and r within page and unprefixed form.
for book in ('ZL','IT'):
    cells=defaultdict(Counter)
    for r in read(book):
        if r.kind not in ('P0','P1'):continue
        for a,b,c in zip(r.words,r.words[1:],r.cuts):
            if not a or a[-1] not in 'yr' or c!='.' or not b:continue
            w=b.removeprefix('q')
            if w.startswith('o'):cells[r.p,w][a[-1],b!=w]+=1
    out=[]
    for group in ('okedy','okeey','other'):
        nums=[]
        for (page,w),v in cells.items():
            if (w if w in ('okedy','okeey') else 'other')!=group:continue
            a,b,c,d=[v[x,z] for x in 'yr' for z in (True,False)]
            if (a+b)*(c+d):
                nums.append((page,w,a,b,c,d))
        save(book+'_'+group,'page word yq y0 rq r0',nums)
        A=sum(a*d for _,_,a,b,c,d in nums)
        B=sum(b*c for _,_,a,b,c,d in nums)
        out.append([group,len(nums),A,B,len({p for p,*_ in nums})])
    save(book+'_matched','group cells yq_r0 y0_rq pages',out)
