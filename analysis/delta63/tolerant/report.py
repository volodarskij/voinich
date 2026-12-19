"""Verify every alignment once more and locate it in the chosen reading."""
from verify import *
def inspect(run,corpus,k):
    log=D/(run+'.stats')
    values=log.read_text().split();totals=dict(zip(values[::2],map(int,values[1::2])))
    raw=list(parse((D/(run+'.raw')).read_text().splitlines()))
    assert totals['results']==len(raw)
    valid_rows={r[0] for r in raw}
    sources=read_tsv(D/'book.tsv')
    books=(D/'references.txt').read_text().splitlines()
    tests=(D/(corpus+'.txt')).read_text().splitlines()
    assert totals['q_windows']==sum(max(0,len(s)-k+1) for s in tests)
    assert totals['source_windows']==sum(max(0,len(s)-k+1) for s in books)
    assert len(books)==len(sources)
    locations=defaultdict(list)
    if raw:
        used={tests[j]:j for j in valid_rows}
        versions=('IT','ZL','IT+','ZL+') if corpus=='plain' else ('mix1','mix2','mix3')
        for meta,s,loc in queries(versions):
            if s in used:locations[used[s]].append((meta,loc))
    unique={};seen=set();seqs=set();winners=defaultdict(int)
    for r in raw:
        a,b,i,j,f,o,c,n,steps=r
        key=verify(r,tests[a],books[b],k)
        s=tests[a][f:f+len(steps)-steps.count('+')]
        target=books[b][o:o+n]
        projected=''.join(key.get(u,'?') for u in s)
        unique.setdefault((a,b,f,o,c,n,steps),[key,s,target,projected])
        for meta,loc in locations[a]:
            v,p,join,method,trim,d,_,_=meta
            winners[(v,p,method,c)]=max(n,winners[(v,p,method,c)])
            seen.add(p)
        seqs.add(target)
    rows=[]
    for (a,b,f,o,c,n,steps),(key,s,target,decoded) in unique.items():
        name=sources[b]['name'];first=locations[a][0];meta,loc=first
        v,p,join,method,trim,d,_,_=meta
        rows.append((a,v,p,method,trim,join,d,loc[f],name,o,n,c,s,decoded,target,steps,''.join(sorted(key)),''.join(key[y] for y in sorted(key))))
    tsv(D/(run+'_witness.tsv'),'id version page method trim joined direction first source position length errors observed projected target operations given key',sorted(rows,key=lambda a:(-a[10],a[11],a[:10])))
    tsv(D/(run+'_pages.tsv'),'version page method budget reached',[(*t,n) for t,n in sorted(winners.items())])
    return (run,k,len(tests),*totals.values(),len(unique),len(seen),len(seqs),max((r[10] for r in rows),default=0))
if __name__=='__main__':
    jobs=[('plain','plain',14),('shuffled','shuffled',14),('loose','plain',14),('sloose','shuffled',14)]
    jobs.extend((f'{s}11',s,11) for s in ('plain','shuffled') if (D/f'{s}11.stats').exists())
    results=[inspect(*job) for job in jobs]
    tsv(D/'results.tsv','run seed sequences q_windows source_windows pairs upper records alignments pages unique_texts max',results)
    for r in results:print(r)
