"""Seven-band response at f1r.15. Per glyph and per transect. These are contrast, not absolute reflectance."""
from register import *
def smoothed(raw,offset=(0,0),subpixel=True):
    # All sampling is numerical. Local reference uses a high quantile in the same patch.
    prec=read(OUT/'msi_precision.tsv')
    u,v=offset
    assert [int(r['name']) for r in prec if r['main']=='1']==BANDS
    a=np.moveaxis(raw.astype(np.float32),0,2)
    a=cv.GaussianBlur(a,(5,5),.95)
    out=[]
    for j,k in enumerate(prec[1:]):
        z=a[:,:,j]
        delta=np.array([float(k['du']),float(k['dv'])],np.float32)
        d=delta-np.rint(delta) if subpixel else np.array([0,0],np.float32)
        if j!=1:d+=np.array([u,v])
        if np.any(abs(d)>.0001):
            y,x=np.indices(z.shape,dtype=np.float32)
            z=cv.remap(z,x+d[0],y+d[1],cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
        out.append(1-z/np.quantile(z,.75))
    return np.asarray(out,dtype=np.float32)
def load(offset=(0,0),sub=True):
    with np.load(IN/'spectral_samples.npz') as npz:
        for row in read(OUT/'msi_samples.tsv'):
            if row['g'] not in ('n','sh') and row['word'] not in ('f1r.15.w1','f1r.15.w2'):continue
            yield row,smoothed(npz['j'+row['j']],offset,sub)
def longest(valid):
    a=np.r_[0,np.asarray(valid,dtype=int),0]
    return int(np.max(np.flatnonzero(np.diff(a)<0)-np.flatnonzero(np.diff(a)>0),initial=0))
def compare_refs(mats):
    # Bin by visible contrast and local gradient to compare like with like.
    # Gradients catch transitions between parchment and ink and their larger positional uncertainty.
    key={};signal={};rows=[]
    for r,c in mats:
        p=32;v=c[1]
        z=c[:,p:-p,p:-p]
        gy,gx=np.gradient(v)
        slope=np.hypot(gx,gy)[p:-p,p:-p]
        group=int(r['j']); top=np.arange(z.shape[1])[:,None] < z.shape[1]*.45
        regions=['all','upper','lower'] if r['g'] in ('n','sh') else ['all']
        for reg in regions:
            ok=np.ones(v[p:-p,p:-p].shape,bool) if reg=='all' else top if reg=='upper' else ~top
            ok=np.broadcast_to(ok,slope.shape)
            m=(z[1]>.22)&ok
            d=z[:,m]
            if d.shape[1]<25:continue
            bins=np.floor(d[1]*25).astype(int)*3+(slope[m]>.02).astype(int)+(slope[m]>.06).astype(int)
            key[(group,reg)]=(r,d,bins)
            zz=np.percentile(d,85,axis=1)
            rec=dict(j=group,word=r['word'],g=r['g'],eva=r['eva'],region=reg,N=len(bins),**{f'c{k}':round(z,5) for k,z in zip(BANDS,zz)})
            rows.append(rec)
    matched=[]
    for row in rows:
        group,reg=row['j'],row['region']
        r,d,bins=key[group,reg]
        if r['g'] not in ('sh','n'):continue
        refs=[(dat,keys) for (other,a),(info,dat,keys) in key.items() if other!=group and a==reg and info['g']==r['g'] and info['tier']=='T1' and other not in (426,427)]
        mx=[]
        for k,N in Counter(bins.tolist()).items():
            if N<3:continue
            vs=[np.median(dd[:,kk==k],axis=1) for dd,kk in refs if (kk==k).sum()>=4]
            if len(vs)<4:continue
            dif=np.median(d[:,bins==k],axis=1)-np.median(vs,axis=0)
            mx.append((N,dif))
        if not mx:continue
        count=sum(n for n,v in mx)
        dev=sum(n*v for n,v in mx)/count
        matched.append({k:row[k] for k in ('j','word','g','eva','region','N')}|dict(paired=count,coverage=round(count/len(bins),4),**{f'd{k}':round(float(v),5) for k,v in zip(BANDS,dev)}))
    return rows,matched
def multi(t,weak=.20,depth=.30,lo=5,hi=25):
    # t[band,position]; two dark peaks with an intervening trough in both green and UV.
    # Split requires agreement at the same positions. Fluorescence is not needed to select.
    shade=t[1]
    inds=np.where((shade[1:-1]>=shade[:-2])&(shade[1:-1]>shade[2:])&(shade[1:-1]>=weak))[0]+1
    best=None
    for i in inds:
        for j in inds:
            if j-i<lo or j-i>hi:continue
            if max(shade[i],shade[j])<.36:continue
            b=np.argmin(shade[i:j+1])+i
            if b<=i or b>=j:continue
            m=np.minimum(t[:,i],t[:,j])
            if m[3]<weak:continue
            frac=(m-t[:,b])/np.maximum(m,.01)
            depth_min=min(frac[1],frac[3])
            if best is None or depth_min>best[0]:best=(depth_min,i,b,j)
    if not best:return 0.,-1,-1,-1
    return best
def sections(row,c):
    # The upper sector is deliberately bounded so that the initial minim or i is not a second track.
    h,w=np.asarray(c.shape[1:])-64
    z=cv.blur(c.transpose(1,2,0),(3,1)).transpose(2,0,1)
    seg=z[:,max(8,32-round(.16*h)):32+round(.52*h),32+round(.18*w):32+round(.78*w)]
    ans=[]
    for weak in (.15,.2,.26):
        peaks=[multi(v,weak) for v in seg.transpose(2,0,1)]
        for dep in (.15,.30,.45):
            good=[q[0]>=dep for q in peaks]
            ans.append(dict(j=row['j'],word=row['word'],eva=row['eva'],weak=weak,drop=dep,N=len(good),n=sum(good),run=longest(good),fraction=round(np.mean(good),4)))
    return ans
def transect(c,x):
    # Fixed geometric approximation, not an extra pass along a faint line.
    y=35+.0052*(x-34)**2
    r=.0104*(x-34)
    t=np.arange(-16,17)[:,None]/np.sqrt(1+r*r);p=np.arange(-2,3)[None,:]/np.sqrt(1+r*r)
    vals=cv.remap(c.transpose(1,2,0),(x-r*t+p).astype('float32'),(y+t+r*p).astype('float32'),cv.INTER_LINEAR).mean(1)
    return vals.T
def arc(c):
    points=[];runs=[];peaks=[]
    for x in range(40,114):
        t=transect(c,x)
        for k,val in enumerate(t.T):
            points.append(dict(x=x,z=k-16,**{f'b{b}':round(v,5) for b,v in zip(BANDS,val)}))
        for weak in (.15,.20,.26):
            d,i,k,j=multi(t,weak)
            peaks.append(dict(x=x,weak=weak,drop=round(float(d),5),i=i-16 if i>=0 else '',trough=k-16 if k>=0 else '',j=j-16 if j>=0 else ''))
    for weak in (.15,.2,.26):
        for dep in (.15,.30,.45):
            q=[v['drop']>=dep for v in peaks if v['weak']==weak]
            runs.append(dict(weak=weak,drop=dep,n=sum(q),N=len(q),run=longest(q)))
    return points,peaks,runs
def ranks(data,cmp,allrows):
    for j in [426,427]:
        for reg in ['all','upper','lower']:
            for rows,k in [(data,'c4'),(cmp,'d11'),(cmp,'d7'),(cmp,'d15')]:
                z=next((r for r in rows if r['j']==j and r['region']==reg),None)
                if z is None:continue
                for cond in ['all','daiin'] if j==426 else ['all']:
                    pool=[r for r in rows if r['g']==z['g'] and r['region']==reg and r['j']!=j and (cond=='all' or r['eva']=='daiin')]
                    if k.startswith('d'):pool=[r for r in pool if r['coverage']>=.5]
                    v=z[k]
                    if not pool: continue
                    a=np.asarray([r[k] for r in pool])
                    allrows.append(dict(j=j,region=reg,value=k,controls=cond,target=v,atleast=int(np.sum(a>=v)),N=len(a),med=round(float(np.median(a)),5),lo=round(float(np.min(a)),5),hi=round(float(np.max(a)),5),coverage=z.get('coverage',1)))
def run():
    data=list(load())
    rows,cmp=compare_refs(data)
    write(OUT/'spectra.tsv',rows)
    write(OUT/'spectra_matched.tsv',cmp)
    ranked=[]
    ranks(rows,cmp,ranked)
    write(OUT/'spectra_ranks.tsv',ranked)
    write(OUT/'spectra_splits.tsv',[r for row,c in data if row['g']=='n' for r in sections(row,c)])
    target=next(c for r,c in data if r['j']=='426')
    points,peaks,runs=arc(target)
    write(OUT/'arc.tsv',points)
    write(OUT/'arc_peaks.tsv',peaks)
    write(OUT/'arc_runs.tsv',runs)
    stable=[]
    for du,dv in [(0,0),(-1,0),(0,-1),(1,0),(0,1)]:
        with np.load(IN/'spectral_samples.npz') as npz:
            c=smoothed(npz['j426'],offset=(du,dv),subpixel=(du,dv)!=(0,0))
        for x in arc(c)[-1]:stable.append(dict(dx=du,dy=dv,**x))
    write(OUT/'arc_check.tsv',stable)
if __name__=='__main__':run()
