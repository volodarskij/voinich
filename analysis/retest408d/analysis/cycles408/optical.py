"""Numerical shape analysis on original scan samples. No altered image is saved."""
from core import *
from centers import centers
import numpy as np
from PIL import Image
import zipfile,json
from itertools import product
from math import cos,sin,radians
cache=B/'strokes.npz'
def sample(im,x,y,s,angle=0,n=28):
    # Evaluate intensity at physical positions in the scan, on a square
    # spanning 1.4 times the average diameter. Unit vectors from the baseline.
    c=(np.arange(n)-(n-1)/2)*1.4/n
    xx=np.asarray(x)[:,None,None];yy=np.asarray(y)[:,None,None]
    d=np.asarray(s)[:,None,None]
    cs=np.cos(np.deg2rad(np.asarray(angle)[:,None,None]))*d
    sn=np.sin(np.deg2rad(np.asarray(angle)[:,None,None]))*d
    ix=np.rint(xx+cs*c[None,None,:]+sn*c[None,:,None]).astype(int)
    iy=np.rint(yy-sn*c[None,None,:]+cs*c[None,:,None]).astype(int)
    values=im[iy.clip(0,im.shape[0]-1),ix.clip(0,im.shape[1]-1),1]
    return values
def points():
    out=[]
    for a,x,y,theta,size in centers():
        for dx,dy,k,da in product([0,-.08,.08],[0,-.08,.08],[1,.9,1.1],[0,-6,6]):
            cs=cos(radians(theta));sn=sin(radians(theta))
            cx=x+(dx*cs+dy*sn)*size
            cy=y+(dy*cs-dx*sn)*size
            out.append((a,dx,dy,k,da,cx,cy,size*k,theta+da))
    return out
def prepare():
    rows=[];pixels=[];targets=None
    path={r['image']:B/r['path'] for r in read('images.tsv')}
    pages=defaultdict(list)
    for r in read('pages.tsv'):pages[r['image']].append(r['page'])
    with zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip') as f:
        for pic,pp in pages.items():
            entry=[]
            for pg in pp:
                d=json.loads(f.read('data/v1/folio/'+pg+'.json'))
                if pg.startswith('f69') or not d['hand']:continue
                for j,(idx,ch,box,tier,*rest) in enumerate(d['glyphs']):
                    word=d['words'][idx];line=d['lines'][word[1]]
                    if ch not in ('a','o') or not box or tier!='T1':continue
                    if not word[4] or word[3]!=word[4] or not re.fullmatch('[a-z]+',word[3]):continue
                    x,y,u,v=box;w=u-x;h=v-y
                    if w<=0 or h<=0:continue
                    get=lambda k:d['glyphs'][k][1] if 0<=k<len(d['glyphs']) and d['glyphs'][k][0]==idx else '-'
                    eligible=line[1]=='P' and 8<=w<=75 and 8<=h<=75 and .5<=w/h<=2.25
                    entry.append((pg,d['hand'],line[0],word[0],j,ch,get(j-1),get(j+1),int(eligible),w,h,(x+u)/2,(y+v)/2,(w+h)/2,0))
            if not entry and pic!='1006199':continue
            im=np.asarray(Image.open(path[pic]))
            if pic=='1006199':
                targets=sample(im,*zip(*(x[-4:] for x in points())))
            if entry:
                pixels.append(sample(im,*zip(*(x[-4:] for x in entry))))
                rows.extend(entry)
            del im
    X=np.concatenate(pixels,axis=0)
    assert len(X)==len(rows)
    write('strokes.tsv','page hand locus word id label previous next used width height x y size angle',rows)
    write('disturb.tsv','locus dx dy scale turn x y size angle',points())
    # Only for a local rerun. The published numerical results are in the tsv files.
    np.savez(cache,x=X,t=targets)
def features(x):
    z=x.astype('f')
    dark,bg=np.quantile(z[:,3:-3,3:-3],[.08,.86],axis=(1,2))
    img=((bg[:,None,None]-z)/np.maximum(4,bg-dark)[:,None,None]).clip(0,1)
    # Mean intensity at each 2x2 array of test locations. Suppress neighbours
    # by excluding the outer rim on three sides.
    r=img.reshape(-1,14,2,14,2).mean(axis=(2,4))[:,2:13,2:12]
    return r.reshape(len(x),-1)
def train(X,y,alpha):
    # Equal class weights. No letter strings, no neighbouring character labels.
    center=X.mean(axis=0)
    w=np.where(y>0,.5/(y>0).sum(),.5/(y<0).sum())
    avg=w@X;Z=X-avg
    coef=np.linalg.solve((Z.T*w)@Z+np.eye(Z.shape[1])*alpha,Z.T@(y*w))
    return lambda x:(x-avg)@coef
def nearest(X,y,Y,n=21):
    # Category-balanced reference bank, unweighted majority.
    rng=np.random.default_rng(411)
    m=min((y==1).sum(),(y==-1).sum(),6500)
    ix=np.hstack([rng.choice(np.flatnonzero(y==k),m,replace=False) for k in (1,-1)])
    xx=X[ix].astype('f');ref=(xx*xx).sum(axis=1)
    yy=Y.astype('f')
    scores=[]
    for i in range(0,len(Y),160):
        dist=ref-2*(yy[i:i+160]@xx.T)
        idx=np.argpartition(dist,n-1,axis=1)[:,:n]
        scores.extend(y[ix[idx]].mean(axis=1))
    return np.array(scores)
def outline(val):
    # Numerical version of the notch test of stage 34. Extract the lower
    # envelope of the connected dark component nearest the centre.
    n=len(val);m=n//2
    dark,bg=np.quantile(val[n//5:n-n//5,n//5:n-n//5],[.06,.88])
    ans=[]
    for frac in (.35,.45,.55,.65,.75):
        ink=val<bg-(bg-dark)*frac
        best=-1;els=[]
        for i,j in zip(*np.where(ink)):
            if not ink[i,j]:continue
            comp=[(i,j)];ink[i,j]=False
            for y,x in comp:
                for v in range(max(0,y-1),min(n,y+2)):
                    for u in range(max(0,x-1),min(n,x+2)):
                        if ink[v,u]:
                            ink[v,u]=False;comp.append((v,u))
            y,x=np.asarray(comp).T
            weight=np.exp(-.5*((x-m)**2+(y-m)**2)/(.15*n)**2).sum()
            if weight>best:best=weight;els=comp
        if not els:ans.append(0);continue
        y,x=np.asarray(els).T
        l=max(x.min(),round(.16*n));r=min(x.max()+1,round(.84*n))
        h=y.max()-y.min()+1
        if r-l<7 or h<5:ans.append(0);continue
        e=np.zeros(n);ok=y<round(n*.84)
        np.maximum.at(e,x[ok],y[ok]);e=e[l:r]
        e=np.convolve(np.pad(e,1,mode='edge'),[.25,.5,.25],mode='valid')
        gap=np.minimum(np.maximum.accumulate(e),np.maximum.accumulate(e[::-1])[::-1])-e
        ans.append(np.max(gap[round((r-l)*.35):round((r-l)*.86)])/min(n*.68,h))
    return np.median(ans)-.06
def summary(y,s):
    ok=(y*s)>0
    return (len(y),int((y>0).sum()),int(((y>0)&ok).sum()),int((y<0).sum()),int(((y<0)&ok).sum()),
            .5*(ok[y>0].mean()+ok[y<0].mean()) if len(set(y))==2 else '-')
def main():
    if not cache.is_file():prepare()
    z=np.load(cache)
    rows=read('strokes.tsv')
    X=features(z['x']);y=np.array([1 if r['label']=='a' else -1 for r in rows])
    h=np.array([int(r['hand']) for r in rows])
    use=np.array([int(r['used']) for r in rows])>0
    tune=[];ab=0
    for alpha in (.0001,.001,.005,.02,.08,.32):
        train0=(h!=4)&(h!=5)&use;dev=(h==5)&use
        score=train(X[train0],y[train0],alpha)(X[dev])
        row=summary(y[dev],score);tune.append((alpha,*row))
        if row[-1]>ab:ab=row[-1];pick=alpha
    print('model',pick,'BA hand 5',ab,flush=True)
    write('stroke_tuning.tsv','ridge n a correct_a o correct_o BA',tune)
    train0=(h!=4)&use
    test=(h==4);ix=np.flatnonzero(test)
    combined=np.concatenate([X[test],features(z['t'])])
    vals={'ridge':train(X[train0],y[train0],pick)(combined),
          'knn':nearest(X[train0],y[train0],combined),
          'notch':np.array([outline(v) for v in np.concatenate([z['x'][test],z['t']])])}
    out=[];comp=[];ch=[];pr=[]
    tests=[rows[j] for j in ix]
    match=defaultdict(lambda:{'a':[],'o':[]})
    for i,r in enumerate(tests):
        if use[ix[i]]:match[r['page'],r['next']][r['label']].append(i)
    pairs=[]
    for (pg,key),cand in sorted(match.items()):
        for a,b in zip(cand['a'],cand['o']):
            pairs.append((a,b))
    for model,s in vals.items():
        a=s[:len(ix)];b=s[len(ix):]
        for kind,mask in [('main',use[ix]),('all',np.ones(len(ix),bool)),('before_d',use[ix]&np.array([r['next']=='d' for r in tests])),('matching',np.array([i for p in pairs for i in p]))]:
            out.append((model,kind,*summary(y[ix][mask],a[mask])))
            print(out[-1],flush=True)
        for u,v in pairs:
            comp.append((model,tests[u]['word'],tests[v]['word'],tests[u]['next'],a[u],a[v],int(a[u]>a[v])))
        for j,(loc,*_) in enumerate(centers()):
            q=b[j*81:j*81+81]
            ch.append((model,loc,'a' if q[0]>0 else 'o',q[0],np.median(q),np.min(q),np.max(q),int((q>0).sum()),int((q<0).sum())))
        for j,v in enumerate(b):pr.append((model,j,points()[j][0],v))
    write('stroke_scores.tsv','model sample n a correct_a o correct_o BA',out)
    write('stroke_tests.tsv','index word id true next main ridge knn notch',((j,rows[j]['word'],rows[j]['id'],rows[j]['label'],rows[j]['next'],int(use[j]),*(s[i] for s in vals.values())) for i,j in enumerate(ix)))
    write('stroke_pairs.tsv','model word_a word_o next a o ranked',comp)
    write('stroke_reading.tsv','model locus center score median min max n_a n_o',ch)
    write('stroke_perturbation.tsv','model index locus score',pr)
    print('train',train0.sum(),np.bincount(h[train0]))
if __name__=='__main__':main()
