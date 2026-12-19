"""Reproduce the conditional copy experiment with Python 3 and NumPy."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
            'NUMEXPR_NUM_THREADS', 'BLIS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[key] = '1'
if hasattr(os, 'sched_getaffinity'):
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
import sys, hashlib, re, csv, json, itertools
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import iv

N = 8192
BASE = 39739
FAMILY = re.compile('(.*?)(i+)n$')
def split(p):
    n = int(re.match('f([0-9]+)',p)[1])
    return 'clue' if 75 <= n <= 84 else ('test' if n % 2 else 'train')

def prep(rows):
    tokens, pairs = [], []
    for r in rows:
        masks, ids, ws = [], [], r.words
        for i,w in enumerate(ws):
            m = FAMILY.fullmatch(w)
            masks.append(m[1]+'#n' if m else w)
            ids.append(len(tokens) if m else -1)
            if m:
                edge = 'start' if i == 0 else ('end' if i == len(ws)-1 else 'in')
                tokens.append((len(m[2]),m[1],r.p,r.lang,edge,split(r.p),-1,''))
        for i,k in enumerate(ids):
            if k < 0: continue
            for j in range(i-1,max(-1,i-5),-1):
                if not ws[j]: break
                if masks[i] != masks[j]: continue
                echo = any(0 <= j+a and i+a < len(ws) and masks[i+a]
                           and masks[i+a] == masks[j+a] for a in [-1,1])
                kind = 'adjacent' if i-j==1 else ('echo' if echo else 'near')
                tokens[k] = (*tokens[k][:-2],ids[j],kind)
                break
            for kind,gap,width in [('B',2,3), ('E',3,5), ('S',3,6)]:
                if i+width > len(ws) or not all(ws[i:i+width]): continue
                if masks[i] != masks[i+gap]: continue
                if gap == 3 and masks[i+1] != masks[i+4]: continue
                if width == 6 and ws[i+2][0] != ws[i+5][0]: continue
                pairs.append(dict(kind=kind, p=r.p, name=r.name, n=i+1,
                             a=k, z=ids[i+gap], prefix=tokens[k][1],
                             ws=ws[i:i+width], ids=ids[i:i+width], masks=masks[i:i+width],
                             cuts=r.cuts[i:i+width-1], part=split(r.p)))
    return tokens,pairs

def background(toks,K):
    """Empirical page profile. Global predictors use training leaves only."""
    train = np.zeros(K)
    base, lang, page, edge = [defaultdict(lambda:np.zeros(K)) for _ in range(4)]
    for y,p,f,l,e,s,d,t in toks:
        page[p,f][y-1] += 1
        if s == 'train':
            train[y-1] += 1
            base[p][y-1] += 1
            lang[p,l][y-1] += 1
            edge[e][y-1] += 1
    def norm(a): return a/a.sum()
    def prob(tok,loo):
        y,p,f,l,e,s,d,t = tok
        discount = np.zeros(K)
        if loo:
            assert s=='train'
            discount[y-1] = 1
        glob = norm(train-discount+0.5)
        stem = norm(base[p]-discount+10*glob)
        dialect = norm(lang[p,l]-discount+10*stem)
        local = norm(page[p,f]-discount+6*dialect)
        pos = norm(edge[e]-discount+30*glob)
        return norm(local*pos/glob)
    pars = {}
    for kind in ['adjacent','near','echo']:
        kids = [t for t in toks if t[5]=='train' and t[7]==kind]
        saved = sum(int(t[0]==toks[t[6]][0]) for t in kids)
        bg = np.array([prob(t,True)[toks[t[6]][0]-1] for t in kids])
        lo,hi = -12.,12.
        for _ in range(70):
            x = (lo+hi)/2
            m = np.exp(x)
            expected = (m*bg/(1+(m-1)*bg)).sum()
            # Eight neutral pseudo-observations at baseline odds of one.
            if expected + 8*m/(1+m) < saved + 4: lo=x
            else: hi=x
        pars[kind] = dict(n=len(kids), same=saved,
                          expected_loo=float(bg.sum()), odds=float(m))
    return np.array([prob(t,False) for t in toks]),pars

def draw(toks,probs,params,model,seed):
    # First column is always the observed manuscript.
    rng = np.random.default_rng(seed)
    y = np.array([t[0] for t in toks],dtype=np.int8)
    out = np.empty((len(y),N+1),dtype=np.int8)
    out[:,0] = y
    if model=='C0':
        groups = defaultdict(list)
        for k,t in enumerate(toks): groups[t[1:3]].append(k)
        for g in groups.values():
            if len(set(y[g])) == 1: out[g,1:] = y[g,None]
            else: out[g,1:] = rng.permuted(np.broadcast_to(y[g,None],(len(g),N)),axis=0)
        return out
    for i,(*_,d,t) in enumerate(toks):
        p = probs[i]
        u = rng.random(N)
        cuts = np.cumsum(p)[:-1]
        if d==-1:
            out[i,1:] = 1+np.searchsorted(cuts,u)
        else:
            donor = out[d,1:]-1
            bump = p[donor]*(params[t]['odds']-1)
            u *= 1+bump
            v = np.ones(N,dtype=np.int8)
            for k,c in enumerate(cuts): v += u >= c + (donor<=k)*bump
            out[i,1:] = v
    return out

def equal_both(h,j,g,k,A):
    if h['masks'][j]!=g['masks'][k]: return False
    a,b=h['ids'][j],g['ids'][k]
    return a==-1 or A[a]==A[b]

def delta(h,A): return A[h['z']]-A[h['a']]

def figures(pairs,A):
    S = [h for h in pairs if h['kind']=='S']
    B = [h for h in pairs if h['kind']=='B']
    hits = {key:np.zeros(A.shape[1],bool) for key in
            ['specified','searched','S_change','B_dy_12','B_change_repeated','S_12']}
    for h in S:
        ok = (delta(h,A)!=0) & equal_both(h,1,h,4,A) & np.logical_not(equal_both(h,2,h,5,A))
        hits['S_change'] |= ok
        if h['prefix']=='da' and h['ws'][1]=='chey' and h['ws'][2].startswith('l'):
            hits['S_12'] |= ok & (A[h['a']]==1) & (A[h['z']]==2)
    for r,s in itertools.combinations(B,2):
        if r['p']==s['p'] or r['prefix']!=s['prefix'] or r['masks'][1]!=s['masks'][1]: continue
        def match(q): return (A[r['a']]==A[q['a']]) & (A[r['z']]==A[q['z']])
        ok = (delta(r,A)!=0) & match(s) & equal_both(r,1,s,1,A)
        hits['B_change_repeated'] |= ok
        if r['prefix']=='da' and r['ws'][1]=='dy':
            hits['B_dy_12'] |= ok & (A[r['a']]==1) & (A[r['z']]==2)
        for h in S:
            if h['prefix']!=r['prefix']: continue
            hits['searched'] |= (ok & match(h) & equal_both(h,1,h,4,A)
                                 & np.logical_not(equal_both(h,2,h,5,A)))
    hits['specified'] = hits['S_12'] & hits['B_dy_12']
    assert np.all(hits['specified']<=hits['searched'])
    return {k:dict(obs=int(v[0]),count=int(v[1:].sum()),freq=float(v[1:].mean())) for k,v in hits.items()}

def summary(v):
    x=v[1:]
    return dict(obs=int(v[0]),mean=float(x.mean()),sd=float(x.std()),
                central95=np.quantile(x,[0.025,0.975],method='inverted_cdf').tolist(),
                upper_p=(1+int((x>=v[0]).sum()))/len(v))

def direction(pairs,A):
    counts = {k:np.zeros(A.shape[1],dtype=np.int16) for k in ['plus','minus','same','other']}
    for h in pairs:
        if h['kind']=='S': continue  # included in expanded E
        ok = True if h['kind']=='B' else equal_both(h,1,h,4,A)
        d=delta(h,A)
        counts['plus'] += (d==1)&ok
        counts['minus'] += (d==-1)&ok
        counts['same'] += (d==0)&ok
        counts['other'] += (np.abs(d)>1)&ok
    counts['D']=counts['plus']-counts['minus']
    counts['changed']=counts['plus']+counts['minus']+counts['other']
    return {k:summary(v) for k,v in counts.items()}

def export_pairs(book,pairs,obs):
    with open(HERE/(book+'_windows.tsv'),'w') as fout:
        w=csv.writer(fout,delimiter='\t',lineterminator='\n')
        w.writerow(['kind','part','row','offset_1','prefix','delta','window','cuts'])
        for h in pairs:
            w.writerow([h['kind'],h['part'],h['name'],h['n'],h['prefix'],int(delta(h,obs)),
                        ' '.join(h['ws']),''.join(h['cuts'])])

def describe(pairs,A):
    test=[h for h in pairs if h['part']=='test']
    return dict(windows=dict(Counter(h['kind'] for h in pairs)),
                heldout_windows=dict(Counter(h['kind'] for h in test)),
                joint=figures(pairs,A),heldout=direction(test,A),
                heldout_da=direction([h for h in test if h['prefix']=='da'],A),
                book=direction(pairs,A))

def main():
    report={'N':N,'plan_sha256':hashlib.sha256((HERE/'PLAN.md').read_bytes()).hexdigest()}
    for j,book in enumerate(['ZL','IT']):
        rows=iv.read(book)
        toks,pairs=prep(rows)
        obs=np.array([t[0] for t in toks])
        export_pairs(book,pairs,obs)
        probs,pars=background(toks,max(obs))
        entry=report[book]=dict(categories=dict(Counter(t[0] for t in toks)),params=pars,
                   sha256=hashlib.sha256(iv.FILES[book].read_bytes()).hexdigest())
        for i,m in enumerate(['C1','C0']):
            seed=BASE+2*j+i
            A=draw(toks,probs,pars,m,seed)
            assert A.min()>=1 and A.max()<=max(obs)
            assert np.all(A[:,0]==obs)
            results=entry[m]=describe(pairs,A)
            results['seed']=seed
            results['explicit_stops_only']=describe([h for h in pairs if set(h['cuts'])=={'.'}],A)
            print(book,m,results['joint'],results['heldout']['D'],flush=True)
            del A
    (HERE/'result.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__': main()
