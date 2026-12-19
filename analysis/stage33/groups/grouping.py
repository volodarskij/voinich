"""Reproduce the two matched tests and printed-shape supplement. Execute in groups/."""
from pathlib import Path
import sys
import csv
import subprocess
from collections import defaultdict
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source import fol, url, write

N = 50000
SEED = 3301
rows = list(csv.DictReader(open('labels.tsv'),delimiter='\t'))
page = fol('f1r')
assert page['release']=='1.3.1'
for name, link in [('main.jpg',url('f1r')), ('davis.png','https://manuscriptroadtrip.wordpress.com/wp-content/uploads/2024/09/screenshot-696.png'), ('ref.pdf','https://www.voynich.nu/hist/gabriel/eva2_reference.pdf')]:
    if not Path(name).exists():
        subprocess.run(['curl','-fsSL','--retry','2',link,'-o',name],check=True)
subprocess.run(['sha256sum','-c','inputs.sha256','order.sha256'],check=True)
main = np.asarray(Image.open('main.jpg').convert('L'))
printout = np.asarray(Image.open('davis.png').convert('L'))
assert main.shape==(page['height'],page['width'])
assert set(l[1] for l in page['lines'])=={'P'}

def box(ink):
    return np.r_[np.log(ink.shape[::-1]), np.asarray(Image.fromarray(ink.astype('f')).resize((8,8),Image.Resampling.BOX)).ravel()]

samples = defaultdict(list)
first = {}
counts = defaultdict(int)
for i, (_,label,region,*_) in enumerate(page['glyphs'],1):
    if label not in {r['expanded'] for r in rows}: continue
    first.setdefault(label,i)
    counts[label]+=1
    if region is None: continue
    x,y,u,v = region
    crop=main[y:v,x:u]
    lo,hi=np.quantile(crop,[.05,.95])
    assert hi>lo
    samples[label].append(box(np.clip((hi-crop)/(hi-lo),0,1)))
text = {k:np.median(v,axis=0) for k,v in samples.items() if len(v)>=3}
printed={}
for r in rows:
    if r['strict']=='-': continue
    m = printout[int(r['y0']):int(r['y1']),430:484]<128
    y,x=np.where(m)
    printed[r['strict']]=box(m[y.min():y.max()+1,x.min():x.max()+1])

def distance(vec,other=None):
    if other is None: other=vec
    return np.linalg.norm(vec[:,None,:]-other[None,:,:],axis=-1)

def rank(v):
    x=np.array(v)
    return 1+(x[:,None]>x).sum(axis=1)+.5*((x[:,None]==x).sum(axis=1)-1)

def unit(x):
    y=x-x.mean()
    return y/np.linalg.norm(y)

def nearest(d):
    ret=[0]
    while len(ret)<len(d):
        ret.append(min((i for i in range(len(d)) if i not in ret),key=lambda i:(d[ret[-1],i],i)))
    return np.array(ret)

def number(x):
    return f'{x:.7g}'

results=[]
synthetic=[]
neighbors=[]
inventory=[]
checks=[]
for subset,features in [('strict',text),('expanded',text),('printed',printed)]:
    col='strict' if subset=='printed' else subset
    pos=np.array([i for i,r in enumerate(rows) if r[col] in features])
    names=[rows[i][col] for i in pos]
    vec=np.stack([features[k] for k in names])
    n=len(names)
    a,b=np.triu_indices(n,1)
    gaps=pos[b]-pos[a]
    left,right=a[gaps==1],b[gaps==1]
    print(subset, n, len(left), names)
    assert len(set(names))==n
    for i,k in enumerate(names):
        inventory.append(dict(test=subset,row=pos[i]+1,roman=rows[pos[i]]['roman'],label=k,
                              count=counts[k],boxes=len(samples[k]),first=first.get(k,''),width=number(np.exp(vec[i,0])),height=number(np.exp(vec[i,1]))))
    if subset!='printed':
        even,odd=[np.stack([np.median(samples[k][j::2],axis=0) for k in names]) for j in [0,1]]
        for kind,slice_ in [('geometry',slice(None,2)),('ink',slice(2,None))]:
            d=distance(even[:,slice_],odd[:,slice_])
            controls=d[~np.eye(n,dtype=bool)].reshape(n,n-1)
            checks.append(dict(test=subset,kind=kind,n=n,correct=int((d.argmin(axis=1)==np.arange(n)).sum()),
                               pair_win=number((controls>d.diagonal()[:,None]).mean())))
    mats={'geometry':vec[:,:2],'ink':vec[:,2:]}
    if subset!='printed':
        mats.update(freq=rank([-counts[k] for k in names])[:,None],
                    first=rank([first[k] for k in names])[:,None])
        for key in ('freq','first'):
            print(key,'inversions',int((mats[key][a]>mats[key][b]).sum()),'of',len(a))
    orders={'width':vec[:,0].argsort(kind='stable'),'height':vec[:,1].argsort(kind='stable'),
            'nearest':nearest(distance(mats['ink']))}
    orders.update({k:v.ravel().argsort(kind='stable') for k,v in mats.items() if k in ('freq','first')})
    rng=np.random.default_rng(SEED)
    perm=np.vstack([np.arange(n),*orders.values(),rng.permuted(np.tile(np.arange(n),(N,1)),axis=1)])
    offset=len(orders)+1
    for kind,X in mats.items():
        d=distance(X)
        for i,j in zip(left,right):
            neighbors.append(dict(test=subset,kind=kind,pair=f'{names[i]}-{names[j]}',row=pos[i]+1,
                                  distance=number(d[i,j]),fraction_le=number((d[a,b]<=d[i,j]+1e-12).mean())))
        pair=d[perm[:,a],perm[:,b]]
        scores={'adj':pair[:,gaps==1].mean(axis=1),
                'gap_corr':np.einsum('ij,j->i',pair,unit(gaps))/np.linalg.norm(d[a,b]-d[a,b].mean())}
        if kind in ('first','freq'):
            scores['direct']=np.einsum('ij,j->i',unit(X.ravel())[perm],unit(pos))
        for mode,values in scores.items():
            null=values[offset:]
            def test(i):
                obs=values[i]
                hits=(null<=obs+1e-12) if mode=='adj' else (null>=obs-1e-12)
                p=(1+hits.sum())/(N+1)
                return dict(test=subset,kind=kind,mode=mode,score=number(obs),random_mean=number(null.mean()),p=number(p),bonf24=number(min(1,p*24)))
            results.append(test(0))
            for idx,key in enumerate(orders,1):
                if (kind=='geometry' and key in ('height','width')) or (kind=='ink' and key=='nearest') or key==kind:
                    synthetic.append(dict(control=key,**test(idx),order=' '.join(names[i] for i in orders[key])))
assert len(results)==24
for fname,table in [('results',results),('synthetic',synthetic),('inventory',inventory),('validation',checks),('neighbors',neighbors)]:
    write(fname+'.tsv',table)
