"""Exploratory registration settings chosen by patch matches, without using any EVA data."""
from register import *

def layers(p,chan=1):
    z=cv.imread(str(SCANS/(p+'.jpg')),cv.IMREAD_REDUCED_COLOR_4)[:,:,chan].astype('float32')
    if p.endswith('v'): z=np.ascontiguousarray(z[:,::-1])
    v=cv.GaussianBlur(z,(0,0),3.2)-cv.GaussianBlur(z,(0,0),.55)
    local=cv.GaussianBlur(cv.dilate(z,cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9))),(0,0),6)
    d=local-z
    ink=np.clip(v,-8,40)
    def back(limit):
        b=np.minimum(d,limit)
        w=np.exp(-np.maximum(d-8,0)**2/(limit**2))
        avg=cv.GaussianBlur(w*b,(0,0),3.2)/np.maximum(.05,cv.GaussianBlur(w,(0,0),3.2))
        return 2*w*(b-avg)
    return [np.clip(v,-5,8),ink,back(10),back(16),back(25)]

def score(n,chan):
    V=layers(f'f{n}v',chan); R=layers(f'f{n}r',chan)
    ans=[]
    for i,j in [(0,0),(1,2),(1,3),(1,4),(2,1),(3,1),(4,1),(2,2)]:
        pts=match(V[i],R[j]); M=fit(pts)
        if M is None:
            ans.append(0);continue
        err=np.linalg.norm(np.c_[pts[:,:2],np.ones(len(pts))]@M-pts[:,2:4],axis=1)
        ans.append(int((err<=6).sum()))
    return (n,chan,ans)

if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        for i in pool.map(lambda x:score(*x),[(n,c) for n in [2,35,75,78,103,106,108,113,115] for c in [0,1,2]]):print(*i,flush=True)
