from sweep import *
import sweep as sweep
import sensitivity as implanted
def inputs():
    u={}
    for r in from_first('sensitivity'):
        if r['mode']=='full':
            u.setdefault(int(r['page']),{})[int(r['id'])]=r
    first=list(u)[:8]
    keep=list(u)[8:]
    rnd=np.random.default_rng(808197)
    fresh=rnd.choice(sorted(set(images)-set(u)-{187,192}),60,replace=False).tolist()
    assert len(keep)==32 and not set(fresh).intersection(keep+first)
    items=[]
    for pg in keep+fresh:
        if pg in u:rng=np.random.default_rng(1281192+pg)
        else:rng=rnd
        w,h=int(images[pg]['width']),int(images[pg]['height'])
        for i in range(4):
            x,y=int(rng.integers(128,w-128)),int(rng.integers(128,h-128))
            theta=float(rng.uniform(0,360));kind='pR' if i%2==0 else 'pD'
            raw=''
            if pg in u:
                v=u[pg][i]
                assert [x,y,round(theta,6),kind]==[int(v['x']),int(v['y']),float(v['angle']),v['kind']]
                raw=float(v['located'])
            items.append(('previous' if pg in u else 'new',pg,i,x,y,theta,kind,raw))
    return items
def initialize():
    sweep.init()
    implanted.source=field(192).astype('float32')
def run(cases):
    ans=[];base=field(cases[0][1])
    for case in cases:
        origin,pg,i,x,y,theta,kind,prior=case
        signal=base[y-128:y+128,x-128:x+128]
        noise=int(np.sum(signal[64:-64,64:-64]>=16*8))
        level='dense' if noise>128**2*.03 else 'light'
        for method in (implanted.trials if origin=='new' else ('full',)):
            sample,truth=implanted.synthetic(signal,theta,kind,method)
            for tag,net in sweep.bank.items():
                if tag!='narrow' and method not in ('full','pale','zero'):continue
                g,_,_=net.find(sample,top=1000,limit=.42)
                rank,score=locate(g[0],*truth,kind=='pD',12)
                if rank:
                    v=g[0][rank-1];err=max(abs(arc(float(v[9])+theta)),abs(arc(float(v[14])+theta)))
                else:err=''
                best=[pool[0,0] if len(pool) else 0 for pool in g]
                ans.append([*case,level,noise,method,tag,rank,score,err,*best])
    return ans
def report(a):
    s=[]
    for origin in ('previous','new'):
        for method in implanted.trials:
            for tag,threshold in LIMIT.items():
                for background in ('all','light','dense'):
                    t=[r for r in a if r[0]==origin and r[10]==method and r[11]==tag and background in (r[8],'all')]
                    if not t:continue
                    old=sum(float(r[7])>=.891344 for r in t) if origin=='previous' else ''
                    hit=lambda x:round(float(x),6)>=threshold
                    s.append([origin,method,tag,background,len(t),old,
                              sum(hit(r[13]) for r in t),sum(r[12] in range(1,11) for r in t),
                              sum(r[12]==1 for r in t),sum(hit(r[13]) and r[14]<=25 for r in t),
                              sum(hit(r[15]) for r in t),sum(hit(r[16]) for r in t),
                              sum(r[12]>0 for r in t),np.median([r[13] for r in t])])
    table('power','source mode method background n previous passed first10 first within25 overall reflected found median',s)
    print([x[:12] for x in s if x[3]=='all' and x[2]=='narrow'])
def main():
    cases=inputs();now=time.monotonic();rec=[]
    table('positions','source page id x y theta kind previous',cases)
    with ProcessPoolExecutor(max_workers=3,initializer=initialize) as p:
        for i,v in enumerate(p.map(run,[cases[j:j+4] for j in range(0,len(cases),4)]),1):
            rec.extend(v)
            if i%10==0 or i*4==len(cases):
                print(i*4,'positions in',round(time.monotonic()-now,1),'s',flush=True)
    table('recovered','source page id x y theta kind previous background noise mode method place score error best reflected',rec)
    report(rec)
if __name__=='__main__':main()
