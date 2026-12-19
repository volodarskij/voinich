"""Language test for frozen anchor tables. No search over missing letters."""
from search import *
import numpy as np
from collections import Counter
import math
def corpora():
    d=defaultdict(list)
    for r,s in zip(read_tsv(OUT/'catalog.tsv'),(ROOT/'corpus/book.txt').read_text().splitlines()):
        k=r['source']
        if not k.startswith('west.') or k.startswith(('west.Dante','west.Apocalypsis','west.Liber_Psalmorum')):continue
        genre='pliny' if k.startswith('west.pliny') else ('macer' if k.startswith('west.macer') else 'train')
        d[genre].append(s)
    for k,s in load_bank().items():
        if k.endswith('b'):continue
        genre='cantus' if 'sanctus' in s else 'train'
        d[genre].append(s)
    return d
def reduce(rows,abc,k):
    table=bytes.maketrans((abc+'|').encode(),bytes([*range(1,k),k]))
    s='|'.join(rows).encode().translate(table)
    seq=np.frombuffer(s,dtype=np.uint8).copy()
    seq[seq>k]=0
    return seq
def count(a,k,w):
    # digit k breaks a segment
    n=len(a)-w+1
    assert n>0
    indices=np.zeros(n,dtype=np.int32);mask=np.ones(n,dtype=bool)
    for i in range(w):
        s=a[i:i+n];indices*=k;indices+=s;mask&=s!=k
    return np.bincount(indices[mask],minlength=k**w)
def train(rows,abc):
    k=len(abc)+1
    a=reduce(rows,abc,k);p=np.asarray([1/k]*k);res={}
    for n,alpha in enumerate((2,6,9,12,16),1):
        freq=count(a,k,n)
        prior=p if n==1 else np.tile(p,k)
        w=freq+alpha*prior;p=w/np.repeat(w.reshape(-1,k).sum(axis=1),k)
        assert np.isfinite(p).all()
        res[n]=(np.log2(p),freq)
    return res
def trials(hist,m,k,keys,block=64):
    val=m[0];support=m[1]>0
    idx=np.flatnonzero(hist);n=hist.sum()
    weight=hist[idx]/n
    digits=[(idx//(k**j))%k for j in (4,3,2,1,0)]
    plan=np.logical_and.reduce([d>0 for d in digits])
    direct=~support[idx]&plan
    losses=np.sum(hist[idx][direct])
    raw=hist.reshape(-1,k).sum(axis=0)/n
    entropy=-sum(f*math.log2(f) for f in raw if f>0)
    scores=[];coverage=[]
    for r in range(0,len(keys),block):
        part=keys[r:r+block]
        pos=part[:,digits[0]].copy()
        for d in digits[1:]:pos*=k;pos+=part[:,d]
        scores.extend(np.einsum('ij,j->i',val[pos],weight)+entropy)
        coverage.extend(np.einsum('ij,j->i',support[pos],weight))
    return np.asarray(scores),np.asarray(coverage),entropy,int(hist[idx][plan].sum()),int(losses)
def sequences(edition,method):
    return [s for page,s,loc in lines(edition,method=method,include_short=True) if page not in ('f77r','f108r')]
def main():
    d=corpora();trainset=d.pop('train')
    variants={(v,mode):sequences(v,mode) for v in ('IT','ZL','ZL+') for mode in ('paired','all','direct')}
    summaries=[];ranks=[];forbidden=[];examples=[]
    print('train',len(trainset),sum(map(len,trainset)),flush=True)
    for i,(plain,encoded) in enumerate(((PKEY,AKEY),(PKEY+'e',AKEY+'s'))):
        k=len(plain)+1
        model=train(trainset,plain);rng=np.random.default_rng(504033+i)
        changes=[np.arange(k)]+[np.r_[0,rng.permutation(np.arange(1,k))] for _ in range(999)]
        changes=np.asarray(changes,dtype=np.int32)
        groups=[(key,'reference',value,plain) for key,value in d.items()]+[(v,mode,l,encoded) for (v,mode),l in variants.items()]
        for v,mode,ls,abc in groups:
            a=reduce(ls,abc,k)
            for shuffled in ((0,1) if mode=='reference' or v=='IT' and mode=='paired' else [0]):
                if shuffled:
                    valid=a!=k
                    a=a.copy();a[valid]=rng.permutation(a[valid])
                hist=count(a,k,5)
                scores,coverage,entropy,total,err=trials(hist,model[5],k,changes)
                ranks.extend((k-1,v,mode,shuffled,r,''.join(plain[x-1] for x in keys[1:]),s,c) for r,(keys,s,c) in enumerate(zip(changes,scores,coverage)))
                desc=[k-1,v,mode,shuffled,int(hist.sum()),round(entropy,6),round(scores[0],6),round(float(np.median(scores[1:])),6),int((scores[1:]>=scores[0]).sum()),round(coverage[0],6),total,err]
                summaries.append(desc)
                if mode in ('paired','reference'):print(desc,flush=True)
                def decode(u,table):
                    return ''.join(('?'+table)[(u//(k**j))%k] for j in (4,3,2,1,0))
                for u in np.argsort(-hist,kind='stable'):
                    if hist[u]<2:break
                    if model[5][1][u]!=0:continue
                    y=decode(u,plain)
                    if '?' not in y:forbidden.append((k-1,v,mode,shuffled,decode(u,abc),y,hist[u]))
                if v=='IT' and mode=='paired' and not shuffled:
                    for p,s,loc in lines('IT',method='paired',include_short=True):
                        if p in ('f77r','f108r'):continue
                        for j in range(len(s)-4):
                            text=s[j:j+5]
                            if any(c not in encoded for c in text):continue
                            idx=sum((encoded.index(c)+1)*(k**(4-t)) for t,c in enumerate(text))
                            if model[5][1][idx]==0:examples.append((k-1,p,loc[j],loc[j+4],text,decode(idx,plain)))
    tsv(B/'latin.tsv','known sample channel shuffled windows5 unigram_bits gain_bits median_shuffled_key as_good_in999 fraction_seen certain5 unsupported5',summaries)
    tsv(B/'permutation.tsv','known sample channel shuffled trial reading gain_bits coverage',ranks)
    tsv(B/'forbidden.tsv','known sample channel shuffled symbols read occurrences',forbidden)
    tsv(B/'unsupported.tsv','known side first last symbols read',examples)
if __name__=='__main__':main()
