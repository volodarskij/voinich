"""Distance from the traced points to recto strokes (measured on Yale scans)."""
from registration import *
def distances(mask,limit):
    x=np.arange(mask.shape[1],dtype=np.int32)[None,:]
    left=x-np.maximum.accumulate(np.where(mask,x,-10000),axis=1)
    right=np.minimum.accumulate(np.where(mask,x,10000)[:,::-1],axis=1)[:,::-1]-x
    horizontal=np.minimum(np.minimum(left,right),limit)**2
    best=horizontal.copy()
    for y in range(1,limit):
        np.minimum(best[y:],horizontal[:-y]+y*y,out=best[y:])
        np.minimum(best[:-y],horizontal[y:]+y*y,out=best[:-y])
    return np.sqrt(best)
def main():
    report=[];records=[];marks=[]
    for page in BOXES:
        with (H/'model.tsv').open() as f:
            beta=np.array([r[7:] for r in csv.reader(f,delimiter='\t') if r[0]==page and r[1]=='2'],float).reshape(6,2)
        v,r=photos(page)
        x,y,st=trace(page).T
        u,w=warp_xy(x,y,beta)
        rectox=r.shape[1]-1-u
        px,py=np.meshgrid(np.arange(-90,91,6),np.arange(-90,91,6))
        ok=(np.hypot(px,py)>=24)&(np.hypot(px,py)<=90)
        dx,dy=np.r_[0,px[ok]],np.r_[0,py[ok]]
        w,u=np.round(w).astype(int),np.round(u).astype(int)
        x0,y0=u.min()-252,w.min()-252
        a=r[y0:w.max()+253,x0:u.max()+253]
        soft=box(a,1)
        local=box(a,12)-soft
        rv=u[:,None]-x0+dx;rh=w[:,None]-y0+dy
        val=soft[rh[:,0],rv[:,0]]
        v0,h0=x.min()-32,y.min()-32
        vv=v[h0:y.max()+33,v0:x.max()+33]
        ev=(box(vv,7)-box(vv,1))[y-h0,x-v0]
        print(page,'trace: med. contrast on verso',np.median(ev),'recto',np.median(local[rh[:,0],rv[:,0]]))
        details=[]
        for cut,gap in [(135,20),(155,12),(175,8),(255,12)]:
            mask=(soft<cut)&(local>=gap)
            ds=distances(mask,151)[rh,rv];d=ds[:,0]
            print(page,cut,'distance: min, p25, p50, p75',np.percentile(d,[0,25,50,75]))
            details.append(d)
            for radius in (3,6,9,12,16,24,32,48):
                near=(ds<=radius).sum(axis=0)
                hit=near[0];ctl=near[1:]
                report.append([page,cut,gap,radius,len(d),hit,hit/len(d),ctl.mean()/len(d),np.quantile(ctl,.95)/len(d),ctl.max()/len(d),sum(ctl>=hit),len(ctl),d.min(),np.median(d)])
                if radius in (9,16):print(' ',radius,hit,len(d),round(ctl.mean(),2),int(sum(ctl>=hit)))
            for i in np.unique(st):
                a0=d[st==i]
                marks.append([page,i,cut,gap,len(a0),a0.min(),np.median(a0),sum(a0<=9),sum(a0<=16)])
        records.extend(zip([page]*len(x),st,x,y,ev,rectox,w,val,*details))
    table('distances','page cut gap radius points hits fraction control_mean control95 control_max ge controls min_d median_d',report)
    table('strokes','page stroke cut gap points min_d median_d hits9 hits16',marks)
    table('measures','page stroke x y verso_contrast recto_x recto_y_rounded recto_L d135 d155 d175 dcontrast',records)
if __name__=='__main__':main()
