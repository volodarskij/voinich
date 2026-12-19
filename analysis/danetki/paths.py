"""Trace ink paths from the middle of a line, with no neighbour cut or glyph masks."""
from optical import *
import cv2 as cv
cv.setNumThreads(1)

def contrast(a):
    # Local upper envelope, gently smoothed to avoid bright single-pixel noise.
    g=cv.GaussianBlur(a,(3,3),.65)
    white=cv.dilate(g,cv.getStructuringElement(cv.MORPH_ELLIPSE,(25,25)))
    ref=cv.blur(white,(25,25))
    return (1-g.astype('float32')/np.maximum(ref,65))

def connected(a,Y,h,cut):
    # Rectify each row separately at its own baseline. No clipping against
    # the next row. Ascenders or descenders may reach the opposite line.
    w=len(Y); x=np.arange(w)
    offsets=np.arange(-round(4.5*h),round(2.5*h)+1,dtype='int32')
    y=np.rint(Y).astype('int32')[None,:]+offsets[:,None]
    src=a[np.clip(y,0,len(a)-1),x[None,:]]
    binary=(src>cut).astype('uint8')
    n,components=cv.connectedComponents(binary,connectivity=8)
    anchors=components[(offsets>=-.85*h)&(offsets<=-.15*h)]
    keep=np.bincount(anchors.ravel(),minlength=n)>=3
    keep[0]=False
    ink=keep[components]
    reach=np.any(anchors>0,axis=0).astype('uint8')
    valid=cv.dilate(reach[None,:],np.ones((1,max(1,2*round(2*h)+1)),'uint8'))[0].astype(bool)
    u=offsets[:,None]/h
    down=np.maximum(0,(ink*u).max(axis=0)).astype('float32')
    up=np.maximum(0,(-ink.astype('float32')*u).max(axis=0)).astype('float32')
    def pool(v):
        return cv.dilate(v[None,:],np.ones((1,max(1,round(.8*h)|1)),'uint8'))[0,::5]
    return valid[::5],pool(down),pool(up)

def collect_page(p):
    d=data(p)
    P=lineprofiles(d)
    if not P:return []
    chunks0=[q for q in chunks(d) if all(j in P for j in q) and pairs(P,q,0)]
    if not chunks0:return []
    with Image.open(SCANS/(p+'.jpg')) as im:
        a=contrast(np.asarray(im.convert('RGB'))[:,:,1].copy())
    xx=np.arange(d['width'])
    rows=[]
    for q in chunks0:
        i,j,k,l=q
        mask=np.logical_and.reduce([P[t][0]for t in q])
        row=dict(p=p,q=d['quire'],sheet=d['bifolio'],start=d['lines'][i][0],i=i)
        for t in (25,18,32):
            T={ix:connected(a,baseln(d['lines'][ix],xx),P[ix][5],t/100) for ix in q}
            def stat(m=mask,s=0):
                r=np.arange(max(0,-s),min(len(m),len(m)-s))
                keep=r[m[r]&m[r+s]]
                if len(keep)<60:return None
                bot=(T[i][1]-T[k][1])[keep]
                top=(T[l][2]-T[j][2])[keep+s]
                return float(np.mean((bot-bot.mean())*(top-top.mean())))
            row['path'+str(t)]=stat()
            row['core'+str(t)]=stat(np.logical_and.reduce([v[0]for v in T.values()]))
            if t==25:
                for s in [-20,-10,-6,-4,-2,-1,1,2,4,6,10,20]:
                    row[str(5*s)]=stat(s=s)
                up=mask&np.logical_or(T[i][1]>.6,T[k][1]>.6)
                row['portion']=float(up.sum()/max(1,mask.sum()))
                row['height']=float(np.mean([P[tt][5]for tt in q]))
        rows.append(row)
    return rows

if __name__=='__main__':
    pp=[p for p in docs() if (SCANS/(p+'.jpg')).exists() and valid(data(p))]
    with ProcessPoolExecutor(4) as pool:
        out=sum(pool.map(collect_page,pp),[])
    save(B/'paths_rows.tsv',out)
    rows=[]
    for m in ['all','other','M','T']:
        for c in ['path25','core25','path18','core18','path32','core32']:
            r=assess_sign(out,c,m);rows.append(r)
    save(B/'paths.tsv',rows)
    save(B/'paths_shift.tsv',[assess_sign(out,c) for c in out[0] if c.strip('-').isnumeric()])
    print(rows[:6])
