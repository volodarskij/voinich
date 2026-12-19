"""Straight radial transects across each of the four text bands and three gaps."""
from angular import *
from scale import samples
def run():
    v,_=photos('f57');v=box(v,8)-box(v,1)
    g=geometry();bounds=g[2].ravel()
    intervals=list(zip(bounds[::2],bounds[1::2]))
    segments=[intervals[0]]
    for i in range(1,4):segments.extend([(intervals[i][1],intervals[i-1][0]),intervals[i]])
    data=[];scores=[];sloped=[];fields=[]
    zone=(TH>=300.2)&(TH<=307.5)
    ortho=np.arange(300.2,307.501,.025)
    for (a,b),label in zip(segments,('2','2-3','3','3-4','4','4-5','5')):
        rad=np.arange(np.ceil(a)+6,np.floor(b)-6)
        profile=sample(v,*polar(TH[None,:],rad[:,None],g))
        groups=np.array([z.mean(axis=0) for z in np.array_split(profile,5)])
        peak=groups.min(axis=0)
        mean=profile.mean(axis=0)
        fields.append(peak)
        for tag,arr in [('all_five',peak),('mean',mean)]:
            j=int(np.argmax(np.where(zone,arr,-1e10)))
            data.append([label,tag,TH[j],mean[j],peak[j],np.sum(peak[zone]>1),np.sum(peak[zone]>3),np.sum(peak[zone]>5),sum(zone),np.mean(arr>arr[j]),*groups[:,j]])
        for i in np.flatnonzero(zone):
            scores.append([label,TH[i],mean[i],peak[i],*groups[:,i]])
        # Independent end angles. Search the same range in each strip.
        start,end=np.meshgrid(np.arange(300.25,307.51,.125),np.arange(300.25,307.51,.125))
        start=start.ravel();end=end.ravel()
        theta=np.linspace(start,end,len(rad))
        q=sample(v,*polar(theta,rad[:,None],g))
        gs=np.array([z.mean(axis=0) for z in np.array_split(q,5)])
        for tag,arr in [('all_five',gs.min(axis=0)),('mean',q.mean(axis=0))]:
            j=int(np.argmax(arr))
            sloped.append([label,tag,rad[0],rad[-1],start[j],end[j],q[:,j].mean(),gs[:,j].min(),*gs[:,j]])
    def s(z):return np.array(z)[:,zone].min(0)
    for label,q in [('four',fields[::2]),('two',fields[2:5:2]),('incl_gap',fields[2:5]),('seven',fields)]:
        u=s(q)
        data.append([label,'joint',TH[zone][u.argmax()],'',u.max(),sum(u>1),sum(u>3),sum(u>5),sum(zone),'','','','','',''])
    gaps=[]
    k,l,h=next(samples());step=np.r_[l[1:],l[0]+360]-h
    for i in range(68):
        angle=(TH-h[i])%360
        mask=(angle>.3)&(angle<step[i]-.3)
        idx=(i+1)%68
        middle=(h[i]+step[i]/2)%360
        p=fields[4][mask]
        j=fields[2][mask]
        gaps.append([i+1,idx+1,step[i],1+int(sum(step>step[i])),middle,p.max() if len(p) else '',j.max() if len(j) else ''])
    table('edge','band criterion angle mean low above1 above3 above5 N fraction_better s1 s2 s3 s4 s5',data)
    table('edge_profile','band theta mean low s1 s2 s3 s4 s5',scores)
    table('sloped','band method inner outer start end mean low s1 s2 s3 s4 s5',sloped)
    table('openings','after before degrees rank middle cross4 weak3',gaps)
if __name__=='__main__':run()
