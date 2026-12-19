"""Independent short-letter controls and omitted parts of the candidate page."""
from shapes import *
def once(z,blur,b):
    x,y,X,Y=b
    if min(x,y)<2 or Y>z.shape[0]-2 or X>z.shape[1]-2:return
    a=z[y:Y,x:X];patch=blur[y:Y,x:X]
    if min(a.shape)<8 or max(a.shape)>230:return
    m=contrast(a)
    if not m or m[1]<26:return
    threshold=m[2]-m[1]*.42
    mask=(patch<threshold).astype(np.uint8)
    if not .035<mask.mean()<.73:return
    return shape(patch,threshold,0)
def page(p):
    f=fol(p);z=cv.imread(str(scan(p)),1)[:,:,1].copy();blur=cv.GaussianBlur(z,(3,3),.65)
    a=[];b=[];info=[]
    prose=0;prev=None
    for lid,kind,par,box,baseline in f['lines']:
        if kind!='P':position='label'
        else:
            position='first' if not prose else 'start' if prev!=par else 'other'
            prev=par;prose+=1
        info.append(dict(line=lid,p=p,h=f['hand'],sheet=f['bifolio'],kind=kind,position=position,para=par,xh=baseline[4] if baseline else '',slope=baseline[1] if baseline else ''))
    for j,wi,w,l,g,bb,tier,cf,manual in stripinfo(f):
        typ='small' if g in ('o','a','d','y','ch') else 'tall' if g in ('k','t','n') else None
        if typ is None:continue
        if p!='f82v' and (tier!='T1' or l[1]!='P' or typ!='small') and p!='f115r':continue
        if p=='f82v' and tier=='T1' and l[1]=='P' and typ=='tall':continue
        if p=='f115r' and typ=='tall':continue
        if l[0] in SKIP or p=='f116v':continue
        F=once(z,blur,bb)
        if F is None:continue
        rec=dict(p=p,sheet=f['bifolio'],hand=f['hand'] or '?',j=j,line=l[0],word=w[0],g=g,tier=tier,box=boxstr(bb),
            eligible=int(tier=='T1' and l[1]=='P' and bool(f['hand']) and not manual))
        a.append(rec);b.append(F)
    return a,b,info
def build():
    with Pool(4) as pool:
        a=[];b=[];v=[]
        for t,x,u in pool.imap(page,pages()):a+=t;b+=x;v+=u
    write(OUT/'extra.tsv',a);write(OUT/'locations.tsv',v)
    np.savez_compressed(IN/'extra.npz',f=np.stack(b))
    print(len(a),Counter(r['g'] for r in a))
if __name__=='__main__':build()
