from lex import *
from scipy.stats import binomtest
for ed in ['ZL','IT']:
    v=load(D/(ed+'_runway.tsv'));g=defaultdict(list)
    for t in v:g[t['p'],t['stem']].append(t)
    for a,b,extra in [('m','iin',False),('rl','iin',False),('m','rl',False),('m','rl',True),('m','in',False),('rl','in',False)]:
        def choices(x):return ('r','l') if x=='rl' else (x,)
        z=[]
        for k,r in g.items():
            if extra and not any(t['suffix']=='iin'for t in r):continue
            u,w=[[float(t['pre_x'])for t in r if t['suffix'] in choices(h)]for h in (a,b)]
            if u and w:z.append(np.mean(u)-np.mean(w))
        print(ed,a,b,extra,len(z),sum(x>0 for x in z),round(np.median(z),5),round(binomtest(sum(x>0 for x in z),len(z)).pvalue,5))
    margins={r['line']:r for r in load(D/(ed+'_margin.tsv'))}
    for cutoff,flag in [(.1,'1'),(.2,'1'),(.1,'0'),(-1,'0')]:
        G=defaultdict(list)
        for t in load(D/(ed+'_amwidth.tsv')):
            r=margins.get(t['line'])
            if not r:continue
            if t['last']=='1' and (float(r['slack'])<=cutoff or r['end']!=flag):continue
            G[t['p'],t['stem']].append((int(t['last']),int(t['suffix']=='m')))
        rng=np.random.default_rng(116);obs=0;null=np.zeros(19999);n=0;ex=[]
        for k,items in G.items():
            h=sum(a for a,b in items);m=sum(b for a,b in items)
            if not 0<h<len(items):continue
            n+=h;obs+=sum(a*b for a,b in items)
            null+=rng.hypergeometric(h,len(items)-h,m,len(null))
            if any(a*b for a,b in items):ex.append(k)
        print(ed,cutoff,flag,obs,n,round(null.mean(),2),np.quantile(null,[.025,.975]),(1+sum(null>=obs))/20000)
        if cutoff==.2:print(ex)
