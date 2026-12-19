"""Exploratory one-character and exact-stem baselines and power probes."""
from test_variant import *
def simple(rows,tag,targets):
    finals=[r for r in rows if r.end]
    cmp=ordinary+list(targets)
    # Counts of the last stem character, pooling the two end positions with
    # a Jeffreys prior, then adapting to paragraph status with 30 pseudocounts.
    a=Counter()
    for r in finals:
        for q in (r.q,'*'):
            for e in (r.end,3):
                for f in (r.stem[-1],'*'):
                    a[q,e,r.c,f]+=1
    counts=Counter()
    for r in rows:
        for q in (r.q,'*'):
            for e in [0]+([1] if r.end else []):
                counts[q,e,r.c,r.stem]+=1
    tests=[r for r in finals if r.c in targets]
    def get(q,e,c,f):
        return a['*',e,c,f]-a[q,e,c,f]
    output=[];coverage=[];sim=[];joint=[]
    for t in targets:
        rs=[r for r in tests if r.c==t]
        x=np.zeros((len(rs),len(ordinary)+1))
        z=np.zeros((len(rs),len(ordinary),2),int)
        winner=np.zeros((len(rs),len(ordinary)),int)
        for i,r in enumerate(rs):
            q=r.q;e=r.end;f=r.stem[-1]
            for j,c in enumerate(ordinary+[t]):
                pooled=(.5+get(q,3,c,f))/(len(alph)*.5+get(q,3,c,'*'))
                x[i,j]=np.log2((get(q,e,c,f)+30*pooled)/(get(q,e,c,'*')+30))
                if c!=t:
                    for m in (0,1):
                        z[i,j,m]=counts['*',m,c,r.stem]-counts[q,m,c,r.stem]
        for q in ['ALL','nonT','line','par']+sorted({r.q for r in rs}):
            ix=np.array([q=='ALL' or q==r.q or (q=='nonT' and r.q!='T') or (q=='line' and r.end==1) or (q=='par' and r.end==2) for r in rs])
            if not ix.any():continue
            u=x[ix].mean(axis=0)
            output.append(dict(dataset=tag,target=t,group=q,count=ix.sum(),winner=ordinary[u[:-1].argmax()],
                               **dict(zip(ordinary+['own'],u))))
            for m,name in enumerate(('all','line_ends')):
                hits=z[ix,:,m]>0
                coverage.append(dict(dataset=tag,target=t,group=q,count=ix.sum(),words=name,
                                     **dict(zip(ordinary,hits.sum(0)))))
                for pair in ('rl','ry','ly'):
                    u1=hits[:,ordinary.index(pair[0])]
                    u2=hits[:,ordinary.index(pair[1])]
                    joint.append(dict(dataset=tag,target=t,group=q,count=ix.sum(),words=name,pair=pair,
                                      first_only=sum(u1&~u2),second_only=sum(u2&~u1),both=sum(u1&u2),neither=sum(~(u1|u2))))
        if tag.startswith('sim'):
            rng=np.random.default_rng(1080+['r','l','y','n','r+l','r(a)'].index(tag[4:]))
            for size in (15,61):
                ids=np.array([rng.choice(len(rs),size,replace=False) for j in range(1000)])
                wins=np.bincount(x[ids].mean(axis=1)[:,:-1].argmax(1),minlength=len(ordinary))
                sim.append(dict(dataset=tag,count=size,**dict(zip(ordinary,wins))))
    return output,coverage,sim,joint

def power(task):
    t,c,strat,seed=task
    sample=[r for r in final if r.c in (t,c)]
    if t=='y':
        rng=np.random.default_rng(seed)
        keep=set(rng.choice([r.name for r in sample if r.c==t],61,replace=False))
        sample=[r for r in sample if r.c!=t or r.name in keep]
    res=permute((sample,t,c,strat,7642+seed,'power',9999 if t!='y' else 999))
    res['seed']=seed
    return res
final=[r for r in tokens() if r.end]
def main():
    out=[[],[],[],[]]
    for label,book,join in [('ZL','ZL',False),('IT','IT',False),('ZLjoin','ZL',True)]:
        rows=list(tokens(book,join))
        for dest,part in zip(out,simple(rows,label,'mg')):dest.extend(part)
    rows=list(tokens())
    for i,kind in enumerate(['r','l','y','n','r+l','r(a)']):
        masked=hide(rows,kind,510+i)
        for dest,part in zip(out,simple(masked,'sim_'+kind,['hidden'])):dest.extend(part)
    for name,obj in zip(['simple','coverage','simple_sim','joint'],out):
        write(HERE/(name+'.tsv'),obj)
    tasks=[(t,c,strat,seed) for t,c in [('r','l'),('y','d'),('y','other'),('y','s')] for strat in (
        'q+end+hand','q+end+hand+prefix','q+end+hand+prefix+len') for seed in range(100 if t=='y' else 1)]
    with ProcessPoolExecutor(4) as executor: checks=list(executor.map(power,tasks))
    write(HERE/'power.tsv',checks)
if __name__=='__main__':main()
