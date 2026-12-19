"""Estimate residual offsets solely in the neighbourhood of two disputed traces."""
from color import *
def both():
    with (H.parent/'images.tsv').open() as f:
        names={r['pages']:r for r in csv.DictReader(f,delimiter='\t')}
    for side in ['v','r']:
        with Image.open(H.parent/names['f57'+side]['path']) as im:
            lum=np.asarray(im.convert('L'));a=np.asarray(im)
            yield lum,(a[:,:,0].astype(np.int16)-a[:,:,1])
def windows(x,y):
    mask=((x<-52)|(x>=52)|(y<-52)|(y>=52))
    for k in (160,100,240):
        valid=(x>=-k)&(y>=-k)&(x<k)&(y<k)&mask
        yield str(k*2),valid
        if k==160:
            for a,b in [('left',x<0),('right',x>=0),('top',y<0),('bottom',y>=0)]:
                yield a,valid&b
def ncc(v,r,mask):
    v=v[mask].astype('float64');r=r[mask].astype('float64')
    z=v-v.mean();t=r-r.mean()
    return float((z*t).sum()/np.sqrt((z*z).sum()*(t*t).sum()))
def only(a,b,d=8):
    # Prewarp the neighbourhood; measure candidate shifts in recto pixels by
    # applying the small displacement in the original sensor plane first.
    v=a-a.mean()
    rows=[]
    for j in range(-d,d+1):
        for i in range(-d,d+1):
            r=b(j,i)
            rows.append((i,j,r))
    return rows
def residual(name,channel,beta,v,r,cx,cy):
    x,y=np.meshgrid(np.arange(-240,240),np.arange(-240,240))
    u,w=warp_xy(x+cx,y+cy,beta)
    u=rr_width-1-u
    xlo=int(u.min()-40);ylo=int(w.min()-40);xhi=int(u.max()+40);yhi=int(w.max()+40)
    v0=v[cy-264:cy+264,cx-264:cx+264]
    r0=r[ylo:yhi,xlo:xhi]
    def normalize(arr):
        if channel=='L':return field(arr)
        return np.tanh((box(arr,2)-box(arr,12))/3.)
    vv=normalize(v0)[24:-24,24:-24]
    recto=normalize(r0)
    # Implement integer displacement in original recto coordinates.
    weights={label:mask for label,mask in windows(x,y)}
    i,j=(u-xlo).astype(int),(w-ylo).astype(int)
    a,b=(u-xlo-i).astype('float32'),(w-ylo-j).astype('float32')
    def shift(dx,dy):
        ii=i+dx;jj=j+dy
        return (((1-a)*recto[jj,ii]+a*recto[jj,ii+1])*(1-b)+((1-a)*recto[jj+1,ii]+a*recto[jj+1,ii+1])*b)
    candidates={k:[] for k in weights}
    for dy in range(-8,9):
        for dx in range(-8,9):
            z=shift(dx,dy)
            for label,m in weights.items():
                candidates[label].append([ncc(vv,z,m),dx,dy])
    rows=[]
    for label,opts in candidates.items():
        peak,dx,dy=max(opts)
        rows.append([name,channel,label,dx,dy,peak,opts[len(opts)//2][0],min(opts)[0]])
    return rows

def assess_mark(name,channel,beta,v,r,cx,cy,dx,dy):
    x,y=np.meshgrid(np.arange(-160,160),np.arange(-160,160))
    u,w=warp_xy(x+cx,y+cy,beta)
    u=rr_width-1-u+dx;w=w+dy
    xlo=int(u.min()-20);ylo=int(w.min()-20)
    r0=r[ylo:int(w.max())+20,xlo:int(u.max())+20]
    v0=v[cy-184:cy+184,cx-184:cx+184]
    def f(a):
        return (box(a,8)-box(a,1))*(1 if channel=='L' else -1)
    vv=f(v0)[24:-24,24:-24]
    rr=sample(f(r0),u-xlo,w-ylo)
    a=next(windows(x,y))[1]
    z=np.stack([np.ones(a.sum()),rr[a]],1)
    c=np.linalg.lstsq(z,vv[a],rcond=None)[0]
    pred=c[0]+rr*c[1]
    report=[name,channel,dx,dy,*c,ncc(vv,rr,a),ncc(vv,rr,~a),np.std(vv[~a]),np.std((vv-pred)[~a])]
    rows=[]
    xx,yy,ids=points57(name).T
    px,py=xx-cx+160,yy-cy+160
    d1,d2=offsets()
    # Nearby comparisons, each copy entirely within the available region
    assert min(px.min(),py.min(),320-px.max(),320-py.max())>=90
    test=vv[py[:,None]+d2,px[:,None]+d1]
    refs=rr[py[:,None]+d2,px[:,None]+d1]
    model=pred[py[:,None]+d2,px[:,None]+d1]
    selections={'all':np.arange(len(xx))}
    if name=='arc':selections.update(zip(['upper','bend'],np.array_split(selections['all'],2)))
    else:selections.update({str(k):selections['all'][ids==k] for k in np.unique(ids)})
    for part,g in selections.items():
        v1=test[g].mean(0);r1=refs[g].mean(0);m1=model[g].mean(0)
        rows.append([name,part,channel,dx,dy,len(g),v1[0],r1[0],m1[0],*summary(v1-m1)])
    return report,rows
def main():
    global rr_width
    (v,vg),(r,rg)=both();rr_width=r.shape[1]
    shifts=[];models=[];scores=[]
    for name,cx,cy in [('arc',1250,2240),('gap',967,946)]:
        with (H/'model57.tsv').open() as f:
            beta=np.array([row[7:] for row in csv.reader(f,delimiter='\t') if row[0]=='f57_'+name and row[1]=='2'],float).reshape(6,2)
        for channel,V,R in [('L',v,r),('RG',vg,rg)]:
            s=residual(name,channel,beta,V,R,cx,cy);shifts.extend(s)
            if channel=='L':dx,dy=s[0][3:5]
            m,z=assess_mark(name,channel,beta,V,R,cx,cy,dx,dy)
            models.append(m);scores.extend(z)
            print(name,channel,dx,dy,m[4:8],z[0][6:10],flush=True)
    table('local57','name channel subset dx dy best at_zero worst',shifts)
    table('through57','name channel dx dy c0 c1 ncc_train ncc_held sd_held sd_residual',models)
    table('residual57','name part channel dx dy n verso recto predicted residual control_mean control95 control_max ge controls',scores)
if __name__=='__main__':main()
