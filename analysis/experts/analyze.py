"""Frozen assignment on training lines, then position, ablation and cost tests on T."""
from itertools import permutations
import numpy as np
from make_data import HERE as D,write
from pathlib import Path
import csv
SEEDS=(173,521,937)
ABC='oeaydiklrtnqshcpfmg'
ROLES=('first','inner','last')

def read(path):
    with open(path) as f:return list(csv.DictReader(f,delimiter='\t'))

def collect(ed,part,direction,seed):
    with np.load(D/f'out/{ed}_{part}_{direction}_{seed}.npz') as z:
        return {k:z[k] for k in z.files}

class Corpus:
    def __init__(self,ed,part,direction):
        self.rows=read(D/f'data/{ed}_{part}.tsv')
        self.gold=read(D/f'data/{ed}_{part}_gold.tsv')
        self.n=np.array([len(r['text']) for r in self.rows])
        self.pos=np.r_[0,self.n.cumsum()]
        self.ids=[r['id'] for r in self.rows]
        self.leaves,self.which=np.unique([s.split('.')[0][:-1] for s in self.ids],return_inverse=True)
        self.f=np.repeat(self.which,self.n)
        self.role=np.full(self.pos[-1],-1,dtype=int)
        self.prev=np.empty(self.pos[-1],dtype=int)
        self.y=np.empty_like(self.prev)
        for i,(r,a) in enumerate(zip(self.rows,self.gold,strict=True)):
            x=r['text'];words=a['words'].split()
            assert r['id']==a['id'] and ''.join(words)==x
            t=self.pos[i]
            self.y[t:t+len(x)]=[ABC.index(ch) for ch in x]
            context='^'+x[:-1] if direction=='fwd' else x[1:]+'^'
            self.prev[t:t+len(x)]=[(ABC+'^').index(ch) for ch in context]
            for j,w in enumerate(words):
                n=len(w)
                if 0<j<len(words)-1 and n>=3:
                    self.role[t:t+n]=[0]+[1]*(n-2)+[2]
                t+=n
            assert t==self.pos[i+1]

def assign(g,r):
    a=np.stack([g[r==j].mean(0) for j in range(3)])
    return np.array(max(permutations(range(4),3),key=lambda p:sum(a[j,s] for j,s in enumerate(p))))

def normalized(q):
    p=q.astype('d')
    return p/p.sum(axis=1,keepdims=True)

def score_one(train,test,z1,z2,meta):
    assert np.array_equal(train.n,z1['lengths']) and np.array_equal(test.n,z2['lengths'])
    g=normalized(z2['gate']);h=normalized(z1['gate'])
    truth=z2['py'].astype('d')
    match=assign(h,train.role)
    mix=(g*truth).sum(1)
    exclude=np.log2(mix[:,None]*(1-g)/(mix[:,None]-g*truth))
    base=np.log2(mix)
    winner=g.argmax(1)
    # Exact expected weighted hits from permuting winners on the same leaf
    # within each group of identical immediately preceding signs.
    groups=test.f*20+test.prev
    one_hot=np.eye(4)[winner]
    freq=np.stack([np.bincount(groups,weights=b) for b in one_hot.T],axis=1)
    expected=freq[groups]/np.bincount(groups)[groups,None]
    truth_labels=test.role
    eligible=truth_labels>=0
    grid=groups[eligible]
    count=np.bincount(grid,minlength=len(freq))
    tight=np.stack([np.bincount(grid,weights=b[eligible],minlength=len(freq)) for b in one_hot.T],axis=1)
    within=tight[groups]/np.maximum(count[groups,None],1)
    stats=[];contrast=[];assignment=[]
    for j in range(3):
        keep=truth_labels==j
        weights=g[keep].mean(0)
        harm=exclude[keep].mean(0)
        W=weights.argmax();H=harm.argmax()
        assignment.append(dict(**meta,role=ROLES[j],chosen=match[j]+1,most=W+1,worst_removed=H+1,
                   both=int(match[j]==W and W==H),n=int(keep.sum())))
        for x in range(4):
            stats.append(dict(**meta,role=ROLES[j],expert=x+1,mapped=int(match[j]==x),n=int(keep.sum()),
                weight=weights[x],wins=one_hot[keep,x].mean(),expected=expected[keep,x].mean(),
                drop=harm[x],solo=-np.log2(truth[keep,x]).mean()))
        contrast.append(np.array([np.bincount(test.f[keep],weights=v[keep]) for v in
            (np.ones(len(g)),one_hot[:,match[j]],expected[:,match[j]],within[:,match[j]])]))
    # Include the stop after the last symbol, using only training frequencies.
    go=normalized(z2['endgate'])
    end=z2['endprob'].astype('d')
    row=np.add.reduceat(-base,test.pos[:-1])-np.log2((go*end).sum(1))
    assert np.max(abs(row-z2['bits']))<.00015
    avg=normalized(np.vstack([z1['gate'],z1['endgate']])).mean(0)
    mode=meta['direction']
    prev_end=train.y[(train.pos[1:]-1) if mode=='fwd' else train.pos[:-1]]
    last=test.y[(test.pos[1:]-1) if mode=='fwd' else test.pos[:-1]]
    prior=np.tile(avg,(20,1))
    old=np.r_[train.prev,prev_end]
    oldg=normalized(np.vstack([z1['gate'],z1['endgate']]))
    for j in range(20):
        if (old==j).any():prior[j]=oldg[old==j].mean(0)
    costs={'moe':z2['bits']}
    for name,p,pe in [('uniform',np.full(4,.25),np.full(4,.25)),('average',avg,avg),
                       ('prev',prior[test.prev],prior[last])]:
        costs[name]=np.add.reduceat(-np.log2((p*truth).sum(1)),test.pos[:-1])-np.log2((pe*end).sum(1))
    usage=[]
    for e in range(4):
        usage.append(dict(**meta,expert=e+1,weight=g[:,e].mean(),wins=one_hot[:,e].mean(),drop=exclude[:,e].mean(),
                expected_conf=g.max(1).mean(),entropy=-np.mean((g*np.log2(g)).sum(1)),
                top_prev=' '.join((ABC+'^')[k] for k in np.argsort(-prior[:,e])[:4])))
    return stats,assignment,np.stack(contrast),costs,usage

def interval(a):
    x,y=np.quantile(a,[.025,.975])
    return dict(lo=x,hi=y)

def run(roles_only=False):
    hist=[];attribution=[];performance=[];acc=[];usage=[];byline=[];byleaf=[]
    for ed in ['ZL','IT']:
        for direction in ['fwd','rev']:
            train=Corpus(ed,'train',direction);test=Corpus(ed,'test',direction)
            assert len(test.leaves)==12
            idx=np.random.default_rng(795).integers(12,size=(19999,12))
            count=[];scores=[]
            for seed in SEEDS:
                z1=collect(ed,'train',direction,seed);z2=collect(ed,'test',direction,seed)
                parts=score_one(train,test,z1,z2,dict(ed=ed,direction=direction,seed=seed))
                hist.extend(parts[0]);attribution.extend(parts[1]);count.append(parts[2]);usage.extend(parts[4])
                if roles_only:continue
                costs=parts[3]
                for kind in (['dense','fixed'] if direction=='fwd' else ['dense']):
                    with np.load(D/f'out/{ed}_{kind}_{direction}_{seed}.npz') as z:
                        assert np.array_equal(test.n,z['lengths'])
                        costs[kind]=z['bits']
                if direction=='fwd':
                    old=read(D.parent/f'blindcuts/out/{ed}_char.tsv')
                    assert [r['id'] for r in old]==test.ids
                    costs['plain']=np.array([float(r['bits'+str(seed)]) for r in old])
                scores.append(costs)
            for seed,c in zip([*SEEDS,'mean'],[*count,np.mean(count,axis=0)]):
                v=c.sum(-1)
                expected=np.mean(v[:,2]/v[:,0]); observed=np.mean(v[:,1]/v[:,0])
                boot=c[:,:,idx].sum(-1)
                observed_boot=np.mean(boot[:,1]/boot[:,0],axis=0)
                change=observed_boot-np.mean(boot[:,2]/boot[:,0],axis=0)
                eligible=np.mean(v[:,3]/v[:,0])
                gap=observed_boot-np.mean(boot[:,3]/boot[:,0],axis=0)
                acc.append(dict(ed=ed,direction=direction,seed=seed,n=int(v[:,0].sum()),observed=observed,
                                expected=expected,diff=observed-expected,acc_lo=np.quantile(observed_boot,.025),
                                acc_hi=np.quantile(observed_boot,.975),**interval(change),
                                eligible=eligible,eligible_diff=observed-eligible,eligible_lo=np.quantile(gap,.025),
                                eligible_hi=np.quantile(gap,.975)))
            if roles_only:continue
            av={k:np.mean([s[k] for s in scores],axis=0) for k in scores[0]}
            def pooled(x):return np.bincount(test.which,weights=x)
            denom=pooled(test.n)
            for seed,s in zip([*SEEDS,'mean'],[*scores,av]):
                for k,v in s.items():
                    delta=pooled(v-s['moe'])
                    performance.append(dict(ed=ed,direction=direction,seed=seed,method=k,bpc=v.sum()/test.n.sum(),
                        benefit=delta.sum()/denom.sum(),**interval(delta[idx].sum(1)/denom[idx].sum(1)),
                        wins=int((delta>0).sum())))
            for j,key in enumerate(test.ids):
                byline.append(dict(ed=ed,direction=direction,id=key,n=test.n[j],**{k:v[j] for k,v in av.items()}))
            for j,f in enumerate(test.leaves):
                byleaf.append(dict(ed=ed,direction=direction,leaf=f,n=int(denom[j]),
                          **{k:pooled(v)[j]/denom[j] for k,v in av.items()}))
            print(ed,direction,'done',flush=True)
    for name,rows in [('roles',hist),('chosen',attribution),('classification',acc),('usage',usage),
                      ('scores',performance),('lines',byline),('leaves',byleaf)]:
        if rows:
            if name in ['lines','leaves']:rows=[dict({'plain':'','fixed':''},**r) for r in rows]
            write(D/f'out/{name}.tsv',rows)

if __name__=='__main__':run()
