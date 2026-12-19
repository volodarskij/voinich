"""Exploratory whole-suffix hypotheses after the single-character analysis."""
from test_variant import *
extra=['in','iin','run']
classes=names+extra
comp=['r','l','n','in','iin','run']
def expand(rows):
    for r in rows:
        yield r
        if r.c=='n' and r.v.endswith('in'):
            for c in extra:
                if c=='run':
                    stem=r.v[:-1].rstrip('i')
                elif r.v.endswith(c): stem=r.v[:-len(c)]
                else: continue
                if stem: yield r._replace(c=c,stem=stem)
def sim(rows,c,seed):
    rng=np.random.default_rng(seed)
    hidden={r.name:r._replace(c='hidden') for r in rows if r.c==c and r.end and rng.random()<.5}
    return [r for r in rows if r.c not in ('m','g') and not (r.end and r.name in hidden)]+list(hidden.values())
def run(rows,label,t):
    tests=[r for r in rows if r.end and r.c==t]
    predict=fit(rows,tests,classes)
    stats=Counter()
    for r in rows:
        if r.c not in comp:continue
        for q in (r.q,'*'):
            stats[q,0,r.c,r.stem]+=1
            if r.end:
                stats[q,1,r.c,r.stem]+=1
                for e in (r.end+1,4):
                    stats[q,e,r.c,r.stem[-1]]+=1
                    stats[q,e,r.c,'*']+=1
    def get(q,e,c,f):
        return stats['*',e,c,f]-stats[q,e,c,f]
    rowscore=[]
    for q in sorted({r.q for r in tests}):
        p=predict(q)
        for i,r in enumerate(tests):
            if r.q!=q:continue
            f=r.stem[-1]
            scores={k:{} for k in ('full','simple','any','final')}
            for c in comp:
                pooled=(.5+get(q,4,c,f))/(len(alph)*.5+get(q,4,c,'*'))
                scores['simple'][c]=np.log2((get(q,r.end+1,c,f)+30*pooled)/(get(q,r.end+1,c,'*')+30))
                scores['full'][c]=np.log2(p[i,classes.index(c)]/p[i,0])
                scores['any'][c]=int(get(q,0,c,r.stem)>0)
                scores['final'][c]=int(get(q,1,c,r.stem)>0)
            for name,res in scores.items():
                rowscore.append(dict(dataset=label,model=name,q=q,loc=r.name,word=r.v,stem=r.stem,end=r.end,**res))
    outputs=[];joint=[]
    for model in ('full','simple','any','final'):
        sub=[r for r in rowscore if r['model']==model]
        qs=sorted({r['q'] for r in sub})
        for gr in ['ALL','equal_q','nonT','line','par','after_a','after_i','after_o']+qs:
            rs=[r for r in sub if gr in ('ALL','equal_q') or gr==r['q'] or (gr=='nonT' and r['q']!='T') or
                (gr=='line' and r['end']==1) or (gr=='par' and r['end']==2) or gr=='after_'+r['stem'][-1]]
            if not rs:continue
            x=np.array([[r[c] for c in comp] for r in rs])
            if gr=='equal_q':
                x=np.array([x[[r['q']==q for r in rs]].mean(0) for q in qs])
            v=x.mean(0)
            outputs.append(dict(dataset=label,model=model,group=gr,count=len(rs),winner=comp[v.argmax()],**dict(zip(comp,v))))
            if gr=='ALL' and model in ('any','final'):
                a=Counter(','.join(c for c in comp[:-1] if r[c]) or 'none' for r in rs)
                for k,v in a.most_common():joint.append(dict(dataset=label,model=model,choices=k,count=v))
    return outputs,rowscore,joint

def main():
    res=[];details=[];joint=[];tasks=[]
    for label,book,join in [('ZL','ZL',False),('IT','IT',False),('ZLjoin','ZL',True)]:
        rows=list(expand(tokens(book,join)))
        out,sc,d=run(rows,label,'m');res+=out;details+=sc;joint+=d
        for c in extra:
            for strat in (['q+end','q+end+hand','q+end+hand+prefix','q+end+hand+prefix+len'] if label=='ZL' else ['q+end']):
                tasks.append(([r for r in rows if r.end and r.c in ['m',c]],'m',c,strat,9000+len(tasks),label,9999))
    rows=list(expand(tokens()))
    for i,c in enumerate(['r','l','n','in','iin','run']):
        label='sim_'+c
        masked=sim(rows,c,900+i)
        out,sc,d=run(masked,label,'hidden');res+=out;details+=sc;joint+=d
        for b in comp:
            if b!=c and b not in ('r','l','in','iin'):continue
            for strat in ['q+end','q+end+hand+prefix+len']:
                tasks.append(([r for r in masked if r.end and r.c in ['hidden',b]],'hidden',b,strat,9000+len(tasks),label,9999))
    with ProcessPoolExecutor(4) as executor:
        checks=list(executor.map(permute,tasks))
    for fn,data in [('scores',res),('held',details),('joint',joint),('permutation',checks)]:
        write(HERE/('suffix_'+fn+'.tsv'),data)
if __name__=='__main__':main()
