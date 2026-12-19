"""Independent of hand scores. Search for detached, unboxed marks over prose."""
from shapes import *
def level(b,x):
    if b[5] and b[7]:
        u=(x-b[6])/b[7]
        return b[8]+b[9]*u+b[10]*u*u
    return b[0]+x*b[1]
def possible(a):
    b=a[4]
    return a[1]=='P' and b and not b[-1] and b[4] and 10<=b[4]<=55 and abs(b[1])<.21
def boxline(f):
    b=defaultdict(list)
    for wi,g,r,t,q,how in f['glyphs']:
        if not r:continue
        L=f['words'][wi][1]
        b[L].append((r,g,t))
    return b
def score_components(p,gray,bb,occ,li,n,xh,Y0,Y1,X0,X1):
    f=fol(p)
    b=f['lines'][li][4]
    ink=gray[Y0:Y1,X0:X1]
    measurements=[];candidates=[]
    for box,g,t in bb:
        x,y,X,Y=box
        if t not in ('T1','TA') or min(x,y)<0 or g=='?':continue
        con=contrast(gray[y:Y,x:X])
        if con is not None:measurements.append(con[1])
    if len(measurements)<4:return []
    med=float(np.median(measurements))
    # Local brightness difference suppresses discoloration extending across many letters.
    k=int(2*xh)+1
    mu=cv.blur(ink,(k,k))
    contrast_field=cv.subtract(mu,ink)
    for pct in (.19,.28,.37):
        bound=max(int(round(med*pct)),10)
        mask=(contrast_field>bound).astype('uint8')
        num,labels,st,cent=cv.connectedComponentsWithStats(mask,connectivity=8)
        keep=np.where((st[:,cv.CC_STAT_AREA]>=.09*xh*xh)&(st[:,cv.CC_STAT_HEIGHT]>=.92*xh)&(st[:,cv.CC_STAT_HEIGHT]<3.8*xh)&(st[:,cv.CC_STAT_WIDTH]>.35*xh)&(st[:,cv.CC_STAT_WIDTH]<3.3*xh))[0]
        for j in keep:
            if j==0:continue
            u,v,w,h,A=map(int,st[j])
            if min(u,v)<=1 or u+w>=ink.shape[1]-1 or v+h>=ink.shape[0]-1:continue
            cx,cy=cent[j]+[X0,Y0]
            base=level(b,cx)
            bottom=(base-v-Y0-h)/xh
            if not .82<=bottom<=3.35:continue
            part=labels[v:v+h,u:u+w]==j
            y=v+Y0;x=u+X0
            occupied=float(occ[y:y+h,x:x+w][part].mean())
            if occupied>.22:continue
            fill=A/(w*h)
            if not .08<=fill<=.72:continue
            strength=float(np.quantile(contrast_field[v:v+h,u:u+w][part],.8))/med
            if strength<.34:continue
            wt=min(1.,h/(xh*1.6))*min(1.,w/(xh*.82))*min(1.,A/(.35*xh*xh))
            score=(1-occupied)*wt*min(strength,.90)
            candidates.append(dict(p=p,line=f['lines'][li][0],h=f['hand'],x=x,y=y,X=x+w,Y=y+h,box=boxstr([x,y,x+w,y+h]),area=A,fill=round(fill,3),elev=round(bottom,3),xh=xh,occ=round(occupied,3),c=round(strength,3),pct=pct,score=round(score,4)))
    return candidates
def overlap(a,b):
    common=max(0,min(a['X'],b['X'])-max(a['x'],b['x']))*max(0,min(a['Y'],b['Y'])-max(a['y'],b['y']))
    return common/max(1,min((a['X']-a['x'])*(a['Y']-a['y']),(b['X']-b['x'])*(b['Y']-b['y'])))
def cluster(candidates):
    pool=[]
    for r in sorted(candidates,key=lambda d:(-d['score'],abs(.28-d['pct']))):
        q=next((group for group in pool if overlap(group[0],r)>.50),None)
        if q is None:pool.append([r])
        else:q.append(r)
    final=[]
    for group in pool:
        r=group[0];thresholds=len(set(q['pct']for q in group))
        loc=nearest(r['p'],(r['x']+r['X'])/2,(r['y']+r['Y'])/2)[0]
        final.append(r|dict(nearest=loc[0],word=loc[3],stable=thresholds))
    return final
def page(p):
    f=fol(p);lines=f['lines'];boxes=boxline(f)
    summary=dict(p=p,allP=sum(a[1]=='P' for a in lines),examined=0)
    if not any(possible(a) for a in lines):return summary,[]
    ink=cv.GaussianBlur(cv.imread(str(scan(p)),1)[:,:,1],(3,3),.65)
    occ=np.zeros_like(ink,'uint8')
    for b0 in boxes.values():
        for (x,y,X,Y),g,t in b0:
            occ[max(0,y):Y,max(0,x):X]=1
    cand=[]
    for i,a in enumerate(lines):
        if not possible(a):continue
        b=a[4];xh=b[4];bb=boxes[i]
        if len([1 for _,g,t in bb if t in ('T1','TA') and g!='?'])<4:continue
        x1=max(0,int(min(u[0]for u,g,t in bb)-1.2*xh));x2=min(ink.shape[1],int(max(u[2] for u,g,t in bb)+1.2*xh))
        yy=[level(b,x)for x in np.linspace(x1,x2,8)]
        y1=max(0,int(min(yy)-7.4*xh));y2=min(ink.shape[0],int(max(yy)+.8*xh))
        if min(x2-x1,y2-y1)<45 or y2-y1>1200:continue
        summary['examined']+=1
        cand+=score_components(p,ink,bb,occ,i,len(bb),xh,y1,y2,x1,x2)
    return summary,cluster(cand)
def run():
    with Pool(4) as pool:
        items=pool.map(page,pages())
    m=[i for i,z in items];a=sorted([q for i,z in items for q in z],key=lambda r:(-r['stable'],-r['score']))
    results=[dict(id=f"U{i+1:03}",**q)for i,q in enumerate(a)]
    write(OUT/'above.tsv',results)
    write(OUT/'above_scope.tsv',m)
    print(sum(r['examined']for r in m),sum(r['allP']for r in m),Counter(x['stable'] for x in results))
    print([(a['id'],a['line'],a['box'])for a in results if a['p'] in ('f24v','f2v','f81v')])
if __name__=='__main__':run()
