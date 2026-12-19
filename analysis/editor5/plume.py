"""Independent survey above adjacent q+o, no use of transcription apostrophe for selection."""
from interline import *
IT=ROOT/'analysis/stage27/IT2a-n.txt'
def text_rows(path):
    for line in path.read_text().splitlines():
        m=re.match(r'<(\w+\.\d+),([^>]+)>\s*(.*)',line)
        if not m:continue
        l,typ,t=m.groups()
        t=re.sub(r'<![^>]*>|<[%$]>','',t)
        tok=re.split(r'[.,]|<->',t)
        for j,w in enumerate(tok):
            yield dict(line=l,kind=typ,num=j+1,of=len(tok),final=int(j+1==len(tok)),value=w,bare=w.replace("'",""),marked=int("q'o" in w or "qo'" in w),next=t[t.find(w)+len(w):][:3] if tok.count(w)==1 else '?')
def inventory():
    rows=[];tab=[]
    for src,path in [('ZL',ZL),('IT',IT)]:
        R=list(text_rows(path));qod=[r for r in R if r['bare']=='qod']
        for r in R:
            if not (r['bare']=='qod' or r['marked']):continue
            p=r['line'].split('.')[0];f=fol(p);ws=words(r['line'])
            chosen=[w for w in ws if w[3]==r['bare']]
            w=ws[r['num']-1] if len(ws)==r['of'] else chosen[0] if len(chosen)==1 else None
            rows.append(dict(src=src,p=p,hand=f['hand'],sheet=f['bifolio'],**r,word=w[0] if w else '',read=w[3] if w else '',box=boxstr(w[2]) if w else ''))
        for label,check in [('qo',lambda t:'qo' in t),('start_qo',lambda t:t.startswith('qo')),('qod',lambda t:t=='qod')]:
            for h in '12345*':
                sel=[r for r in R if check(r['bare']) and (h=='*' or fol(r['line'].split('.')[0])['hand']==h)]
                tab.append(dict(src=src,group=label,hand=h,words=len(sel),marked=sum(r['marked']for r in sel),final=sum(r['final']for r in sel),final_marked=sum(r['final']*r['marked']for r in sel)))
    write(OUT/'plumes_text.tsv',rows);write(OUT/'plumes_counts.tsv',tab)
def qopage(p):
    f=fol(p);gs=f['glyphs'];info=[];hits=[]
    eligible=[]
    for j in range(len(gs)-1):
        a,b=gs[j:j+2]
        if a[1]!='q' or b[1]!='o' or a[0]!=b[0]:continue
        w=f['words'][a[0]];L=f['lines'][w[1]]
        if L[1]!='P':continue
        passed=bool(a[2] and b[2] and L[4] and L[4][4] and 9<=L[4][4]<=50 and min(b[2][:2])>30)
        info.append(dict(p=p,hand=f['hand'],line=L[0],word=w[0],eva=w[3],j=j,q=a[3],o=b[3],checked=int(passed),obox=boxstr(b[2])))
        if passed:eligible.append((j,w,L,a,b))
    if not eligible:return info,[]
    z=cv.GaussianBlur(cv.imread(str(scan(p)),1)[:,:,1].copy(),(3,3),.65)
    inkboxes=[(j,g,bb) for j,(_,g,bb,*_)in enumerate(gs) if bb]
    for j,w,L,a,b in eligible:
        xh=L[4][4];x,y,X,Y=b[2];mx=(x+X)/2
        H,W=z.shape;base=level(L[4],mx)
        if not Y-.8*xh<=base<=Y+.8*xh:base=Y
        # q and o ink may itself be boxed along with the putative plume.
        x0=max(0,int(mx-2.85*xh));x1=min(W,int(mx+2.55*xh))
        y0=max(0,int(base-4.1*xh));y1=min(H,int(base+.5*xh))
        crop=z[y0:y1,x0:x1]
        if crop.size<50:continue
        intensity=contrast(z[max(0,int(Y-1.6*xh)):Y,x:X])
        if intensity is None:continue
        other=np.zeros(crop.shape,np.uint8)
        for ji,g,(l,t,r,d) in inkboxes:
            if ji in (j,j+1) or l>x1 or r<x0 or t>y1 or d<y0:continue
            other[max(0,t-y0):min(d,y1)-y0,max(0,l-x0):min(r,x1)-x0]=1
        k=2*round(xh)+1
        delta=cv.subtract(cv.blur(crop,(k,k)),crop)
        proposals=[]
        for fraction in (.21,.30,.40):
            mask=(delta>max(11,round(fraction*intensity[1]))).astype(np.uint8)
            num,lab,stat,cent=cv.connectedComponentsWithStats(mask,connectivity=8)
            for ii in range(1,num):
                u,v,ww,hh,area=map(int,stat[ii])
                if min(u,v)<=1 or u+ww>=crop.shape[1]-1 or v+hh>=crop.shape[0]-1:continue
                if not (.45*xh<=hh<=1.84*xh and .3*xh<=ww<=1.69*xh and .065*xh*xh<=area<=1.27*xh*xh):continue
                cx,cy=cent[ii]+[x0,y0]
                offset=(cx-mx)/xh;rise=(base-cy)/xh;gap=(base-y0-v-hh)/xh
                if not (-1.35<=offset<=1.1 and 1.28<=rise<=2.90 and .80<=gap<=2.28):continue
                ink=lab[v:v+hh,u:u+ww]==ii
                oc=float(other[v:v+hh,u:u+ww][ink].mean())
                if oc>.45:continue
                strength=float(np.quantile(delta[v:v+hh,u:u+ww][ink],.8))/intensity[1]
                if strength<.32:continue
                score=min(1.,ww/xh/.72)*min(1.,hh/xh/.82)*(1.-oc)*min(1.,strength)
                xx=u+x0;yy=v+y0
                proposals.append(dict(p=p,line=L[0],word=w[0],eva=w[3],j=j,hand=f['hand'],x=xx,y=yy,X=xx+ww,Y=yy+hh,box=boxstr([xx,yy,xx+ww,yy+hh]),cx=round(cx,2),cy=round(cy,2),
                            xh=xh,rise=round(rise,3),offset=round(offset,3),gap=round(gap,3),fill=round(area/(ww*hh),3),occ=round(oc,3),strength=round(strength,3),pct=fraction,score=round(score,4)))
        groups=[]
        for c in sorted(proposals,key=lambda x:-x['score']):
            match=next((k for k in groups if overlap(k[0],c)>.38),None)
            if match is None:groups.append([c])
            else:match.append(c)
        for k in groups:
            hits.append(dict(**k[0],stable=len(set(t['pct']for t in k))))
    return info,hits
def run():
    inventory()
    with Pool(4) as pool:
        out=pool.map(qopage,pages())
    infos=[r for a,b in out for r in a]
    marks={r['word'] for r in read(OUT/'plumes_text.tsv')if r['src']=='ZL' and r['marked']=='1'}
    cand=[dict(seq=i+1,**r,marked=int(r['word']in marks)) for i,r in enumerate(r for a,b in out for r in b)]
    write(OUT/'plumes_scope.tsv',infos);write(OUT/'plumes_image.tsv',cand)
    print(len(infos),sum(t['checked'] for t in infos),len(cand),Counter((t['marked'],t['stable']) for t in cand))
    print(sorted(marks-{r['word']for r in cand}))
if __name__=='__main__':run()
