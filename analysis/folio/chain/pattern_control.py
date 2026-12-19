from patterns import *

def compare(book):
    items=collect(book)['letters_word']
    idx=defaultdict(set)
    for lang,q,_,s,_ in items:idx[lang,signature(s)].add((q,s))
    pairs=list(scan(items))
    test=defaultdict(set)
    for _,(qa,_,a),(qb,_,b) in pairs:test[qa,qb].add((a,b))
    results=[]
    for (qa,qb),examples in sorted(test.items()):
        tables={}
        for src,dst in ('AB','AA','BB'):
            pairs=set()
            for (lang,key),left in idx.items():
                if lang!=src:continue
                pairs.update((x,y) for q,x in left if q not in (qa,qb)
                             for r,y in idx.get((dst,key),()) if r not in (qa,qb) and x!=y)
            counts=defaultdict(Counter)
            remove=defaultdict(lambda:defaultdict(Counter))
            for x,y in pairs:
                for u,v in zip(x,y):
                    if u!=v:
                        counts[u][v]+=1
                        for z in (x,y):remove[z][u][v]+=1
            tables[src+dst]=counts,remove,pairs
        for a,b in sorted(examples):
            for i,(u,v) in enumerate(zip(a,b)):
                if u==v:continue
                row=dict(qa=qa,qb=qb,A=''.join(a),B=''.join(b),index=i+1,source=u,target=v)
                for label,(counts,remove,pairs) in tables.items():
                    c=counts[u].copy()
                    for z in (a,b):c.subtract(remove[z][u])
                    for x,y in ((a,b),(b,a)):
                        if (x,y) in pairs:
                            c.update(t for s,t in zip(x,y) if s==u and s!=t)
                    row[label]=min(+c,key=lambda w:(-c[w],w),default='')
                results.append(row)
    write(D/f'{book}-char-control.tsv',results)
    print(book,len(results),{k:sum(r[k]==r['target'] for r in results) for k in ('AB','AA','BB')})
    print(Counter((r['source'],r['target']) for r in results).most_common(10))

if __name__=='__main__':
    for b in FILES:compare(b)
