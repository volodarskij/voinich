"""Visual similarity and transfer of frozen out-of-quire predictions. Python 3 + NumPy."""
import csv
import hashlib
import itertools
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
AN = HERE.parents[1]
AI = AN / 'ai33/scribe'
sys.path.insert(0, str(AN / 'stage30'))
from iv import FILES, read

ANNOT = AN / 'herbal_features.json'
FIELDS = ('flower_color', 'flower_shape', 'leaf_shape', 'root_type')
PERMS = 19999
SEED = 811007
NBOOK = 300

def tsv(name, rows):
    with (HERE/name).open('w', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n', delimiter='\t')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(float(v), 8) if isinstance(v, (float, np.floating)) else v
                             for k,v in row.items()})

def digest():
    paths = [HERE/'plan.md', HERE/'test_topic.py', ANNOT, AN/'stage30/iv.py',
             AI/'prepare.py', AI/'net.py']
    for ed in FILES:
        paths += [FILES[ed], AI/ed/'positions.tsv', AI/ed/'base.npz']
    import os
    return ''.join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {os.path.relpath(p,HERE)}\n" for p in paths)

def selection(ed):
    ill = json.loads(ANNOT.read_text())
    pages = re.findall(r'^<(f\d+[rv]\d?)>', FILES[ed].read_text(), re.M)
    assert len(set(pages)) == len(pages)
    meta = {r.p:(r.q,r.hand,r.lang,r.ill) for r in read(ed) if r.kind=='P0'}
    assert set(meta) <= set(pages)
    borders = []
    eligible = 0
    for a,b in zip(pages,pages[1:]):
        if not (a in meta and b in meta): continue
        q,h,l,i = meta[a]
        if h=='-' or l not in ('A','B') or meta[b][:3]!=(q,h,l): continue
        eligible += 1
        if meta[b][3]!=i:
            borders.append(dict(edition=ed, source=a, target=b, q=q, hand=h, lang=l,
                                before=i, after=meta[b][3]))
    print(ed, 'pages',len(pages),'P0',len(meta),'eligible borders',eligible,'switches',len(borders))

    bins = defaultdict(list)
    for p in pages:
        if p[-1]!='r':continue
        v = p[:-1]+'v'
        if not all(s in meta and ill.get(s,{}).get('is_single_plant') for s in [p,v]): continue
        if meta[p]==meta[v] and meta[p][3]=='H':
            assert pages[pages.index(p)+1]==v
            bins[meta[p][:3]].append(p[:-1])
    groups = {k:g for k,g in bins.items() if len(g)>=3}
    names = [a+s for leaves in groups.values() for a in leaves for s in 'rv']
    group = [meta[p][:3] for p in names]
    # The integer for a feature value includes its column. The same label in
    # two different columns thus has two independent codes in the simulation.
    raw = [(f,ill[a][f]) for a in names for f in FIELDS]
    codes = {label:i for i,label in enumerate(sorted(set(raw)))}
    features = np.array([codes[label] for label in raw]).reshape(len(names),4)
    pairs = [(names.index(a+'r'),names.index(b+'r')) for leaves in groups.values()
             for a,b in itertools.combinations(leaves,2)]
    adjacent = [(names.index(a),names.index(b)) for a,b in zip(pages,pages[1:])
                if a in names and b in names and meta[a]==meta[b]]
    assert all(pages.index(names[j])>pages.index(names[i+1]) for i,j in pairs)
    print(ed,'retained',len(names),'pairs',len(pairs),'adjacent',len(adjacent))
    return names,group,features,np.array(pairs),np.array(adjacent),borders

def data(ed,task,names):
    with (AI/ed/'positions.tsv').open() as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    with np.load(AI/ed/'base.npz') as arr:
        assert np.array_equal(arr['y'], [int(r['label'])+2*int(r['task']) for r in rows])
        p = arr['v'][:,:,:6].astype(float).mean(0)
    idx = np.array([i for i,r in enumerate(rows) if int(r['task'])==task and r['page'] in names])
    y = np.array([int(rows[i]['label']) for i in idx])
    masks = np.array([rows[i]['mask'] for i in idx])
    p = p[idx,2:] if task else p[idx,:2]
    assert (p>0).all() and np.allclose(p.sum(1),1)
    p = p/p.sum(1,keepdims=True)
    locs = np.array([names.index(rows[i]['page']) for i in idx])
    sub = [np.flatnonzero(locs==j) for j in range(len(names))]
    print(ed,'prefix' if task else 'kt',len(y),'positions',sum(len(t)==0 for t in sub),'empty pages')
    return p,y,masks,locs,sub

def assignments(group,features,pairs,adj,seed=SEED,n_perm=PERMS):
    # Shuffle pairs of drawings, never outcomes. Keep r of each pair on r.
    rng = np.random.default_rng(seed)
    alloc = np.tile(np.arange(len(group)),(n_perm+1,1))
    for k in sorted(set(group)):
        cols = np.array([i for i,g in enumerate(group) if g==k and i%2==0])
        arr = cols[np.argsort(rng.random((n_perm,len(cols))),axis=1)]
        alloc[1:,cols],alloc[1:,cols+1] = arr,arr+1
    sim = (features[:,None,:]==features[None,:,:]).sum(2).astype(np.int8)
    def matches(src,tgt):
        return sim[alloc[:,src],alloc[:,tgt]]
    i,j = pairs.T
    direct = matches(i,j)+matches(i+1,j+1)
    crossed = matches(i,j+1)+matches(i+1,j)
    delta = direct-crossed
    return delta, matches(*adj.T), direct[0], crossed[0]

def loss_grid(dat,edges,exclude=False):
    """Mean loss on a fixed target, with and without each donor."""
    p,y,masks,locs,sub = dat
    observed = np.eye(p.shape[1])[y]
    base = -np.log2(p[np.arange(len(y)),y])
    losses = {}
    for i,j in edges:
        a,b = sub[i],sub[j]
        if not len(a) or not len(b):continue
        if exclude:
            keep = (masks[b,None]!=masks[a][None,:]).astype(float)
        else:
            keep = np.ones((1,len(a)))
        ratios = (2+keep@observed[a])/(2+keep@p[a])
        q = p[b]*ratios
        q /= q.sum(1,keepdims=True)
        changed = -np.log2(q[np.arange(len(b)),y[b]])
        losses[i,j] = float(changed.mean()),float(base[b].mean())
    return losses

def avg_gain(sign,contrast):
    n = np.count_nonzero(sign,axis=1)
    assert (n>0).all()
    return sign@contrast/n

def pvalue(x):
    return float((1+np.sum(x[1:]>=x[0]-1e-12))/len(x))

def paired(names,group,pairs,losses,perm,sub,tag):
    delta,_,direct,crossed = perm
    t = []
    keep = []
    for n,(i,j) in enumerate(pairs):
        if not all((a,b) in losses for a in (i,i+1) for b in (j,j+1)):continue
        keep.append(n)
        d = (losses[i,j][0]+losses[i+1,j+1][0])/2
        c = (losses[i,j+1][0]+losses[i+1,j][0])/2
        base = (losses[i,j][1]+losses[i,j+1][1])/2
        s = int(np.sign(delta[0,n]))
        q,h,l = group[j]
        t.append(dict(**tag, q=q, hand=h, lang=l, donor=names[i][:-1], target=names[j][:-1],
                      direct_matches=int(direct[n]), crossed_matches=int(crossed[n]),
                      direct=d, crossed=c, base=base, gain=(c-d)*s if s else ''))
    raw = np.array([r['crossed']-r['direct'] for r in t])
    sign = np.sign(delta[:,keep])
    mask = sign[0]!=0
    stat = avg_gain(sign,raw)
    qs = np.array([r['q'] for r in t])
    summary = []
    for q in ['all',*sorted(set(qs))]:
        sel = mask & ((qs==q) if q!='all' else True)
        values = np.array([raw*sign[0],[r['direct']+r['crossed'] for r in t],
                           [r['base'] for r in t]])[:,sel]
        gain,total,base = values.mean(1)
        if q=='all':
            assert np.isclose(gain,stat[0])
            p,drop = pvalue(stat),''
        else:
            p,drop = '', (raw*sign[0])[mask&(qs!=q)].mean()
        pages = {j+k for (i,j),ok in zip(pairs[keep],sel) if ok for k in range(2)}
        summary.append(dict(**tag,q=q,all_pairs=len(raw) if q=='all' else int((qs==q).sum()),
                            non_tied=int(sel.sum()),targets=len(pages),
                            positions=sum(len(sub[j]) for j in pages),base=base,
                            similar=(total-gain)/2,other=(total+gain)/2,gain=gain,
                            p=p,omit_q_gain=drop))
    print(summary[0])
    return t,summary,keep,raw

def neighbours(names,group,adj,losses,perm,sub,tag):
    rows = []
    keep = []
    cells = defaultdict(list)
    for n,(i,j) in enumerate(adj):
        if (i,j) not in losses: continue
        cells[group[j],i%2].append(len(rows))
        keep.append(n)
        loss,base = losses[i,j]
        q,h,l = group[j]
        rows.append(dict(**tag,q=q,hand=h,lang=l,donor=names[i],target=names[j],
                         n=len(sub[j]),matches=int(perm[1][0,n]),loss=loss,base=base,gain=base-loss))
    x = perm[1][:,keep].astype(float)
    y = np.array([r['gain'] for r in rows])
    for cell in cells.values():
        x[:,cell] -= x[:,cell].mean(1,keepdims=True)
        y[cell] -= y[cell].mean()
    denom = (x*x).sum(1)
    assert (denom>0).all()
    beta = x@y/denom
    summary = []
    for q in ['all',*sorted(set(r['q'] for r in rows))]:
        sel = np.array([q=='all' or q==r['q'] for r in rows])
        z = x[0,sel]
        summary.append(dict(**tag,q=q,borders=int(sel.sum()),varying=int(np.count_nonzero(z)),
                            positions=sum(r['n'] for r,ok in zip(rows,sel) if ok),
                            mean_gain=np.mean([r['gain'] for r,ok in zip(rows,sel) if ok]),
                            slope=(z@y[sel])/(z@z) if z@z else '',p=pvalue(beta) if q=='all' else ''))
    print(summary[0])
    return rows, summary

def power(dat,features,pairs,delta,keep,raw,seed=SEED+1,levels=(0.,.1,.2,.4,.8)):
    """Vectorise LLR on fixed positions for many independent synthetic books."""
    p,y,_,locs,sub = dat
    # Condition on model inputs. Each draw only changes response labels.
    def contrasts(ys):
        n = len(ys)
        observed = np.eye(p.shape[1])[ys]
        counts = [observed[:,ix,:].sum(1) for ix in sub]
        coeff = [(c+2)/(p[ix].sum(0)+2) for c,ix in zip(counts,sub)]
        def diff(i,j):
            # Mean loss with i.v minus mean loss with i.r
            def change(a):
                q = coeff[a]@p[sub[j]].T
                return np.log2(q).mean(1)-(np.log2(coeff[a])*counts[j]).sum(1)/len(sub[j])
            return change(i+1)-change(i)
        return np.array([(diff(i,j)-diff(i,j+1))/2 for i,j in pairs[keep]])
    assert np.allclose(contrasts(y[None,:])[:,0],raw,atol=1e-12)
    out = []
    rng = np.random.default_rng(seed)
    signs = np.sign(delta[:500,keep])
    for d in levels:
        shape = NBOOK,len(y)
        draws = rng.random(shape)
        generated = (draws[:,:,None]>p.cumsum(1)[None,:,:]).sum(2)
        code = rng.integers(0,p.shape[1],size=(NBOOK,features.max()+1))
        field = rng.integers(0,4,size=shape)
        specific = code[np.arange(NBOOK)[:,None],features[locs,field]]
        ys = np.where(rng.random(shape)<d,specific,generated)
        g = signs@contrasts(ys)/np.count_nonzero(signs,axis=1)[:,None]
        pv = (1+(g[1:]>=g[0]-1e-12).sum(0))/len(signs)
        out.append(dict(d=d,books=NBOOK,detected=int((pv<.05).sum()),rate=np.mean(pv<.05),
                        changed=np.mean(ys!=generated),mean_gain=np.mean(g[0])))
    return out

def main():
    allpairs,summary,adjacent,slopes,switches = [],[],[],[],[]
    for ed in FILES:
        names,group,features,pairs,adj,borders = selection(ed)
        switches+=borders
        edges = sorted({(i+a,j+b) for i,j in pairs for a in range(2) for b in range(2)}
                       | set(map(tuple,adj)))
        perm = assignments(group,features,pairs,adj)
        for task in (1,0):
            dat = data(ed,task,names)
            for exclude in (False,True):
                tag = dict(edition=ed,task='prefix' if task else 'kt',exclude_same=int(exclude))
                losses = loss_grid(dat,edges,exclude)
                detail,agg,keep,raw = paired(names,group,pairs,losses,perm,dat[-1],tag)
                allpairs+=detail
                summary+=agg
                detail,agg = neighbours(names,group,adj,losses,perm,dat[-1],tag)
                adjacent+=detail
                slopes+=agg
                if ed=='ZL' and task==1 and not exclude:
                    tsv('power.tsv',power(dat,features,pairs,perm[0],keep,raw))
    for name,rows in [('pairs',allpairs),('summary',summary),('neighbours',adjacent),
                      ('slopes',slopes),('switches',switches)]:tsv(name+'.tsv',rows)
    (HERE/'inputs.sha256').write_text(digest())

if __name__=='__main__':main()
