"""Follow-up to next_table_k."""
from switches import *
stats=[['mode','setting','distance','subset','n','agree','expected','excess_pp','p','variable_slots','kk','kt','tk','tt']]
table=[['mode','line','i','j','first','second','k1','k2','observed_p_k2','base_p_k2']]
for mode in ('ZL','IT','ZL+'):
    raw=list(records(mode))
    rows=[r for r in raw if r.word in V]
    idx={(r.line,r.number):i for i,r in enumerate(rows)}
    words={(r.line,r.number):r for r in raw}
    choice=np.array([V[r.word][2] for r in rows],np.int8)
    q=np.array([V[r.word][1] for r in rows])
    tails=np.array([V[r.word][0] for r in rows])
    out=np.array([r.q not in ('M','T') for r in rows])
    edges={}
    for d in (1,2,3):
        pairs=[]
        for i,r in enumerate(rows):
            j=idx.get((r.line,r.number+d))
            if j is None or not r.valid or not r.left:continue
            if all((r.line,r.number+h) in words and words[r.line,r.number+h].right for h in range(d)):
                pairs.append((i,j))
        edges[d]=np.array(pairs).T
    for strict in (True,False):
        rng=np.random.default_rng(692105)
        strata=defaultdict(list)
        for i,r in enumerate(rows):
            strata[r.page,q[i],tails[i],r.pos if strict else ''].append(i)
        sims=np.broadcast_to(choice[:,None],(len(rows),9999)).copy()
        movable=np.zeros(len(rows),bool)
        for g in strata.values():
            if choice[g].min()!=choice[g].max():
                movable[g]=True
                sims[g]=rng.permuted(sims[g],axis=0)
        for d,(a,b) in edges.items():
            diff=tails[a]!=tails[b]
            for label,m in [('all',np.ones(len(a),bool)),('different',diff),('outside_MT',diff&out[a]),
                            ('other_q',diff&(q[a]!=q[b])),('same_q',diff&(q[a]==q[b]))]:
                i,j=a[m],b[m]
                agree=int((choice[i]==choice[j]).sum())
                null=(sims[i]==sims[j]).sum(axis=0)
                c=np.bincount(choice[i]*2+choice[j],minlength=4)
                stats.append([mode,'position' if strict else 'side',d,label,len(i),agree,
                              round(null.mean(),4),round(100*(agree-null.mean())/len(i),4),
                              (1+(null>=agree).sum())/10000,int((movable[i]|movable[j]).sum()),*c[::-1]])
    a,b=edges[1]
    sel=tails[a]!=tails[b]
    i,j=a[sel],b[sel]
    z={'T':tails[i],'U':tails[j],'Q':q[i],'N':q[j],'K':choice[i],
       'P':np.array([rows[l].pos for l in i]),'L':np.array([rows[l].left[-1] for l in i]),
       'H':np.array([language[rows[l].page] for l in i])}
    groups=np.array([rows[l].q for l in i])
    y=choice[j]
    base=cv(z,'THPLUNQ',y,groups)[0]
    full=cv(z,'THPLUNQK',y,groups)[0]
    aggregate(mode,'different_tail',y,{'base':binary(base),'full':binary(full)},groups,[('base','full')])
    for h,(u,v) in enumerate(zip(i,j)):
        r,s=rows[u],rows[v]
        table.append([mode,r.line,r.number,s.number,r.word,s.word,choice[u],choice[v],round(full[h],6),round(base[h],6)])
    for name,val in [('pair_null',stats),('pair_cases',table),('pair_scores',summary),('pair_gain',gains)]:save(name+'.tsv',val)
    print(mode,stats[-30:-25],flush=True)
