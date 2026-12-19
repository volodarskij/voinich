"""Measure optical traces independently on the Yale scans at fixed offsets. No letter segmentation."""
from puzzle import *
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

def tracks(a,x,y,h):
    gx=x[:,None]+np.arange(-2,3)[None,:]
    gx=np.clip(gx,0,a.shape[1]-1)
    def sample(lo,hi):
        k=np.arange(round(h*lo),round(h*hi)+1)
        gy=np.rint(y).astype(int)[:,None]+k
        return a[np.clip(gy,0,a.shape[0]-1)[:,:,None],gx[:,None,:]].reshape(len(x),-1)
    def measure(lo,hi):
        band=sample(lo,hi)
        return np.min(band,axis=1).astype(float)
    paper=sample(-.5,.5)
    light=np.partition(paper,round(.94*paper.shape[1]),axis=1)[:,round(.94*paper.shape[1])].astype(float)
    light=np.maximum(80,light)
    down=measure(.35,.95); up=measure(-2.35,-1.55)
    return 1-down/light,1-up/light,down,up,light

def runpage(p):
    d=data(p)
    P=lineprofiles(d)
    if not P:return []
    with Image.open(SCANS/(p+'.jpg')) as im:
        a=np.asarray(im.convert('RGB'))[:,:,1].copy()
    xx=np.arange(0,d['width'],5)
    base={i:baseln(d['lines'][i],xx) for i in P}
    T={i:tracks(a,xx,base[i],w[5]) for i,w in P.items()}
    rows=[]
    for q in chunks(d):
        if not all(j in P for j in q):continue
        M=np.logical_and.reduce([P[j][0]for j in q])
        if M.sum()<60:continue
        i,j,k,l=q
        def value(t1,t2,mask=M,s=0):
            ids=np.arange(max(0,-s),min(len(M),len(M)-s))
            sel=ids[mask[ids]&mask[ids+s]]
            if len(sel)<60:return None
            b=(T[i][t1]-T[k][t1])[sel]
            t=(T[l][t2]-T[j][t2])[sel+s]
            return np.mean((b-b.mean())*(t-t.mean()))
        nomix=M.copy()
        for u,v in [(i,j),(k,l)]:
            nomix &= base[u]+P[u][5]*.95+2 < base[v]-P[v][5]*2.35
        row=dict(p=p,q=d['quire'],sheet=d['bifolio'],start=d['lines'][i][0],i=i,
                 R6=value(0,1),raw=value(2,3),no_overlap=value(0,1,nomix),
                 background=value(4,4),n=int(M.sum()),separate=int(nomix.sum()))
        for s in [-20,-10,-6,-4,-2,-1,1,2,4,6,10,20]:
            row[str(s*5)]=value(0,1,M,s)
        rows.append(row)
    return rows

def assess_sign(rows,tag,which='all'):
    return assess([dict(r,**{tag:np.sign(float(r[tag]))*.5})for r in rows if r[tag] not in ('',None)],tag,which)

if __name__=='__main__':
    pp=[p for p in docs() if (SCANS/(p+'.jpg')).exists() and valid(data(p))]
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(runpage,pp),[])
    save(B/'optical_rows.tsv',rows)
    ans=[assess_sign(rows,col,w) for w in ['all','other','M','T'] for col in ['R6','raw','no_overlap','background']]
    save(B/'optical.tsv',ans);print(ans[:4])
    save(B/'optical_shift.tsv',[assess_sign(rows,col) for col in list(rows[0])[11:]])
