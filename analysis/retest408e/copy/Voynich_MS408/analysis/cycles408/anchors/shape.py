"""Follow-up after seeing the raw threshold results. No rendering."""
from distance import *
import json

def blobs(mask):
    a=np.pad(mask,1,mode='constant',constant_values=False)
    m=np.zeros(a.shape,np.int32)
    dims=[(0,0)]
    for y,x in zip(*np.where(a)):
        if not a[y,x]:continue
        queue=[(y,x)];a[y,x]=False
        for j,i in queue:
            m[j,i]=len(dims)
            for w in range(j-1,j+2):
                for u in range(i-1,i+2):
                    if a[w,u]:
                        queue.append((w,u));a[w,u]=False
        span=np.ptp(queue,axis=0).max()+1
        dims.append((len(queue),span))
    return m[1:-1,1:-1],np.array(dims)

def summary(vals):
    v=vals[0];ctl=vals[1:]
    return (v,np.mean(ctl),np.quantile(ctl,.95),ctl.max(),int(sum(ctl>=v)),len(ctl))

def main():
    report=[];records=[];marks=[]
    with (H/'measures.tsv').open() as f:raw=list(csv.DictReader(f,delimiter='\t'))
    controls={z[0]:z[4] for z in json.loads((H.parent/'concordance.json').read_text())['rows'] if z[0] in ('f1r.10','f66r.82')}
    for page in BOXES:
        v,r=photos(page)
        x,y,st=trace(page).T
        u,w=np.array([(round(r.shape[1]-1-float(a['recto_x'])),int(a['recto_y_rounded'])) for a in raw if a['page']==page]).T
        px,py=np.meshgrid(np.arange(-90,91,6),np.arange(-90,91,6))
        ok=(np.hypot(px,py)>=24)&(np.hypot(px,py)<=90)
        dx,dy=np.r_[0,px[ok]],np.r_[0,py[ok]]
        x0,y0=u.min()-252,w.min()-252
        a=r[y0:w.max()+253,x0:u.max()+253]
        soft=box(a,1)
        local=box(a,12)-soft
        rv=u[:,None]-x0+dx;rh=w[:,None]-y0+dy
        v0,h0=x.min()-32,y.min()-32
        vv=v[h0:y.max()+33,v0:x.max()+33]
        row=next(k for k in controls if k.startswith(page+'r.'))
        i,j,k,l=controls[row];recto=r[:,::-1]
        letter=recto[j-20:l+20,i-20:k+20]
        letters=box(letter,1);lc=box(letter,12)-letters
        for size in (5,8,12):
            ev=(box(vv,size)-box(vv,1))[y-h0,x-v0]
            rr=(box(a,size)-soft)[rh,rv]
            records.append([page,size,'contrast',*summary(rr.mean(0))])
            rm=rr-rr.mean(axis=0)
            ncc=(ev-ev.mean())@rm/(np.linalg.norm(ev-ev.mean())*np.linalg.norm(rm,axis=0))
            records.append([page,size,'ncc',*summary(ncc)])
        for cut,gap in [(135,20),(155,12),(175,8),(255,12)]:
            m,dim=blobs((soft<cut)&(local>=gap))
            ref,dim0=blobs((letters<cut)&(lc>=gap))
            for mass,span in ((16,8),(30,12)):
                mask=((dim[:,0]>=mass)&(dim[:,1]>=span))[m]
                pos=((dim0[:,0]>=mass)&(dim0[:,1]>=span))[ref]
                def count(mm,labels):
                    return np.unique(labels[mm]).size,mm.sum(),mm.size
                target=np.s_[w.min()-y0-16:w.max()-y0+17,u.min()-x0-16:u.max()-x0+17]
                test=np.s_[20:-20,20:-20]
                marks.append([page,cut,gap,mass,span,*count(mask[target],m[target]),row,*count(pos[test],ref[test])])
                dd=distances(mask,151)[rh,rv]
                d=dd[:,0]
                for radius in (3,6,9,12,16,24,32,48):
                    near=(dd<=radius).sum(axis=0)
                    report.append([page,cut,gap,mass,span,radius,len(d),*summary(near),d.min(),np.median(d)])
    table('counts','page cut gap mass span components pixels area control cc_control pixels_control area_control',marks)
    table('weak','page radius mode value control_mean control95 control_max ge controls',records)
    table('shaped','page cut gap mass span radius points hits control_mean control95 control_max ge controls min_d median_d',report)
if __name__=='__main__':main()
