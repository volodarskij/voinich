"""Reproducible independent keys, namespaces reserved by corpus split."""
import json, time, sys
import numpy as np
from make import CLASSES,TRAIN,book,HERE
from features import stats

def sample(split,per_class):
    start=time.perf_counter()
    rows=[];meta=[]
    for idx in range(per_class):
        lang=TRAIN[idx%len(TRAIN)] if split!=3 else 'spanish'
        for label,key in enumerate(CLASSES):
            seed=3300000+split*100000+idx*10+label
            seq,mode,pairs=book(lang,split,key,seed)
            x,dims,(best,score,k)=stats(seq)
            pairs=[''.join(p) for p in pairs]
            rows.append(x)
            meta.append([seed,lang,label,mode,best,score,k,len(pairs),int(best in pairs),
                         sum(all(seq_counts>=45 for seq_counts in [''.join(seq).count(c) for c in p]) for p in pairs)])
    print(split,len(rows),dims,round(time.perf_counter()-start,1),flush=True)
    np.savez_compressed(HERE/f'data{split}.npz',x=np.stack(rows),dims=dims,meta=json.dumps(meta))

if __name__=='__main__':
    for split,n in enumerate([512,100,100,120]):
        sample(split,n)
