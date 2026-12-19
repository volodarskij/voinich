"""Ending prediction with simultaneous leave-prefix-and-folio-out validation."""
import csv, json, re, sys, collections
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
A=D.parents[1]
sys.path.insert(0,str(A/'stage30'))
import iv

P=[r['start'] for r in csv.DictReader((A/'sixprobe/five.tsv').open(),delimiter='\t')]
E='ey edy eey eedy y'.split()
TARGET={p+e:(p,i) for p in P for i,e in enumerate(E)}
assert len(TARGET)==70
def folio(addr):
    return int(re.match('f([0-9]+)',addr)[1])
def features(w):
    if w in TARGET:return '@'
    return w if w and '?' not in w else '?'
BINS={}
def load():
    base=[(loc,words) for part in json.loads((A/'open56/data.json').read_text()) for par in part for loc,words in par.items()]
    skip={folio(loc) for loc,_ in base}
    for source in ('open56','ZL','IT'):
        lines=base if source=='open56' else [(r.name,r.words) for r in iv.read(source) if r.kind.startswith('P') and folio(r.p) not in skip]
        for loc,words in lines:
            for i,w in enumerate(words):
                if w not in TARGET:continue
                l=features(words[i-1]) if i else '^'
                r=features(words[i+1]) if i+1<len(words) else '$'
                p,y=TARGET[w]
                n=len(words)
                BINS[source,loc,i+1]='first' if i==0 else 'last' if i==n-1 else (3*(2*i-1))//(2*(n-2))
                yield source,folio(loc),loc,i+1,p,y,l,r

rows=list(load())
assert sum(r[0]=='open56' for r in rows)==1706
def score(task, control=False, B=499, strict=False, side='both', position=False, keep_e=False):
    data=[r for r in rows if task=='five' or r[5]<4]
    if strict:data=[r for r in data if not set(r[-2:]) & {'^','$','?','@'}]
    y=np.array([r[5] for r in data])
    if task=='double':y=y//2
    if task=='d':y=y%2
    K=5 if task=='five' else 2
    n=len(data)
    strata=collections.defaultdict(list)
    train=collections.defaultdict(list)
    sets=collections.defaultdict(list)
    feat=[]
    for i,(s,f,addr,j,p,_,l,r) in enumerate(data):
        if control:l='control'+str(y[i])
        ft=(l,l[-2:],r,r[:2])
        feat.append(ft if side=='both' else ft[:2]*2 if side=='left' else ft[2:]*2)
        strata[s,f,p].append(i)
        if s=='open56':train[f,p].append(i)
        sets[s,'all'].append(i)
        if not strict and '@' not in (l,r):sets[s,'isolated'].append(i)
        sets[s,p].append(i)
    rng=np.random.default_rng(20261215)
    ys=np.tile(y,(B+1,1))
    shuffle=strata
    if position:
        shuffle=collections.defaultdict(list)
        for i,(s,f,addr,j,p,_,l,r) in enumerate(data):
            shuffle[s,f,p,BINS[s,addr,j],data[i][5]//2 if keep_e else 0].append(i)
    for ids in shuffle.values():
        if len(ids)>1 and B:ys[1:,ids]=rng.permuted(ys[1:,ids],axis=1)
    # Training labels are permuted within whole strata. Thus the frequency
    # baseline and all training group sizes are constant across repetitions.
    base=np.zeros((n,K))
    features=[collections.defaultdict(set) for _ in range(4)]
    for i in range(sum(map(len,train.values()))):
        for j,t in enumerate(feat[i]):features[j][t].add(i)
    groups=collections.defaultdict(list)
    for (source,f,p),ids in strata.items():
        valid={j for (f2,p2),idx in train.items() if f2!=f and p2!=p for j in idx}
        counts=np.bincount(y[list(valid)],minlength=K)
        base[ids]=(counts+.5)/(len(valid)+.5*K)
        for i in ids:
            for j,t in enumerate(feat[i]):
                matches=tuple(sorted(features[j][t]&valid))
                groups[matches].append(i)
    # Score the true class on every permutation. Compute other classes only
    # for the unshuffled sample, to report accuracy and the full predictions.
    prob=np.zeros((B+1,n))
    pred=np.zeros_like(base)
    offset=np.arange(B+1)[:,None]*K
    for matches,ids in groups.items():
        idx,multiplicity=np.unique(ids,return_counts=True)
        a=len(matches)
        raw=np.bincount((offset+ys[:,matches]).ravel(),minlength=(B+1)*K).reshape(B+1,K)
        div=(multiplicity/(4*(a+10)))[None,:]
        truth=ys[:,idx]
        prob[:,idx]+=(raw[np.arange(B+1)[:,None],truth]+10*base[idx,truth])*div
        pred[idx]+=(raw[0]+10*base[idx])*div.T
    assert np.allclose(pred.sum(1),1)
    assert np.allclose(pred[np.arange(n),y],prob[0])
    diff=np.log2(prob/base[np.arange(n),ys])
    hits=pred.argmax(1)==y
    basic=base.argmax(1)==y
    if strict and task=='d' and side=='both' and not position:
        for s in ('open56','ZL','IT'):
            ss=sets[s,'all']
            for title,positions in [('after_l',[i for i in ss if data[i][-2].endswith('l')]),('before_l',[i for i in ss if data[i][-1].startswith('l')])]:
                nums=ys[:,positions].sum(1)
                print(s,title,len(positions),nums[0],round(nums[1:].mean(),2),int(sum(abs(nums[1:]-nums[1:].mean())>=abs(nums[0]-nums[1:].mean()))),flush=True)
    for (s,subset),idx in sets.items():
        vals=diff[:,idx].mean(1)
        if (control or strict or position) and subset!='all':continue
        row=[s,task if not control else 'artificial',subset,len(idx),int(basic[idx].sum()),int(hits[idx].sum()),f'{vals[0]:.6f}']
        if strict:row[1]+='_strict_'+side
        if position:row[1]+='_byposition'
        if keep_e:row[1]+='_keep_e'
        if B:
            row.extend([f'{vals[1:].mean():.6f}',int(sum(vals[1:]>=vals[0]-1e-12)),B])
        else:row.extend(['-','-','-'])
        if subset in ('all','isolated'): print(*row,flush=True)
        summary.writerow(row)
    if not control and not strict and task=='five':
        with (D/'predictions.tsv').open('w') as stream:
            out=csv.writer(stream,delimiter='\t',lineterminator='\n')
            out.writerow('source folio line index start ending left right baseline prediction gain_bits'.split()+E)
            for i,(s,f,loc,j,p,label,l,r) in enumerate(data):
                out.writerow([s,f,loc,j,p,E[label],l,r,E[base[i].argmax()],E[pred[i].argmax()],f'{diff[0,i]:.6f}',*[f'{x:.6f}' for x in pred[i]]])
if __name__=='__main__':
    with (D/'scores.tsv').open('w') as stream:
        summary=csv.writer(stream,delimiter='\t',lineterminator='\n')
        summary.writerow('source task subset n baseline_hits context_hits gain_bits shuffle_mean_bits ge_count shuffles'.split())
        for task in ('five','double','d'):
            score(task)
        score('five',True,0)
        for task in ('five','double','d'):
            score(task,strict=True)
        for side in ('left','right'):
            score('d',strict=True,side=side)
        for strict in (False,True):
            score('d',strict=strict,position=True)
        for strict in (False,True):
            score('d',strict=strict,position=True,keep_e=True)
