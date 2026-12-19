#!/usr/bin/env python3
"""Secondary controls after inspecting writing.py results. No alterations to primary model."""
import sys
sys.dont_write_bytecode = True
from writing import *

def face_comparison(data,n):
    # All 2n pages standardized together. Exact decomposition of the four pairwise comparisons.
    summary = summarise(data,n,'rv')
    all_pages = [tuple([np.vstack([r,v])]*2) for r,v in summary]
    d = distances(all_pages)['geometry']
    face = (d[:n,n:]+d[n:,:n])/2
    back = (d[:n,:n]+d[n:,n:])/2
    return dict(face=face,back=back,contrast=face-back)

def context_data(data,raw,is_glyph):
    # Set means to zero separately within each exact context. Remove rare ones.
    bins=defaultdict(list)
    for i,(_,context,_) in enumerate(raw):
        bins[context].append(i)
    buckets=[np.array(idx) for idx in bins.values() if len(idx)>=12]
    ix=np.concatenate(buckets)
    cells,code,vals,_=data
    vals=vals.copy()
    for b in buckets:
        vals[b]-=vals[b].mean(axis=0)
    sizes=np.cumsum([0]+list(map(len,buckets)))
    kept=[np.arange(start,end) for start,end in zip(sizes,sizes[1:])]
    return cells[ix],code[ix],vals[ix],kept

def single(data,n):
    cell,code,y,_=data[0]
    by=[]
    for i in range(2*n):
        arr=y[(cell//2==i)&(code==ALPH.index('o'))]
        assert len(arr)>0
        by.append(np.r_[arr.mean(axis=0),arr.std(axis=0)])
    x=np.array(by).reshape(n,2,-1).mean(axis=1)
    a=(x[:,None,:]-x[None,:,:])/np.maximum(x.std(axis=0),1e-8)
    return (a*a).mean(axis=-1)

def extra(split,qs,reps=300):
    records,edges,perm=[],[],[]
    pooled=defaultdict(list)
    for key,nums,leaves in groups(qs):
        n=len(nums)
        g='-'.join(key)
        ids=[v[0] for v in leaves]
        mate=np.array([next(j for j in range(n) if i!=j and ids[j]==ids[i]) for i in range(n)])
        raw=collect(leaves)
        data=[prepare(s,j==0) for j,s in enumerate(raw[:3])]
        d=face_comparison(data,n)
        precise=[context_data(t,s,j==0) for j,(t,s) in enumerate(zip(data,raw[:3]))]
        d['local']=distances(summarise(precise,n))['geometry']
        d['o']=single(data,n)
        for model,dist in d.items():
            assert np.all(np.isfinite(dist)) and np.allclose(dist,dist.T)
            for condition in ['any','opposite']:
                result=[null(x,mate,condition) for x in utilities(dist)]
                pooled[model,condition].append(result)
                records.append(report([result],split,g,model,condition))
        for i,j in itertools.combinations(range(n),2):
            edges.append(dict(split=split,group=g,a=f'f{nums[i]}',b=f'f{nums[j]}',pair=int(j==mate[i]),
                              **{k:round(float(-v[i,j]),12) for k,v in d.items()}))
        rng=np.random.default_rng(3808+nums[0])
        scores=[]
        for _ in range(reps):
            shuf=[shuffle(t,rng) for t in precise]
            shuffled=distances(summarise(shuf,n))['geometry']
            scores.append([float(np.sum(v[np.arange(n),mate])) for v in utilities(shuffled)])
        perm.append((n,np.array(scores)))
    for (model,condition),entries in pooled.items():
        row=report(entries,split,'ALL',model,condition)
        print(split,model,condition,row['auc'],row['auc_mean'],row['auc_p'],row['top1'],flush=True)
        records.append(row)
    shuffled=np.sum([v for _,v in perm],axis=0)/sum(n for n,_ in perm)
    print('local shuffling',shuffled.mean(axis=0),np.quantile(shuffled,[.025,.975],axis=0))
    controls=[dict(split=split,run=j+1,auc=round(float(a),9),top1=round(float(t),9))
              for j,(a,t) in enumerate(shuffled)]
    return records,edges,controls
if __name__=='__main__':
    outputs=[extra(label,qs) for label,qs in [('search',SEARCH),('test',TEST)]]
    for name,parts in zip(['extra_stats','extra_pairs','extra_shuffled'],zip(*outputs)):
        save(name+'.tsv',[v for p in parts for v in p])
