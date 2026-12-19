"""Which part of page adaptation is specific to the current page? Post-hoc test."""
from collections import defaultdict
import re,sys
import numpy as np
import torch
from unittest.mock import patch
import net
from score import getrows,flip,tsv
from follow import contexts
from prepare import read,HERE

def pair_map(edition,rows):
    groups=defaultdict(set)
    lines=defaultdict(list)
    by_name={}
    for r in read(edition):
        if r.kind!='P0': continue
        by_name[r.name]=(r.p,len(lines[r.p]))
        lines[r.p].append(r)
        groups[(r.q,r.hand,r.ill,r.lang)].add(r.p)
    def leaf(p):return re.match(r'^f[0-9]+',p)[0]
    examples=[]
    for i,row in enumerate(rows):
        p,k=by_name[row['id'].rsplit('.',1)[0]]
        if not k:continue
        group=groups[tuple(row[j] for j in ('q','hand','ill','lang'))]
        for alt in sorted(group):
            if leaf(alt)==leaf(p) or len(lines[alt])<=k:continue
            examples.append((i,p,alt,k))
    return examples,lines

def compare(edition):
    d=net.data(edition)
    folder=HERE/edition
    rows=getrows(folder)
    ex,lines=pair_map(edition,rows)
    n=len(rows)
    all_features=contexts(edition,rows)
    d['heads'][:]=torch.from_numpy(all_features[:,1,None,None,:]).float()
    # Directly reconstruct donor vectors. No eligible word is required on a donor's next line.
    from prepare import category
    partial={}
    for p,ls in lines.items():
        for t in (0,1):
            count=np.zeros(7)
            for k,line in enumerate(ls):
                partial[p,k,t]=count[1:]/max(count.sum(),1)
                count+=np.bincount([category(w,t) for w in line.words],minlength=7)
    by_target=np.array([i for i,*_ in ex])
    x=torch.from_numpy(np.stack([partial[alt,k,int(rows[i]['task'])] for i,_,alt,k in ex])).float()
    assert np.allclose(np.stack([partial[p,k,int(rows[i]['task'])] for i,p,_,k in ex]),all_features[by_target,1])
    target=d['y'].numpy()
    folds=d['f'].numpy()
    own=np.load(folder/'SPAM_page.npz')['v']
    alt=np.zeros(len(ex))
    for f in range(4):
        models=[]
        original=net.Writer
        def factory(*args):
            m=original(*args)
            models.append(m)
            return m
        with patch.object(net,'Writer',factory):
            for seed,j in zip(net.SEEDS,range(2)):
                te,result=net.fit('SPAM',d,f,seed)
                assert np.allclose(own[j,te,:],result[:,:6],atol=1.e-6)
        with torch.inference_mode():
            for section in torch.where(torch.as_tensor(folds[by_target])==f)[0].split(2048):
                idx=by_target[section.numpy()]
                sample={k:v[idx] for k,v in d.items() if k in ['z','valid','form','c','ptype','sources','features']}
                sample['heads']=x[section,None,None,:].expand(-1,3,3,-1)
                j=torch.arange(len(section))
                pp=sum(model(sample,j)[0] for model in models)/len(models)
                alt[section.numpy()]=-np.log2(pp[j,target[idx]].numpy())
    total=np.bincount(by_target,minlength=n)
    delta_alt=np.bincount(by_target,weights=alt,minlength=n)/np.maximum(total,1)
    delta_own=-np.log2(own.mean(0)[np.arange(n),target])
    qs=np.array([r['q'] for r in rows])
    summary=[]
    for task in ('kt','prefix'):
        all_sel=(total>0)&((target<2)==(task=='kt'))
        for label in ['all',*sorted(set(qs[all_sel]))]:
            sel=all_sel if label=='all' else all_sel&(qs==label)
            gain=(delta_alt-delta_own)[sel]
            summary.append(dict(task=task,quire=label,n=sel.sum(),alternatives=total[sel].sum(),own=round(delta_own[sel].mean(),6),foreign=round(delta_alt[sel].mean(),6),gain=round(gain.mean(),6),
                              **(flip(gain,qs[sel]) if label=='all' else {})))
            if label=='all':print(edition,summary[-1],flush=True)
    tsv(folder/'substitution.tsv',summary)
if __name__=='__main__':compare(sys.argv[1])
