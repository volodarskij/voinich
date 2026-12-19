"""Predict suffix contrasts from layout with cross-fitting over initial strings and leaves."""
import csv, json, re, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
HERE = Path(__file__).resolve().parent
A = HERE.parents[1]
sys.path.insert(0,str(A/'stage30'))
import iv
addr = {a:w for g in json.loads((A/'open56/data.json').read_text()) for p in g for a,w in p.items()}
def fol(x):
    return re.match(r'f\d+',x)[0]
skip = {fol(a) for a in addr}
assert len(skip) == 11
starts = [r['start'] for r in csv.DictReader((A/'sixprobe/five.tsv').open(),delimiter='\t')]
ends = 'ey edy eey eedy y'.split()
parse = {s+e:(s,e) for s in starts for e in ends}
assert len(parse)==70
features = ['ridge','first','last','relative','para_first','para_last','other_tokens','other_chars']
B = 4999
rng = np.random.default_rng(76332)
def load(source,strict=False,inside=False):
    for line in iv.read(source):
        if not line.kind.startswith('P'): continue
        train = line.name in addr
        if not train and fol(line.p) in skip: continue
        if strict and train:
            if source != 'ZL':continue
            assert len(line.words)==len(addr[line.name])
            line.words=addr[line.name]
        n=len(line.words)
        total=sum(map(len,line.words))
        for i,w in enumerate(line.words):
            if w not in parse or (inside and (i==0 or i+1==n)): continue
            s,e=parse[w]
            x = [float(i==0),float(i+1==n), i/(n-1) if n>1 else .5,
                 float(line.start),float(line.end),(n-1)/5,0 if strict else (total-len(w))/25]
            yield train,line.p,s,e,x

def groups(data,task):
    train,test = defaultdict(list),defaultdict(list)
    for seen,p,s,e,x in data:
        if task=='d' and e!='y':
            other,y = e.startswith('ee'),'d' in e
        elif task=='ee' and e!='y':
            other,y = 'd' in e,e.startswith('ee')
        elif task=='y': other,y = None,e=='y'
        elif task=='edy' and e in ('edy','eey'): other,y=None,e=='edy'
        else:continue
        (train if seen else test)[p,s,other].append(x+[int(y)])
    return train,test

def fit(train):
    # Within-stratum fixed effects for page, start and complementary bit.
    moments = {s:np.zeros((8,8)) for s in starts}
    for (_,s,_),rows in train.items():
        a = np.array(rows)
        a -= a.mean(axis=0)
        moments[s] += a.T @ a
    full = sum(moments.values())
    def ridge(m):
        return np.linalg.solve(m[:7,:7]+5*np.eye(7),m[:7,-1])
    return {s:ridge(full-m) for s,m in moments.items()}

def analyze(src,task,data,out,bygroup,strict=False):
    train,test = groups(data,task)
    beta = fit(train)
    obs,perm = np.zeros(8),np.zeros((B,8))
    breakdown = defaultdict(lambda:np.zeros(2))
    nx,ng,npairs = 0,0,0
    values = np.zeros((2,8))
    for (p,s,b),rows in sorted(test.items()):
        a=np.array(rows)
        x,y=a[:,:7],a[:,7]
        n=len(x)
        pos=int(y.sum())
        if pos==0 or pos==n:continue
        pairs=pos*(n-pos)
        nx+=n
        ng+=1
        npairs+=pairs
        scores=np.column_stack((x@beta[s],x))
        rank=.5*np.sign(scores[:,None,:]-scores[None,:,:]).sum(axis=1)
        gain=y@rank
        # The half-rank class difference is equivalent to AUC minus one half.
        assert np.allclose(gain,.5*np.sign(scores[y==1,None,:]-scores[None,y==0,:]).sum(axis=(0,1)))
        obs+=gain
        values[1]+= scores[y==1].sum(axis=0)*(n-pos)
        values[0]+= scores[y==0].sum(axis=0)*pos
        for group,name in [('folio',fol(p)),('start',s)]:
            breakdown[group,name] += (gain[0],pairs)
        # Uniformly choose the positions marked 1 within each held-out stratum.
        if pos==1:
            perm+=rank[rng.integers(n,size=B)]
        elif pos+1==n:
            perm-=rank[rng.integers(n,size=B)]
        else:
            mask=rng.random((B,n)).argsort(axis=1)<pos
            perm+=mask@rank
    for (group,name),(delta,m) in sorted(breakdown.items()):
        bygroup.writerow([src,task,group,name,int(m),round(.5+delta/m,6)])
    for group in ('folio','start'):
        splits=[a/b+.5 for (kind,_),(a,b) in breakdown.items() if kind==group]
        print(src,task,group,'n',len(splits),'avg',round(np.mean(splits),4),'wins',sum(z>.5 for z in splits))
    for j,f in enumerate(features):
        if strict and f=='other_chars': continue
        pv=(1+np.sum(abs(perm[:,j])>=abs(obs[j])))/(B+1)
        auc=.5+obs[j]/npairs
        scale=5 if f=='other_tokens' else 25 if f=='other_chars' else 1
        m1,m0=values[1,j]/npairs*scale,values[0,j]/npairs*scale
        row=[src,task,f,sum(map(len,train.values())),sum(map(len,test.values())),nx,ng,npairs,
                round(auc,5),round(pv,5),round(min(1,pv*(4 if not j else 28)),5),round(m1,5),round(m0,5)]
        out.writerow(row)
        if not j or pv<.02: print(*row)
def run(mode):
    strict = mode != ''
    inside = mode == 'inside_'
    with (HERE/(mode+'result.tsv')).open('w') as f,(HERE/(mode+'groups.tsv')).open('w') as g:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        by=csv.writer(g,delimiter='\t',lineterminator='\n')
        out.writerow('source task feature train test eligible strata pairs auc p p_corrected mean_pos mean_neg'.split())
        by.writerow('source task group id pairs auc'.split())
        for src in ('ZL','IT'):
            data=list(load(src,strict,inside))
            if strict and src=='IT':data += [v for v in load('ZL',True,inside) if v[0]]
            if strict and not inside: assert sum(v[0] for v in data)==1706
            for task in (['y'] if inside else ('d','ee','y','edy')): analyze(src,task,data,out,by,strict)

if __name__=='__main__':
    for mode in ('','strict_','inside_'):
        print(mode or 'original')
        run(mode)
