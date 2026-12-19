"""Counterfactual feature ablation for k. No altered scan or photograph is written."""
from classify import *
from dark import permtest
def hole(m):
    H,W=m.shape
    n,lab,stats,cent=cv.connectedComponentsWithStats((~m).astype('uint8'),connectivity=4)
    boxes=[]
    for i in range(1,n):
        x,y,w,h,area=stats[i]
        if x<1 or y<1 or x+w>=W or y+h>=H:continue
        X,Y=cent[i]
        if not (.37*W<=X<.99*W and .02*H<=Y<=.49*H and .004*W*H<=area<=.16*W*H):continue
        boxes.append((int(area),i))
    if not boxes:return np.zeros_like(m)
    return lab==max(boxes)[1]
def measure_ks(task):
    p,rs=task
    z=cv.imread(str(scan(p)),1)[:,:,1].copy()
    blur=cv.GaussianBlur(z,(3,3),.65)
    data=[]
    for ix,r in rs:
        x,y,X,Y=ibox(r['box']);a=z[y:Y,x:X];b=blur[y:Y,x:X]
        med,c,paper=contrast(a)
        m=b<paper-.42*c
        extra=hole(m)
        expanded=shape(~(m|extra),.5,0)
        if expanded is None:continue
        mid=len(m)//2
        data.append((dict(index=ix,word=r['word'],g=r['g'],p=p,sheet=r['sheet'],hand=r['hand'],hole=int(extra.sum()),area=round(extra.mean(),5),upper=round(m[:mid].mean(),5),lower=round(m[mid:].mean(),5)),expanded))
    return data
def build():
    by=defaultdict(list)
    for i,r in enumerate(read(OUT/'glyphs.tsv')):
        if r['eligible']=='1' and r['g']=='k':by[r['p']].append((i,r))
    with Pool(4) as pool:
        out=[w for v in pool.map(measure_ks,sorted(by.items()))for w in v]
    write(OUT/'loops.tsv',[r for r,g in out])
    np.savez_compressed(IN/'loops.npz',f=np.stack([g for r,g in out]))
def estimate():
    r=read(OUT/'loops.tsv')
    ar=lambda k:np.array([a[k]for a in r])
    A=np.load(IN/'measures.npz')['f'][ar('index').astype(int),0,:].astype(float)
    B=np.load(IN/'loops.npz')['f'].astype(float)
    assert np.max(np.abs(A[ar('hole')=='0']-B[ar('hole')=='0']))<.000005
    X=np.vstack([A,B]);U=np.vstack([B,B]);n=len(A)
    hand=np.tile(ar('hand'),2);sheet=np.tile(ar('sheet'),2);ok=np.arange(2*n)<n
    dark={s['index']:float(s['fraction']) for s in read(OUT/'dark_samples.tsv') if s['g']=='k'}
    result=[]
    for h in '1234':
        for tgt in np.unique(sheet[ok&(hand==h)]):
            if tgt in ('F1','H1'):continue
            local=np.flatnonzero(ok&(hand==h)&(sheet==tgt))
            for src in ('F1','H1'):
                orig=scoreset(X,None,hand,sheet,ok,h,src,tgt)
                allfilled=scoreset(U,None,hand,sheet,ok,h,src,tgt)
                if orig is None or allfilled is None:continue
                fortrial=lambda m,ids: (len(local)-np.searchsorted(np.sort(m[local]),m[ids],side='left'))/len(local)
                base=fortrial(orig,local)
                changed=fortrial(orig,local+n)
                both=fortrial(allfilled,local)
                for i,b,c,u in zip(local,base,changed,both):
                    result.append(dict(**r[i],model=src,w=dark.get(r[i]['index'],''),orig=round(b,7),one=round(c,7),both=round(u,7),shift=round(b-c,7)))
    write(OUT/'loops_rank.tsv',result)
    return result
def report(result):
    out=[]
    for h in ('ALL','1','2','3','4'):
        for src in ('F1','H1'):
            sel=[r for r in result if (h=='ALL' or r['hand']==h) and r['model']==src]
            if not sel:continue
            before=[r for r in sel if int(r['hole'])>0]
            diffs=[float(r['shift'])for r in before]
            if not diffs:continue
            page=defaultdict(list);block=defaultdict(list)
            for r in sel:
                if r['w']!='':page[r['p']].append(r)
            for p,rows in page.items():
                w=np.array([float(r['w'])for r in rows])
                X=np.array([[float(r[k])for k in ('orig','both','upper','lower','area')]for r in rows])
                if min(w.sum(),(1-w).sum())<=1e-6:continue
                effect=(1-w)@X/(1-w).sum()-w@X/w.sum()
                block[rows[0]['sheet']].append(effect)
            if not block:continue
            values=np.array([np.mean(x,axis=0)for x in block.values()])
            v=np.round(values.mean(axis=0),5)
            out.append(dict(h=h,origin=src,N=len(sel),opening=len(before),mean=round(np.mean(diffs),5),med=round(np.median(diffs),5),positive=round(np.mean(np.array(diffs)>0),5),blocks=len(values),dark_before=v[0],dark_both=v[1],upper_difference=-v[2],lower_difference=-v[3],hole_difference=-v[4]))
    write(OUT/'loops_summary.tsv',out)
def run():report(estimate())
if __name__=='__main__':build();run()
