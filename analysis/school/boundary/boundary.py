"""Reproduce the fixed-location f115r comparison using NumPy and stage 38."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import csv
from collections import defaultdict
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'stage38' / 'ink'
TARGET = 'f115r'
GLYPHS = ('o','a','d','y','ch')

def read():
    raw = defaultdict(list)
    meta = {}
    for stem in ('all','extra'):
        with (DATA / (stem + '.tsv')).open() as f:
            rows = csv.DictReader(f, delimiter='\t')
            for r,x in zip(rows,np.load(DATA / (stem + '.npz'))['x'], strict=True):
                p = r['p']
                if r['hand'] not in {'2','3'} and p != TARGET:
                    continue
                meta[p] = (r['q'], r['sheet'], r['hand'])
                if r['sheet'] == 'T2' and p != TARGET:
                    continue
                raw[p,r['g']].append((int(r['line'].split('.')[1]),x))
    data = {}
    for key, items in raw.items():
        lines,x = zip(*items)
        x = np.asarray(x, dtype=np.float64)
        # Background, relative RGB attenuation, stroke coverage and contrast.
        data[key] = (np.array(lines),x[:,:78],x[:,[117,118,119,122,123,124,125,126,129]])
    return data,meta

def write(name, rows):
    with (HERE/name).open('w',newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0], delimiter='\t', lineterminator='\n')
        out.writeheader()
        for row in rows:
            out.writerow({k:f'{x:.8f}' if isinstance(x,float) else x for k,x in row.items()})

def fit(data,meta,refs,excluded,g):
    train = [p for p in refs if meta[p][1]!=excluded]
    assert all(meta[p][1] != 'T2' and meta[p][2] == {'M':'2','T':'3'}[meta[p][0]] for p in train)
    xx,zz = [],[]
    for p in train:
        _,x,z = data[p,g]
        xx.append(x-x.mean(0))
        zz.append(z-z.mean(0))
    beta = np.linalg.lstsq(np.vstack(zz),np.vstack(xx),rcond=None)[0]
    def centroid(q):
        pages = [p for p in train if meta[p][0]==q]
        return np.mean([np.r_[data[p,g][1].mean(0),data[p,g][2].mean(0)]
                        for p in pages],axis=0)
    a,b = centroid('M'),centroid('T')
    return a,b,beta

def project(v,d):
    return v @ d / (d @ d)

def measurements(data,axes,p):
    by_type = {}
    for g in GLYPHS:
        a,b,beta = axes[g]
        lines,x,z = data[p,g]
        d = b-a
        u,w = x-a[:78], z-a[78:]
        scores = np.column_stack((project(u,d[:78]),
                                  project(u-w@beta,d[:78]-d[78:]@beta),z[:,1]))
        by_type[g] = (lines,x,scores)
    return by_type

def segment(by_type,lo,hi):
    rows = []
    for g in GLYPHS:
        lines,x,s = by_type[g]
        take = (lo<=lines)&(lines<=hi)
        n = take.sum()
        if n<2:
            return None
        rows.append((n,s[take].mean(0),x[take].mean(0),x[take].var(0,ddof=1).sum()/n))
    return rows

def compare(left,right,omit=''):
    delta = []
    for g,(_,a,u,i),(_,b,v,j) in zip(GLYPHS,left,right):
        if g != omit:
            delta.append(np.r_[b-a,((u-v)**2).sum()-i-j])
    d,c,z,h = np.mean(delta,axis=0)
    return dict(shift=d,adjusted=c,green=z,abs_green=abs(z),distance=h)

def counts(s):
    return dict(zip(GLYPHS,[v[0] for v in s]))

def main():
    data,meta = read()
    pages = sorted({p for p,g in data})
    refs = [p for p in pages if meta[p][0] in ('T','M') and p != TARGET]
    fits = {}
    cuts,valid,blocks = [],[],[]
    for p in pages:
        q,sheet,hand = meta[p]
        excluded = sheet if p in refs else ''
        if excluded not in fits:
            fits[excluded] = {g:fit(data,meta,refs,excluded,g) for g in GLYPHS}
        by_type = measurements(data,fits[excluded],p)
        nlines = max(v[0].max() for v in by_type.values())
        for lo,hi in ([(1,12),(7,12),(13,18),(19,nlines),(13,nlines)] if p==TARGET else [(1,nlines)]):
            s = segment(by_type,lo,hi)
            raw,c,green = np.mean([v[1] for v in s],axis=0)
            row = dict(page=p,quire=q,sheet=sheet,hand=hand,first=lo,last=hi,score=raw,adjusted=c,green=green,**counts(s))
            if p==TARGET:
                blocks.append(row)
            else:
                valid.append(row)
        if p not in refs and p!=TARGET:
            continue
        numbers = set(np.concatenate([v[0] for v in by_type.values()]))
        def test(k,l,r,name,omit='',gap=0):
            if not set(range(k-l+1,k+r+1)).issubset(numbers):
                return
            a = segment(by_type,k-l+1,k-gap)
            b = segment(by_type,k+gap+1,k+r)
            if a and b:
                cuts.append(dict(case=name,page=p,quire=q,sheet=sheet,cut=k,**compare(a,b,omit)))
        for k in range(6,nlines-5):
            test(k,6,6,'scan')
        for k in (12,18):
            for w in (4,8):
                test(k,w,w,f'w{w}')
            test(k,6,5,'short_right')
            test(k,6,6,'gap',gap=1)
            for g in GLYPHS:
                test(k,6,6,'omit_'+g,omit=g)
    write('segments.tsv',blocks)
    write('pages.tsv',valid)
    write('cuts.tsv',cuts)
    ranks = []
    for t in cuts:
        if t['page']!=TARGET or t['cut'] not in (12,18):
            continue
        for group in ('T','M'):
            same = [r for r in cuts if r['case']==t['case'] and r['cut']==t['cut'] and r['quire']==group and r['page']!=TARGET]
            for metric in ('shift','adjusted','abs_green','distance'):
                higher = [r for r in same if r[metric]>=t[metric]]
                ranks.append(dict(case=t['case'],cut=t['cut'],metric=metric,value=t[metric],group=group,
                                  pages=len(same),at_least=len(higher),sheets=len({r['sheet'] for r in same}),
                                  sheets_at_least=len({r['sheet'] for r in higher})))
    write('ranks.tsv',ranks)
    maxima = []
    for metric in ('shift','adjusted','abs_green','distance'):
        for p in refs+[TARGET]:
            subset = [r for r in cuts if r['page']==p and r['case']=='scan']
            if not subset:
                continue
            best = max(subset,key=lambda t:t[metric])
            maxima.append(dict(page=p,quire=meta[p][0],metric=metric,n=len(subset),peak_after=best['cut'],value=best[metric]))
    write('peaks.tsv',maxima)
    for score in ('score','adjusted'):
        for group in ['M','T','DEFG','Q']:
            s = [r[score] for r in valid if r['quire'] in group]
            print(group,score,len(s),np.round([min(s),np.median(s),max(s)],3),'above 0.5',sum(x>.5 for x in s))
        for groups in [('M','T'),('DEFG','Q')]:
            a,b = [[r[score] for r in valid if r['quire'] in group] for group in groups]
            print(groups,'ranking',np.mean([x<y for x in a for y in b]))

if __name__=='__main__':
    main()
