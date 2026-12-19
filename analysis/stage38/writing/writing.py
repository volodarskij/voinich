#!/usr/bin/env python3
"""Measure boxed MS408 glyphs without pixels. Run --split search, then --split test or all."""
import argparse, csv, itertools, math, os, re, sys
from collections import Counter, defaultdict
from pathlib import Path

for key in ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS']:
    os.environ[key] = '1'
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np
from source import fol, zipv

ALPH = 'o y a d i ch e l k r n t q sh s'.split()
SEARCH = 'ABD'
TEST = 'CEFGMT'
SEED = 3807
MODELS = ['geometry', 'shape_only', 'height_only', 'dimensions', 'by_glyph', 'spacing',
          'frequency', 'annotation', 'scan']
def save(filename, rows):
    with (HERE / filename).open('w') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def groups(split):
    groups = defaultdict(lambda:defaultdict(dict))
    for name in sorted(zipv.namelist()):
        if not re.fullmatch(r'data/v1/folio/f[0-9]+[rv]\.json', name):
            continue
        p = fol(Path(name).stem)
        if p['quire'] not in split or not p['hand'] or not p['language']:
            continue
        if not any(t[1]=='P' for t in p['lines']):
            continue
        key = (p['quire'], str(p['hand']), p['language'])
        groups[key][p['bifolio']][p['folio']] = p
    for key, bif in sorted(groups.items()):
        leaves = {}
        for b, pages in bif.items():
            nums = {int(k[1:-1]) for k in pages}
            if len(nums)==2 and len(pages)==4:
                leaves.update({i:(b, *(pages[f'f{i}{s}'] for s in 'rv')) for i in nums})
        if len(leaves)>=4:
            yield key, sorted(leaves), [leaves[i] for i in sorted(leaves)]

def collect(leaves):
    glyphs, intra, inter, other, pages = [], [], [], [], []
    for i, p in enumerate(page for _,r,v in leaves for page in (r,v)):
        lines = {k:num for num,k in enumerate(j for j,l in enumerate(p['lines']) if l[1]=='P')}
        lineid = [w[1] for w in p['words']]
        g = [g for g in p['glyphs'] if lineid[g[0]] in lines]
        tiers = Counter(v[3] for v in g)
        conf = np.array([v[4] for v in g if v[4] is not None])
        card = p['grade_card']
        annot = [tiers[t]/len(g) for t in ('T1','TA','T2','T0')] + [
            conf.mean(),conf.std(),np.mean(['auto-checked' in (v[5] or []) for v in g]),
            card['est_ok'],card['baseline_err_xh'],card['order_violation_rate']]
        other.append((annot,[p['width'],p['height']]))
        pages.append(dict(page=p['folio'], bifolio=p['bifolio'], quire=p['quire'], hand=p['hand'],
                          lang=p['language'], n_P=len(lines), total=len(g), n_T1=tiers['T1'],
                          width=p['width'], height=p['height']))
        scale = 3750/p['height']
        for j, (word,a,box,tier,*_) in enumerate(g):
            if tier!='T1' or box is None or a not in ALPH:
                continue
            x,y,X,Y = box
            if X<=x or Y<=y:
                continue
            prev = g[j-1][1] if j and g[j-1][0]==word else '#'
            nxt = g[j+1] if j+1<len(g) else None
            after = nxt[1] if nxt and nxt[0]==word else '#'
            cell = 2*i + lines[lineid[word]]%2
            glyphs.append((cell, (a,prev,after),
                           [math.log((X-x)*scale),math.log((Y-y)*scale),math.log((X-x)/(Y-y))]))
            if not nxt or nxt[3]!='T1' or nxt[2] is None or nxt[1] not in ALPH:
                continue
            if lineid[nxt[0]]!=lineid[word] or nxt[0]-word not in (0,1):
                continue
            u,v,U,V = nxt[2]
            if V<=v or U<=u or u+U<=x+X or u-X>100*scale:
                continue
            dx,dy = u-X,(v+V-y-Y)/2
            unit = math.sqrt((Y-y)*(V-v))
            dest = intra if nxt[0]==word else inter
            dest.append((cell,(a,nxt[1]),[math.asinh(dx*scale/12),math.asinh(dy*scale/20),
                                         math.asinh(2*dx/unit),math.asinh(dy/unit)]))
    return glyphs,intra,inter,other,pages

def prepare(records, is_glyph=False):
    cells, context, values = zip(*records)
    rows = np.array(cells)
    y = np.array(values)
    code = np.array([ALPH.index(ctx[0]) for ctx in context])
    # Fit box responses using categorical neighbours on the unpaired, pooled group.
    # Single glyph responses are centred on that glyph even when contexts are rare.
    y = np.clip(y,*np.quantile(y,[.015,.985],axis=0))
    def regress(mask, contexts, features):
        levels = [sorted({z[k] for z in contexts}) for k in features]
        x = np.column_stack([[z[k]==s for z in contexts] for k,lev in zip(features, levels) for s in lev]).astype(float)
        x -= x.mean(axis=0)
        vals = y[mask] - y[mask].mean(axis=0)
        beta = np.linalg.solve(x.T@x + 12*np.eye(x.shape[1]),x.T@vals)
        res = vals - x@beta
        y[mask] = np.clip(res / np.maximum(res.std(axis=0),1e-8),-3,3)
    if is_glyph:
        for c in np.unique(code):
            ix = np.flatnonzero(code==c)
            regress(ix, [context[i] for i in ix], [1,2])
        strata = [(a,b=='#',d=='#') for a,b,d in context]
    else:
        regress(slice(None),context,[0,1])
        strata = context
    bucket = defaultdict(list)
    for j,s in enumerate(strata):
        bucket[s].append(j)
    return rows,code,y,[np.array(b) for b in bucket.values() if len(b)>1]

def shuffle(prepared,rng):
    rows,code,y,buckets = prepared
    idx = np.arange(len(rows))
    for bucket in buckets:
        idx[bucket] = rng.permutation(bucket)
    return rows, code, y[idx], buckets

def summarise(data,n,mode='full'):
    out = []
    for j,(rows,code,y,_) in enumerate(data):
        # Cell order within each leaf: r odd, r even, v odd, v even.
        if mode=='full' or mode=='rv':
            c,m = rows//2,2*n
        else:
            c,m = rows,4*n
        def moments(k, size):
            count = np.bincount(k,minlength=size).reshape(-1,1)
            def avg(t):
                total = np.column_stack([np.bincount(k,v,minlength=size) for v in t.T])
                return total/np.maximum(1,count)
            mu = avg(y)
            sd = np.sqrt(np.maximum(0,avg(y*y)-mu*mu))
            return count,mu,sd
        ct,mu,sd = moments(c,m)
        joint = np.hstack([mu,sd])
        joint[ct.ravel()==0] = np.nan
        out.append(joint)
        if j==0:
            count,by,_ = moments(c*len(ALPH)+code,m*len(ALPH))
            by[count.ravel()==0] = np.nan
            out.append(by.reshape(m,-1))
            freq = count.reshape(m,len(ALPH))
            freq = np.sqrt(freq / np.maximum(1,freq.sum(axis=1,keepdims=True)))
    # Average both sides equally, ignoring missing glyphs on one side.
    def views(a):
        if mode=='rv':
            return a[0::2],a[1::2]
        def combine(x):
            return np.nansum(x,axis=1)/np.where(np.isfinite(x).any(axis=1),np.isfinite(x).sum(axis=1),np.nan)
        if mode=='full':
            avg = combine(a.reshape(n,2,-1))
            return avg,avg
        arr = a.reshape(n,2,2,-1)
        return combine(arr[:,:,0,:]),combine(arr[:,:,1,:])
    return [views(a) for a in out+[freq]]

def distances(summary,other=None):
    # Each coordinate gets equal weight after unsupervised scaling across leaves.
    def d(pair, select=None):
        x,y = pair
        if select is not None:
            x,y = x[:,select],y[:,select]
        allrows = np.vstack([x,y])
        valid = np.isfinite(allrows)
        m = np.nansum(allrows,axis=0)/np.maximum(1,valid.sum(axis=0))
        s = np.sqrt(np.nansum((allrows-m)**2,axis=0)/np.maximum(1,valid.sum(axis=0)))
        sel = (s>1e-7)&(valid.sum(axis=0)>=len(allrows)/2)
        delta = ((x[:,None,sel]-y[None,:,sel])/s[sel])**2
        # Missing coordinates do not count as agreement.
        return np.nansum(delta,axis=-1)/np.maximum(1,np.isfinite(delta).sum(axis=-1))
    common,by,inside,between,freq = summary
    dim = d(common)
    letters = d(by)
    spatial = (d(inside,[0,1,4,5])+d(between,[0,1,4,5]))/2
    dimless = (d(common,[2,5])+d(by,slice(2,None,3))+
              (d(inside,[2,3,6,7])+d(between,[2,3,6,7]))/2)/3
    heights = (d(common,[1,4])+d(by,slice(1,None,3)))/2
    out = dict(geometry=(dim+letters+spatial)/3,shape_only=dimless,height_only=heights,
               dimensions=dim,by_glyph=letters,spacing=spatial,frequency=d(freq))
    if other is not None:
        for j,model in enumerate(['annotation','scan']):
            arr = np.array([v[j] for v in other],dtype=float)
            agg = (arr[::2]+arr[1::2])/2
            out[model] = d((agg,agg))
    return out

def utilities(d,positive=False):
    n=len(d)
    v=np.round(d,11)
    if not positive:
        np.fill_diagonal(v,np.inf)
    less = np.sum(v[:,:,None]>v[:,None,:],axis=2)
    equal = np.sum(v[:,:,None]==v[:,None,:],axis=2)
    m = n if positive else n-1
    rank = 1-(less+.5*(equal-1))/(m-1)
    top = (less==0)/equal
    if not positive:
        np.fill_diagonal(rank,0)
    return rank,top

def matchings(items):
    if not items:
        yield ()
        return
    a,*rest = items
    for j,b in enumerate(rest):
        for sub in matchings(rest[:j]+rest[j+1:]):
            yield ((a,b),(b,a))+sub

def combine(a,b):
    out=Counter()
    for i,ni in a.items():
        for j,nj in b.items():
            out[i+j]+=ni*nj
    return out

UNIT = 10080
def null(matrix, mate, condition):
    n=len(mate)
    m=np.rint(UNIT*matrix).astype(int)
    assert np.max(np.abs(m/UNIT-matrix))<1e-9
    obs=int(m[np.arange(n),mate].sum())
    if condition=='positive':
        # Exact assignment distribution via subset DP. Pair identification is directional.
        prev = {0:Counter({0:1})}
        for i in range(n):
            nxt=defaultdict(Counter)
            for mask,v in prev.items():
                for j in range(n):
                    if mask & (1<<j):
                        continue
                    out=nxt[mask|(1<<j)]
                    z=int(m[i,j])
                    for k,t in v.items():
                        out[k+z]+=t
            prev=nxt
        counts=prev[(1<<n)-1]
        assert sum(counts.values())==math.factorial(n)
    else:
        counts=Counter()
        for edges in matchings(list(range(n))):
            if condition=='opposite' and any((i<n//2)==(j<n//2) for i,j in edges):
                continue
            counts[sum(int(m[i,j]) for i,j in edges)]+=1
        expected=math.factorial(n//2) if condition=='opposite' else math.prod(range(1,n,2))
        assert sum(counts.values())==expected
    assert counts[obs]>0
    return n,obs,counts

def report(entries,split,group,model,condition):
    row = dict(split=split,group=group,model=model,null=condition)
    for k,title in enumerate(('auc','top1')):
        counts=Counter({0:1})
        n=obs=0
        for pair in entries:
            n_i,obs_i,c_i=pair[k]
            n+=n_i
            obs+=obs_i
            counts=combine(counts,c_i)
        den=sum(counts.values())
        mu=sum(x*v for x,v in counts.items())/den
        sigma=math.sqrt(sum((x-mu)**2*v for x,v in counts.items())/den)
        row['leaves']=n
        row[title]=round(obs/UNIT/n,8)
        row[title+'_mean']=round(mu/UNIT/n,8)
        row[title+'_sd']=round(sigma/UNIT/n,8)
        row[title+'_p']=float(f'{sum(v for x,v in counts.items() if x>=obs)/den:.9g}')
        row['assignments']=den
    return row

def residuals(groups):
    # Sensitivity only. Fit on all edges of this split with no pairing labels.
    blocks=[]
    for g,nums,m,d in groups:
        n=len(nums)
        i,j=np.triu_indices(n,k=1)
        nodes=np.eye(n)[i]+np.eye(n)[j]
        mat=np.array([d[v][i,j] for v in ('geometry','frequency','annotation','scan')]).T
        blocks.append(mat-nodes@np.linalg.lstsq(nodes,mat,rcond=None)[0])
    X=np.vstack(blocks)
    y=X[:,0]
    F=X[:,1:]
    res=y-F@np.linalg.lstsq(F,y,rcond=None)[0]
    for g,nums,m,d in groups:
        n=len(nums)
        i,j=np.triu_indices(n,k=1)
        z=np.zeros((n,n))
        z[i,j]=res[:len(i)]
        res=res[len(i):]
        d['adjusted']=z+z.T

def analyse(split,qs,reps):
    pending,stats,pages,edges=[],[],[],[]
    pooled=defaultdict(list)
    perm=[]
    for key,nums,leaves in groups(qs):
        g='-'.join(key)
        print(split,g,len(nums),flush=True)
        n=len(nums)
        ids=[v[0] for v in leaves]
        mate=np.array([next(j for j in range(n) if i!=j and ids[j]==ids[i]) for i in range(n)])
        assert np.all((mate<n//2)!=(np.arange(n)<n//2))
        rec=collect(leaves)
        pages.extend([dict(split=split,**v) for v in rec[4]])
        data=[prepare(s,j==0) for j,s in enumerate(rec[:3])]
        d=distances(summarise(data,n),rec[3])
        pending.append((g,nums,mate,d))
        for k in ('oe','rv'):
            dist=distances(summarise(data,n,k))['geometry']
            a=utilities(dist,True)
            b=utilities(dist.T,True)
            score=[(x+y.T)/2 for x,y in zip(a,b)]
            result=[null(x,np.arange(n),'positive') for x in score]
            pooled[k,'positive'].append(result)
            stats.append(report([result],split,g,k,'positive'))
        rng=np.random.default_rng(SEED+nums[0])
        scores=[]
        for _ in range(reps):
            shuf=[shuffle(t,rng) for t in data]
            shuffled=distances(summarise(shuf,n))['geometry']
            scores.append([float(np.sum(v[np.arange(n),mate])) for v in utilities(shuffled)])
        perm.append(np.array(scores))
    residuals(pending)
    for g,nums,mate,d in pending:
        n=len(nums)
        for model,dist in d.items():
            assert np.all(np.isfinite(dist)) and np.allclose(dist,dist.T)
            rank,top=utilities(dist)
            for condition in ['any','opposite'] if model=='geometry' else ['any']:
                result=[null(x,mate,condition) for x in (rank,top)]
                pooled[model,condition].append(result)
                stats.append(report([result],split,g,model,condition))
        for i,j in itertools.combinations(range(n),2):
            edges.append(dict(split=split,group=g,a=f'f{nums[i]}',b=f'f{nums[j]}',pair=int(j==mate[i]),
                              **{k:round(float(-v[i,j]),12) for k,v in d.items()}))
    for (model,condition),entries in pooled.items():
        row=report(entries,split,'ALL',model,condition)
        print(model,condition,'AUC',row['auc'],'p',row['auc_p'],'top',row['top1'],'p',row['top1_p'],flush=True)
        stats.append(row)
    shuffled=np.sum(perm,axis=0)/sum(len(nums) for g,nums,mate,d in pending)
    controls=[dict(split=split,run=j+1,auc=round(float(a),9),top1=round(float(t),9))
              for j,(a,t) in enumerate(shuffled)]
    print('shuffle, mean and 2.5/97.5 quantiles',shuffled.mean(axis=0),np.quantile(shuffled,[.025,.975],axis=0))
    return pages,edges,stats,controls

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--split',choices=['search','test','all'],default='all')
    parser.add_argument('--reps',type=int,default=300)
    args=parser.parse_args()
    outputs=[analyse(label,qs,args.reps) for label,qs in [('search',SEARCH),('test',TEST)]
             if args.split in ('all',label)]
    prefix='' if args.split=='all' else args.split+'_'
    for stem,parts in zip(['pages','pairs','stats','shuffled'],zip(*outputs)):
        save(prefix+stem+'.tsv',[item for sub in parts for item in sub])
