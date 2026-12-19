"""Separate numerical representation to check an unexpected whole-page signal."""
from opening import *
from interline import level
def distinct(a):
    mask=cv.threshold(cv.GaussianBlur(a,(3,3),.65),0,1,cv.THRESH_BINARY_INV|cv.THRESH_OTSU)[1]
    cs,_=cv.findContours(mask,cv.RETR_LIST,cv.CHAIN_APPROX_NONE)
    parts=[c[:,0,:] for c in cs if len(c)>=17]
    if not parts:return
    xy=np.concatenate(parts);h,w=a.shape
    ok=(xy[:,0]>0)&(xy[:,0]<w-1)&(xy[:,1]>0)&(xy[:,1]<h-1)
    if ok.sum()<10:return
    ang=[]
    for d in (-5,5):
        vec=np.concatenate([np.roll(c,d,axis=0)-c for c in parts])[ok]
        ang.append(np.floor(np.arctan2(-vec[:,1],vec[:,0])*(6/np.pi)+.5).astype(int)%12)
    l,r=np.sort(ang,axis=0)
    v=np.bincount(r*(r+1)//2+l,minlength=78)
    hist=np.sqrt(v/v.sum())
    med,contrast0,paper=contrast(a)
    aux=[med,contrast0,paper,float(mask.sum()/len(xy)),np.log(h*w),mask.mean()]
    return np.r_[hist,aux].astype(np.float32)
def measure_page(task):
    p,dd=task
    f=fol(p);z=cv.imread(str(scan(p)),1)[:,:,1].copy()
    out=[]
    for idx,r in dd:
        j=int(r['j']);wi,g,bb,tier=f['glyphs'][j][:4]
        assert bb==ibox(r['box']) and r['word']==f['words'][wi][0]
        x,y,X,Y=bb
        a=z[y:Y,x:X]
        v=distinct(a)
        if v is None:continue
        L=f['lines'][f['words'][wi][1]];base=L[4]
        xh=float(base[4]) if base and base[4] else float(Y-y)
        def context(adj):
            k=j+adj
            if k<0 or k>=len(f['glyphs']) or f['glyphs'][k][0]!=wi:return '#'
            return f['glyphs'][k][1]
        q=dict(index=idx,p=p,j=j,line=r['line'],word=r['word'],g=g,hand=r['hand'],sheet=r['sheet'],sect=f['section'],lang=f['language'],pre=context(-1),post=context(1),xh=xh,w=X-x,h=Y-y,x=x,y=y)
        out.append((q,v))
    return out
def build():
    data,Z=prepare()
    sel=defaultdict(list)
    for i,r in enumerate(data):
        if r['eligible']=='1' and r['hand'] in '1235':sel[r['p']].append((i,r))
    with Pool(4) as pool:
        out=[x for a in pool.map(measure_page,sorted(sel.items())) for x in a]
    write(OUT/'leaf_index.tsv',[r for r,g in out])
    np.savez_compressed(IN/'contours.npz',f=np.stack([g for r,g in out]))
    print(len(out),Counter(r['g']for r,g in out if r['p']=='f65v'))
if __name__=='__main__':build()
