"""Measure ink-to-ink spacing before ch/sh in the body band of the line."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source import B,read,fol,fetch,url,write
from collections import defaultdict
from PIL import Image
import numpy as np
D=B/'stem'
pages=sorted({r.p for r in read() if r.q=='M' and r.kind=='P0'})
if __name__=='__main__' and '--get' in sys.argv:
    fetch([('stem/yale/'+p,url(p))for p in pages],'stem/yale.tsv')
    sys.exit(0)

PILOTS={'f76v.25.w1','f80v.19.w1'}
def legal(g):
    return g[2] is not None and g[3] in ('T1','TA')

def gather(page):
    f=fol(page)
    rows={r.name:r for r in corpus if r.p==page and r.kind=='P0'}
    g=defaultdict(list)
    for it in f['glyphs']:g[it[0]].append(it)
    wds=f['words']
    def parse(i):
        w=wds[i]
        name,idx=w[0].rsplit('.w',1)
        if name not in rows:return None
        row=rows[name]
        k=int(idx)-1
        if not (0<=k<len(row.words) and row.words[k] and w[3]==row.words[k]==''.join(t[1] for t in g[i])):return None
        if f['lines'][w[1]][0]!=name:return None
        return row,k
    for i,w in enumerate(wds):
        match=parse(i)
        if not match:continue
        row,k=match
        bl=f['lines'][w[1]][4]
        h=bl[4] if bl else None
        for j,t in enumerate(g[i]):
            if t[1] not in ('ch','sh'):continue
            if j:
                left=g[i][j-1]
                kind='inside'
                if left[1]=='p':
                    kind='innerP' if j>=2 else 'leadP' if not k and row.start else 'otherP'
                    if w[0] in PILOTS and j==1:kind='pilot'
            elif k and row.cuts[k-1]=='.' and i and parse(i-1)==(row,k-1):
                left=g[i-1][-1];kind='space'
            else:continue
            if not (legal(t) and legal(left) and h):continue
            x,top,end,y=t[2]
            yield dict(page=page,id=w[0],ZL=w[3],IT=w[4] or '',paragraph=int(row.start),kind=kind,
                       position=j+1,prev=left[1],glyph=t[1],prev_tier=left[3],tier=t[3],
                       h=h,x=x,y=y,prev_left=left[2][0],prev_top=left[2][1],prev_bottom=left[2][-1],
                       prev_height=round((left[2][-1]-left[2][1])/h,3))

corpus=read()
if __name__=='__main__' and '--view' in sys.argv:
    pairs=[]
    for p in pages:
        f=fol(p)
        for t in gather(p):
            if t['prev']!='p' or t['kind']=='space':continue
            x=max(0,min(t['prev_left']-45,t['x']-115)); y=max(0,t['prev_top']-30)
            w=min(t['x']+155,f['width'])-x; h=min(t['y']+50,f['height'])-y
            pairs.append(('stem/examples/'+t['id']+'-'+str(t['position']),url(p,f'{x},{y},{w},{h}')))
    fetch(pairs,'stem/examples.tsv')
    sys.exit(0)

def gap(im,t,delta=60):
    """Ink projection on the bottom half of the letter body. No image output."""
    x,y,h=t['x'],t['y'],t['h']
    left=max(0,round(x-4*h))
    roi=im[max(0,round(y-2*h)):round(y+h),left:round(x+3*h)]
    band=im[max(0,round(y-.65*h)):round(y-.15*h),left:round(x+2*h)]
    if not roi.size or not band.size:return np.nan,None,None
    limit=np.percentile(roi,75)-delta
    dark=(band<limit).sum(axis=0)>=2
    idx=np.flatnonzero(dark)
    if len(idx):
        idx=idx[np.r_[True,np.diff(idx)>1]]
    starts=[i for i in idx if x-.22*h<=i+left<=x+.90*h and i+2<len(dark) and dark[i:i+3].sum()>=2]
    if not starts:
        return (0.,None,None) if dark[x-left:round(x-left+.9*h)].any() else (np.nan,None,None)
    a=starts[0];prev=np.flatnonzero(dark[:a])
    if not len(prev):return np.nan,None,None
    b=prev[-1]+1
    return round((a-b)/h,3),left+b,left+a

def auc(a,b):
    if not len(a) or not len(b):return None
    d=np.subtract.outer(a,b)
    return round(((d>0).mean()+.5*(d==0).mean()),3)

def report(rows):
    for col in ('gap','gap45','gap75','prev_height'):
        print('\n'+col)
        groups={}
        for g in ('space','inside','innerP','otherP','leadP','pilot'):
            a=[r for r in rows if r['kind']==g]
            b=[r for r in a if np.isfinite(r[col])]
            ar=groups[g]=[r[col] for r in b]
            print(g,len(b),len(a),len(set(r['page'] for r in b)),np.round(np.percentile(ar,[0,10,25,50,75,90,100]),3) if ar else '-')
        for a,b in [('space','inside'),('leadP','innerP'),('space','leadP'),('otherP','innerP')]:
            print(a,b,auc(groups[a],groups[b]))
    print('id\tZL\tIT\tkind\tglyph\tgaps\theight')
    for t in rows:
        if t['prev']=='p' or t['id']=='f83v.4.w8':
            print(t['id'],t['ZL'],t['IT'],t['kind'],t['glyph'],t['gap45'],t['gap'],t['gap75'],t['prev_height'],sep='\t')
if __name__=='__main__':
    rows=[]
    for page in pages:
        f=fol(page)
        im=Image.open(D/'yale'/f'{page}.jpg')
        assert im.size==(f['width'],f['height'])
        arr=np.asarray(im).mean(axis=2,dtype=np.float32)
        for t in gather(page):
            t['gap'],t['from_x'],t['to_x']=gap(arr,t)
            t['gap45']=gap(arr,t,45)[0]
            t['gap75']=gap(arr,t,75)[0]
            rows.append(t)
    write(D/'measure.tsv',rows)
    report(rows)
