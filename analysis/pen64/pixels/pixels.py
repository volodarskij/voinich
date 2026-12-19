"""Measure grayscale pixels in rectified strips of the line above."""
from pathlib import Path
import numpy as np
from PIL import Image
import sys, csv, hashlib, collections
from concurrent.futures import ProcessPoolExecutor
P=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(P.parent/'space'))
import space
CACHE=P.parents[1]/'stage38/cache'
def save(file,rows):
    with (P/file).open('w',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(rows)
def baseline(b,x):
    if b[5] and b[7]:
        u=(x-b[6])/b[7]
        return b[8]+b[9]*u+b[10]*u*u
    return b[0]+b[1]*x
def pagework(args):
    page,dim,lines,rows=args
    jpg=CACHE/(page+'.jpg')
    meta=dict(page=page,status='missing',sha256='')
    if not jpg.exists():return meta,[]
    im=Image.open(jpg)
    if im.size!=dim:
        meta['status']='dimension_mismatch';return meta,[]
    meta.update(status='ok',sha256=hashlib.sha256(jpg.read_bytes()).hexdigest())
    a=np.asarray(im.convert('L'))
    result=[]
    for (wid,j),rs in rows.items():
        w=rs[0]
        u,v=lines[w['above']],lines[wid.split('.w')[0]]
        h,hu,x=(float(w[k]) for k in ('h','hu','x'))
        assert h==v[4] and hu==u[4]
        z=round(x/5)*5
        assert abs(baseline(v,z)-baseline(u,z)-hu*float(w['spacing']))<.01
        if (baseline(v,x)-baseline(u,x)-.5*hu)/h<2.1:continue
        X=np.arange(max(0,int(x-4*h)),min(dim[0],int(x+4*h)))
        up=baseline(u,X)
        gap=baseline(v,X)-up
        # Round vertical levels consistently in each column.
        start=round(.15*hu); half=round(.5*hu); end=round(hu)
        Y=np.rint(up).astype(int)[None,:]+np.arange(-start,end)[:,None]
        if Y.min()<0 or Y.max()>=dim[1]:continue
        pix=a[Y,X]
        tracers=[]
        for thr in [145,125,165]:
            dark=pix<=thr
            if thr==145:
                raw=dark[start:start+half].sum(0)
                raw1=dark[start:].sum(0)
            for i in range(1,len(dark)):
                prev=dark[i-1]
                reach=prev.copy()
                reach[1:] |=prev[:-1]
                reach[:-1] |=prev[1:]
                dark[i] &=reach
            tracers.append(dark[start:start+half].sum(0))
            if thr==145:
                conn1=dark[start:].sum(0)
                tail=dark[start+round(.3*hu):start+half].sum(0)
        values=np.array([*tracers,raw,conn1,raw1,tail]) / np.array([half,half,half,half,end,end,max(1,half-round(.3*hu))])[:,None]
        for r in rs:
            shift=int(r['shift'])
            bins=np.array([(X>=x+(s-.5)*h)&(X<x+(s+.5)*h) for s in (-shift,0,shift)])
            margin=gap[bins.any(0)].min()
            if (margin-half)/h<2.25:continue
            val=(bins.astype(float) @ values.T)/bins.sum(1)[:,None]
            record={k:r[k] for k in ('page','quire','sheet','word_id','word','glyph_index','glyph','shift')}
            record.update(clearance=(margin-half)/h,clearance1=(margin-end)/h)
            for lab,vec in zip(['left','center','right'],val):
                for col,n in zip(['ink','cut125','cut165','raw','ink1','raw1','tail'],vec):
                    record[col+'_'+lab]=round(n,7)
            result.append(record)
    return meta,result
def collect():
    roster=collections.defaultdict(lambda: collections.defaultdict(list))
    for r in csv.DictReader(open(P.parent/'space/windows.tsv'),delimiter='\t'):
        roster[r['page']][r['word_id'],r['glyph_index']].append(r)
    jobs=[(d['folio'],(d['width'],d['height']),{l[0]:l[4] for l in d['lines']},dict(roster[d['folio']])) for d in space.pages() if d['folio'] in roster]
    with ProcessPoolExecutor(max_workers=4) as pool:
        out=list(pool.map(pagework,jobs))
    save('images.tsv',[a for a,_ in out]);save('measured.tsv',[r for _,rr in out for r in rr])
if __name__=='__main__' and 'collect' in sys.argv:collect()
def aggregate(data,feature,guard,step,banned,test,side='avg'):
    groups=collections.defaultdict(lambda: collections.defaultdict(list))
    for r in data:
        if r['shift']!=str(step) or (banned and r['quire'] in ('M','T')):continue
        if float(r['clearance1' if feature.endswith('1') else 'clearance'])<guard:continue
        g=r['glyph']
        if test=='sh-ch':
            if g not in ('ch','sh'):continue
            key=(r['sheet'],r['page'],r['word'][2:])
        else:
            if g not in ('k','t') or (test=='initial' and r['glyph_index']!='0'):continue
            key=(r['sheet'],r['page'],'')
            g='kt'
        vals=[float(r[feature+'_'+s]) for s in ('left','center','right')]
        groups[key][g].append(vals)
    sheets=collections.defaultdict(lambda:np.zeros(5))
    n=ng=ns=nc=0
    for (sheet,page,tail),a in groups.items():
        if test=='sh-ch':
            u,v=len(a['sh']),len(a['ch'])
            if not u*v:continue
            diff=np.mean(a['sh'],0)-np.mean(a['ch'],0)
            w=u*v/(u+v);n+=u+v;ng+=1;ns+=u;nc+=v
        else:
            diff=np.mean(a['kt'],0)
            w=len(a['kt']);n+=w
        l,m,r=diff
        d=m-{'avg':(l+r)/2,'left':l,'right':r}[side]
        sheets[sheet]+=np.array([d,1,l,m,r])*w
    t=np.array(list(sheets.values()))
    if len(t)==0:return None
    a,b=t[:,:2].T
    rng=np.random.default_rng(6418)
    idx=rng.integers(len(t),size=(9999,len(t)))
    lo,hi=np.quantile(a[idx].sum(1)/b[idx].sum(1),[.025,.975])
    flipped=((1-2*rng.integers(2,size=(19999,len(t)),dtype=np.int8))*a).sum(1)
    p=(1+np.sum(flipped<=a.sum()+1e-12))/20000
    values=t.sum(0)/b.sum()
    return dict(feature=feature,guard=guard,step=step,omit_MT=int(banned),test=test,reference=side,
                sheets=len(t),groups=ng,n=n,sh=ns,ch=nc,**{k:round(float(v)*100,4) for k,v in zip(('D','lo','hi','left','center','right'),(values[0],lo,hi,*values[2:]))},p_less=p)
def analyse():
    data=list(csv.DictReader((P/'measured.tsv').open(),delimiter='\t'))
    # Diagnostic added after inspecting the pixels. Same rows, original rectangular measure.
    raw={ (r['word_id'],r['glyph_index'],r['shift']):r for r in csv.DictReader((P.parent/'space/windows.tsv').open(),delimiter='\t') }
    for r in data:
        orig=raw[(r['word_id'],r['glyph_index'],r['shift'])]
        for side in ['left','center','right']:r['box_'+side]=orig[side]
    results=[]
    for feature,guard in [('ink',2.25),('raw',2.25),('ink',2.5),('ink',2.75),('ink1',2.25),('raw1',2.25),('cut125',2.25),('cut165',2.25),('box',2.25),('tail',2.25)]:
        main=feature in ('ink','box') and guard==2.25
        for step in ((2,1,3) if main else (2,)):
            for exc in (False,True):
                for test in ('sh-ch','initial','all'):
                    for side in (('avg','left','right') if main and step==2 and test=='sh-ch' else ('avg',)):
                        row=aggregate(data,feature,guard,step,exc,test,side)
                        if row:results.append(row)
    save('results.tsv',results)
    save('measured_base.tsv',[r for r in results if r['feature']=='ink' and r['reference']=='avg' and r['guard']==2.25])
if __name__=='__main__':analyse()
