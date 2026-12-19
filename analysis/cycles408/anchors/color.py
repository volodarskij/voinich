"""Trace comparisons on 1006187 / 1006186, including a search-controlled shifted baseline."""
from gap import *
def offsets():
    px,py=np.meshgrid(np.arange(-90,91,6),np.arange(-90,91,6))
    ok=(np.hypot(px,py)>=24)&(np.hypot(px,py)<=90)
    return np.r_[0,px[ok]],np.r_[0,py[ok]]
def fields(source,x,y):
    i,j=x.min()-127,y.min()-127
    a=source[j:y.max()+128,i:x.max()+128]
    if a.ndim==2:
        for radius in (5,8,12):yield radius,box(a,radius)-box(a,1),x-i,y-j
    else:
        z=a[:,:,0].astype(float)-a[:,:,1]
        for radius in (5,8,12):yield radius,box(z,1)-box(z,radius),x-i,y-j
def corrline(ev,rows):
    z=ev-ev.mean()
    c=rows-rows.mean(0)
    return (c*z[:,None]).sum(0)/(np.linalg.norm(z)*np.linalg.norm(c,axis=0))
def run():
    report=[];ext=[];path=[]
    vv,rr=photos('f57');rr=rr[:,::-1]
    with (H.parent/'images.tsv').open() as f:
        names={r['pages']:r for r in csv.DictReader(f,delimiter='\t')}
    with Image.open(H.parent/names['f57v']['path']) as im:color=np.asarray(im)
    dx,dy=offsets()
    with (H/'measures57.tsv').open() as f:raw=list(csv.DictReader(f,delimiter='\t'))
    for name in traces57:
        p=points57(name);xx,yy,ids=p.T
        uu,ww=np.array([(round(float(a['recto_x'])),round(float(a['recto_y']))) for a in raw if a['name']==name]).T
        selections={'all':np.arange(len(xx))}
        if name=='arc':selections.update(zip(['upper','bend'],np.array_split(selections['all'],2)))
        else:selections.update({str(k):selections['all'][ids==k] for k in np.unique(ids)})
        for part,g in selections.items():
            x,y,u,w=xx[g],yy[g],uu[g],ww[g]
            for (size,vs,a,b),(_,rgb,s,t),(_,rs,c,d) in zip(fields(vv,x,y),fields(color,x,y),fields(rr,u,w)):
                v=vs[b[:,None]+dy,a[:,None]+dx];e=v[:,0]
                red=rgb[t[:,None]+dy,s[:,None]+dx]
                r=rs[d[:,None]+dy,c[:,None]+dx]
                for mode,z in [('verso',v.mean(0)),('red_green',red.mean(0)),('recto',r.mean(0)),('ncc',corrline(e,r))]:
                    report.append([name,part,len(x),size,mode,*summary(z)])
                if size==8 and part=='all':
                    path.extend(zip([name]*len(x),x,y,u,w,e,red[:,0],r[:,0]))
                if name!='arc':continue
                ticks=[];vals=[];cc=[]
                for j in range(-4,5):
                    for i in range(-4,5):
                        q=rs[d[:,None]+dy+j,c[:,None]+dx+i]
                        ticks.append((i,j));vals.append(q.mean(0));cc.append(corrline(e,q))
                for mode,arr in [('recto',np.array(vals)),('ncc',np.array(cc))]:
                    idx=np.argmax(arr[:,0])
                    ext.append([name,part,len(x),size,mode,*ticks[idx],*summary(arr.max(axis=0))])
    cols='value control_mean control95 control_max ge controls'
    table('colors','name part points radius mode '+cols,report)
    table('close57','name part points radius mode dx dy '+cols,ext)
    table('dots57','name x y rx ry verso red_green recto',path)
if __name__=='__main__':run()
