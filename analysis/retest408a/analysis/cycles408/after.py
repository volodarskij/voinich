"""Transfer frozen two-name mappings, then count alternative placements."""
from variants import *
def paired():
    seen={}
    for r in read("variant_pairs.tsv"):
        seen[r["ed"]]={a:b for a,b in (p.split('=') for p in r["key"].split())}
    return seen
def check():
    rows=[]; totals=[]; samples=[]
    for ed,key in paired().items():
        back=ed=='ZL'
        for test in FILES:
            d=data(test);z=sequences(d,False,back)
            for a,s in ( [('f73r.22','cheydaiinqoc' if test=='ZL' else 'cheydaiinqoi'),
                           ('f73v.5','cheoralokegalot' if test=='ZL' else 'cheoralokedalot')] if back
                         else [('f73r.5','rshetch' if test=='IT' else 'rshetee'),
                               ('f73v.5','laiinykaipyor')]):
                line=flat(d[a][2])
                assert line.count(s)==1,(a,s,line)
                samples.append((ed,test,a,line.index(s)+1,s,''.join(key.get(c,'?') for c in s[::-1 if back else 1])))
            def match(kind,label,i,seq,t):
                D=variable(seq,t,0,1)
                A={k:v for k,v in D.items() if all(key.get(x,y)==y for x,y in k)}
                strict={k:v for k,v in A.items() if all(x in key for x,y in k)}
                a,p,s,_=next(iter((strict or A).values()),('','','',''))
                rows.append((ed,test,kind,label,t,len(D),len(A),len(strict),a,p,s,''.join(key.get(c,'?') for c in s)))
                return A
            for typ in ['morgan','common','both','months','notes','mixed']:
                if typ in LISTS:V=[[a] for a in targets(typ)]
                elif typ=='mixed':V=variants('common');V[9]=['sagitarius']
                else:V=variants(typ)
                sets=[]
                for i,tt in enumerate(V):
                    sets.append({})
                    for t in tt:sets[-1].update(match(typ,SIGNS[i],i,z[i],t))
                for portion in ('others','all'):
                    S=sets[:8] if portion=='others' else sets
                    sol=Solver(S)
                    best,_,_=sol.survey()
                    totals.append((ed,test,typ,portion,len(best),' '.join(S[i][best[i]][3] for i in sorted(best)),keystr({x:y for x,y in show(best,S).items() if x not in key})))
            for addr in 'f68r1.37 f68r2.6 f68r2.31 f68r3.22'.split():
                s=flat(d[addr][2])[::-1 if back else 1];seq=[(addr,m.start()+1,m[0]) for m in re.finditer('[a-z]+',s)]
                for t in ['sol','luna']:match('sky',addr,0,seq,t)
    write('fixed.tsv','fitted test list place name free_maps extension_maps fixed_maps example_locus position cipher output',rows)
    write('fixed_joint.tsv','fitted test list scope compatible names additional_key',totals)
    write('fixed_readings.tsv','fitted test locus start eva_forward output',samples)
def exchange():
    results=[];summary=[];obs=Counter()
    for ed,g,b in product(FILES,[False,True],[False,True]):
        d=data(ed)
        S=sequences(d,g,b)
        for scope in ('all','Cc'):
            seq=[[r for r in s if scope=='all' or d[r[0]][0]=='Cc'] for s in S]
            right={w:[variable(s,w,0,1) for s in seq] for w in ('sagittarius','sagitarius')}
            left={w:[variable(s,w,0,1) for s in seq] for w in ('scorpio','scorpius')}
            print(ed,g,b,scope,[(w, sum(map(len,v))) for w,v in {**left,**right}.items()],flush=True)
            for u,D in left.items():
                for v,E in right.items():
                    solver=Solver(D+E)
                    for i,j in product(range(10),repeat=2):
                        if i==j:continue
                        n=sum(solver.allowed(10+j,k,i).bit_count() for k in range(len(E[j])))
                        a=p=s=c=q=t=key=''
                        if n:
                            sol=solver.solution([i,10+j])
                            key=keystr(show(sol,solver.D))
                            a,p,s,_=D[i][sol[i]]
                            c,q,t,_=E[j][sol[j+10]]
                        x=(ed,'joined' if g else 'simple','back' if b else 'forward',scope,u,v)
                        results.append((*x,SIGNS[i],SIGNS[j],len(D[i]),len(E[j]),n,a,p,s,c,q,t,key))
                        for name,ok in (
                            ('single',u=='scorpius' and v=='sagitarius' and ed=='ZL' and b and not g),
                            ('historical',u=='scorpius' and v=='sagitarius'),
                            ('common',u=='scorpio' and v=='sagittarius'),
                            ('mixed',u=='scorpio' and v=='sagitarius'),
                            ('all',True)):
                            if ok:obs[(scope,name,i,j)]+=n
                    del solver
    write('exchange.tsv','ed units direction scope first second page1 page2 left_maps right_maps pairs locus1 start1 cipher1 locus2 start2 cipher2 key',results)
    for scope,name in sorted({x[:2] for x in obs}):
        ref=obs[scope,name,8,9]
        for subset in ('all','adjacent','single_panels','single_adjacent','same_leaf'):
            kk=[]
            for (sc,kind,i,j),v in obs.items():
                if (sc,kind)!=(scope,name):continue
                if 'adjacent' in subset and i+1!=j:continue
                if 'single' in subset and (i in (1,2) or j in (1,2)):continue
                if subset=='same_leaf' and (i,j) not in ((3,6),(4,5),(8,9)):continue
                kk.append(v)
            summary.append((scope,name,subset,len(kk),ref,sum(v>0 for v in kk),sum(v>=ref for v in kk),max(kk),sum(kk)))
    write('exchange_summary.tsv','scope rule subset n actual nonzero at_least maximum sum',summary)
if __name__=='__main__':check();exchange()
