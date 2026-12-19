"""Shape comparison on the boxes released by Timm. See FORM_PLAN.md."""
from collections import Counter,defaultdict
from itertools import combinations,product
from pathlib import Path
from hashlib import sha256
import sys
import numpy as np
from PIL import Image
from extract import readtab,write
from register import image_path

def cellmeans(im):
    # Relative darkness, in 8x8 equal cells (exact area averaging including boundary pixels).
    def bins(size):
        u=np.linspace(0,size,9)
        b=np.arange(size)
        return (np.minimum(u[1:,None],b+1)-np.maximum(u[:-1,None],b)).clip(0,1)*8/size
    lo,hi=np.percentile(im,(4,75))
    assert hi>lo
    ink=(((hi-im)/(hi-lo)).clip(0,1)-.25).clip(min=0)
    cells=bins(im.shape[0]) @ ink @ bins(im.shape[1]).T
    return np.sqrt(cells.ravel()/cells.sum()),np.array([hi,hi-lo,im.shape[1],im.shape[0]])
def collect(base):
    imgs={s['oid']:s for s in readtab('scans.tsv')}
    hashes={q['oid']:q['sha256'] for q in readtab('timm_scans.tsv')}
    panels={p['panel']:p for p in readtab('panels.tsv') if (4<=int(p['quire'])<=7 or (p['quire']=='8' and p['hand']=='5'))}
    cand=defaultdict(list)
    for q in readtab('timm.tsv'):
        if q['panels_on_scan'] in panels and q['glyph'] in {'k','iin'}:cand[q['panels_on_scan']].append(q)
    assert set(panels)==set(cand)
    rows=[]
    for panel in panels:
        p=panels[panel]
        source=image_path(base,imgs[p['oids']])
        assert sha256(source.read_bytes()).hexdigest()==hashes[p['oids']]
        with Image.open(source) as im: a=np.asarray(im.convert('L'))
        for r in cand[panel]:
            assert p['hand']==r['archive_scribe']
            x,y,w,h=(int(r[k]) for k in ['x','y','width','height'])
            v,c=cellmeans(a[y:y+h,x:x+w])
            rows.append(dict(annotation=r['annotation'],sheet=p['sheet'],quire=p['quire'],hand=p['hand'],panel=panel,glyph=r['glyph'],
                 **{f'b{j}':f'{val:.8f}' for j,val in enumerate(v)},
                 **{tag:f'{val:.6f}' for tag,val in zip(['paper','contrast','width','height'],c)}))
    write('form_cells.tsv',rows)
def summarize(prefix='form'):
    data=readtab(prefix+'_cells.tsv')
    keys=[]; labels=[]; quires=[]
    accum=defaultdict(lambda:defaultdict(list))
    for a in data:
        sheet=a['sheet']; hand=int(a['hand']); quire=int(a['quire'])
        if sheet not in keys:
            keys.append(sheet);labels.append(hand);quires.append(quire)
        assert hand==labels[keys.index(sheet)]
        arr=[float(a[f'b{i}']) for i in range(64)]+[float(a[q]) for q in ['paper','contrast','width','height']]
        accum[sheet,a['glyph']][a['panel']].append(np.array(arr))
    X=defaultdict(list); counts=[]
    for key,hand,quire in zip(keys,labels,quires):
        row=dict(sheet=key,hand=hand,quire=quire)
        for g in ['k','iin']:
            groups=accum[key,g]
            assert groups,(key,g)
            row[g]=sum(map(len,groups.values()))
            row[g+'_sides']=len(groups)
            X[g].append(np.mean([np.mean(x,axis=0) for x in groups.values()],axis=0))
        counts.append(row)
    ks=np.array(X['k']); ins=np.array(X['iin'])
    print('regions',len(data),'sheets',len(counts),Counter(r['hand'] for r in data),
      'missing sides by glyph', {x:len(set(q['panel'] for q in data))-sum(r[x+'_sides'] for r in counts) for x in ['k','iin']})
    keys=np.array(keys);labels=np.array(labels);quires=np.array(quires)
    core=labels!=5
    assert sum(core)==15 and sum(~core)==2 and sum(labels==1)==10
    perm=[]
    for q in (4,5,6,7):
        ids=np.flatnonzero(quires[core]==q)
        perm.append(list(combinations(ids.tolist(),sum(labels[core][ids]==2))))
    swaps=np.ones((288,sum(core)),int)
    for i,run in enumerate(product(*perm)):
        for sel in run:swaps[i,list(sel)]=2
    assert i==287 and np.sum((swaps==labels[core]).all(axis=1))==1
    metrics=[]; testrows=[]; ranking=[]
    cov=np.hstack([ks[:,64:],ins[:,64:]])
    cov=(cov-cov[core].mean(axis=0))/cov[core].std(axis=0)
    for method,features in [('k+iin',np.hstack([ks[:,:64],ins[:,:64]])),('k',ks[:,:64]),
                      ('iin',ins[:,:64]),('window',cov)]:
        pred,delta=predictions(features[core],labels[core],quires[core])
        scores=np.array([balanced(y,predictions(features[core],y,quires[core])[0]) for y in swaps])
        val=balanced(labels[core],pred)
        good=int((scores>=val-1e-10).sum())
        rec=dict(method=method,n=15,correct=int((labels[core]==pred).sum()),hit1=int(((labels[core]==1)&(pred==1)).sum()),
                 hit2=int(((labels[core]==2)&(pred==2)).sum()),balanced=f'{val:.6f}',permutations=len(scores),
                 ge=good,p_ge=f'{good/len(scores):.6f}')
        metrics.append(rec)
        print(rec)
        for j,k in enumerate(np.flatnonzero(core)):
            testrows.append(dict(method=method,**counts[k],predicted=pred[j],sqdist_2_minus_1=f'{delta[j]:.7f}'))
        for k in np.flatnonzero(~core):
            distances=np.linalg.norm(features-features[k],axis=1)
            rank=0
            for pos in np.argsort(distances,kind='stable'):
                if pos==k: continue
                rank+=1
                ranking.append(dict(method=method,anchor=keys[k],candidate=keys[pos],hand=labels[pos],rank=rank,distance=f'{distances[pos]:.7f}'))
                if labels[pos]==5:print(f'  {keys[k]} -> {keys[pos]} rank {rank}')
    write(prefix+'_scores.tsv',metrics);write(prefix+'_test.tsv',testrows);write(prefix+'_ranks.tsv',ranking)
    write(prefix+'_counts.tsv',counts)
def predictions(x,y,q):
    score=np.empty(len(y),float)
    for fold in np.unique(q):
        train=(q!=fold)
        a=x[train&(y==1)].mean(axis=0);b=x[train&(y==2)].mean(axis=0)
        test=x[~train]
        score[~train]=((test-b)**2).sum(axis=1)-((test-a)**2).sum(axis=1)
    assert np.all(np.abs(score)>1e-12)
    return np.where(score>0,1,2),score
def balanced(y,p):
    return np.mean([np.mean(p[y==i]==i) for i in [1,2]])
if __name__=='__main__':
    if len(sys.argv)>1:collect(Path(sys.argv[1]))
    summarize()
