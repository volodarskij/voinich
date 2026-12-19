"""Diagnostic at fixed centres: four rays separated by four lighter sectors?"""
from cross import photos,names,write,read,np
from itertools import groupby
def rings(a,s,x,y,v,h):
    q=np.array([[1,h],[v,1],[-1,-h],[-v,-1]],float)
    norm=lambda m: m/np.linalg.norm(m,axis=1,keepdims=True)
    branches=norm(q)
    mids=norm(branches+np.roll(branches,1,axis=0))
    dirs=np.vstack([branches,mids])
    r=np.arange(12,34)
    x0,y0=np.rint(np.array([x,y])+(r*s)[:,None,None]*dirs[None,:,:]).astype(int).transpose(2,0,1)
    w=round(s*2);d=np.arange(-w,w+1)
    m=np.mean(a[y0[:,:,None,None]+d[:,None],x0[:,:,None,None]+d],axis=(2,3))
    light=m[:,4:].min(1)
    dark=m[:,:4].max(1)
    cif=(light-dark)/np.maximum(light,1)
    return r,light,dark,cif
def calc():
    out=[];comp=[];allpoints=[]
    for src,s,xy,a in photos():
        for z in ('17','22','27'):
            rows=[r for r in read('cross_points.tsv') if r['source']==src and r['reach']==z]
            for i,row in enumerate(rows):
                x,y=map(int,(row['x'],row['y']));v=float(row['slopeV']);h=float(row['slopeH'])
                r,l,d,f=rings(a,s,x,y,v,h)
                run=max([len(list(g)) for k,g in groupby(f>0) if k]+[0])
                out.append((src,z,row['type'],row['point'],run,int(np.sum(f>0)),np.mean(f)))
                for t in zip(r,l,d,f):
                    allpoints.append((src,z,row['point'],*t))
            sub=out[-len(rows):]
            for field in [4,5]:
                div=[t[field] for t in sub if t[2]=='divider'];neg=[t[field] for t in sub if t[2]=='letter']
                target=sub[5][field]
                comp.append((src,z,['consecutive','total'][field-4],min(div),np.median(div),max(div),
                   max(neg),target,sum(t>=target for t in neg),sub[9][field]))
    write('cross_rays.tsv','source reach type point consecutive total mean',out)
    write('cross_radii.tsv','source reach point radius darkest_gap lightest_bearing relative',allpoints)
    write('cross_diagnostic.tsv','source reach count min_divider med_divider max_divider max_letter target letters_as_high morix_o',comp)
if __name__=='__main__':calc()
