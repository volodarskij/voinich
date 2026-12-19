from matched import *
def simulations():
    rng=np.random.default_rng(550320)
    reps=200;n=0
    book=np.zeros((3,reps),float);avoided=np.zeros_like(book)
    for d in pages():
        P=lineprofiles(d)
        for q in chunks(d):
            if not all(j in P for j in q):continue
            mask=np.logical_and.reduce([P[j][0]for j in q]);m=int(mask.sum())
            if m<60:continue
            n+=1
            base=np.array([(P[j][1][mask],P[j][2][mask]) for j in q],dtype='float32')
            order=rng.random((reps,4)).argsort(axis=1)
            bases=rng.integers(m,size=(4,reps))
            coin=rng.random((4,reps))
            step=max(1,round(np.mean([P[j][5]for j in q])/5))
            choose=np.array([0,-step,step])
            xx=np.arange(m)[None,:]
            for k,rate in enumerate([0,.5,1.]):
                bottom=[];top=[]
                for j in range(4):
                    arr=base[order[:,j]]
                    ii=(xx+bases[j,:,None])%m
                    if j and k:
                        scores=[]
                        for dx in choose:
                            upper=np.take_along_axis(arr[:,1],(ii+dx)%m,axis=1)
                            scores.append(np.maximum(0,bottom[-1]+upper-3.25).sum(1))
                        choice=np.where(coin[j]<rate,np.argmin(scores,axis=0),0)
                        avoided[k]+=choice!=0
                        ii=(ii+choose[choice,None])%m
                    bottom.append(np.take_along_axis(arr[:,0],ii,axis=1))
                    top.append(np.take_along_axis(arr[:,1],ii,axis=1))
                u=bottom[0]-bottom[2];v=top[3]-top[1]
                cc=((u-u.mean(1,keepdims=True))*(v-v.mean(1,keepdims=True))).mean(1)
                book[k]+=(cc>0)+.5*(cc==0)
    out=[]
    for j,x in enumerate(book):
        out.append(dict(rate=[0,.5,1.][j],n=n,reps=reps,mean=x.mean(),percent=x.mean()/n*100,sd=x.std(),
            lo=np.quantile(x,.025),hi=np.quantile(x,.975),max=x.max(),ge301=sum(x>=301),moved=avoided[j].mean()/(3*n)))
    save(B/'simulation.tsv',out);print(out,flush=True)
    save(B/'simulations.tsv',[dict(run=i,plain=x,half=y,all=z)for i,(x,y,z)in enumerate(book.T)])

def intervals():
    rng=np.random.default_rng(134588)
    M=read(B/'matched_rows.tsv');P=read(B/'puzzle_rows.tsv')
    O=read(B/'order_rows.tsv')
    net=read(B/'core_rows.tsv')
    outs=[]
    def boot(tag,groups):
        arr=defaultdict(list)
        for sheet,val in groups:arr[sheet].append(float(val))
        counts=np.array([len(g) for g in arr.values()]);correct=np.array([sum(g)for g in arr.values()])
        u=rng.integers(len(arr),size=(30000,len(arr)))
        samples=correct[u].sum(axis=1)/counts[u].sum(axis=1)
        leave=(correct.sum()-correct)/(counts.sum()-counts)
        outs.append(dict(test=tag,n=counts.sum(),sheets=len(arr),wins=correct.sum(),frac=correct.sum()/counts.sum(),
            low=np.quantile(samples,.025),high=np.quantile(samples,.975),min_loo=leave.min(),max_loo=leave.max(),
            pos_sheets=sum(correct>.5*counts)))
    for c in ['R1','R4','word','origin','no_x0','R1_center']:
        boot(c,[(r['sheet'],float(r[c])>0)for r in M if r[c]])
    boot('core',[(r['sheet'],float(r['network'])>0)for r in net])
    boot('known_x_gap',[(r['sheet'],int(float(r['R1'])>0)-int(float(r['no_x0'])>0)) for r in M])
    boot('order',[(r['sheet'],r['correct'])for r in O if r['mode']=='R1'])
    for c in ['R1','-100','100']:
        boot('common_'+c,[(r['sheet'],float(r[c])>0) for r in P if r['-100'] and r['100']])
    save(B/'intervals.tsv',outs)
    save(B/'quires.tsv',[dict(quire=q,n=len(g),hit=sum(float(r['R1'])>0 for r in g),
                             typed=sum(float(r['R4'])>0 for r in g),reset=sum(float(r['no_x0'])>0 for r in g))
                        for q,g in [(q,[r for r in M if r['q']==q])for q in sorted(set(r['q']for r in M))]])
if __name__=='__main__':
    intervals();simulations()
