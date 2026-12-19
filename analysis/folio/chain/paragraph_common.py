from paragraph import *

def common():
    books={b:{tuple(r.name for r in a):[sequence(r)['C'] for r in a] for a in paragraphs(b) if len(a)>=9} for b in FILES}
    keys=sorted(set.intersection(*(set(d) for d in books.values())))
    rng=np.random.default_rng(42)
    rows=[]
    for key in keys:
        row=dict(first=key[0],last=key[-1],length=len(key))
        for b,book in books.items():
            s=book[key]
            row[b+'_first']=mean(s[0])
            row[b+'_early']=mean(''.join(s[1:4]))
            row[b+'_late']=mean(''.join(s[6:9]))
        if None not in row.values():rows.append(row)
    write(D/'common-para.tsv',rows)
    summary=[]
    for b in books:
        for length in [0]+sorted({r['length'] for r in rows}):
            for x,y in [('first','early'),('early','late')]:
                pairs=[(r['first'].split('.')[0],r[b+'_'+x],r[b+'_'+y]) for r in rows if not length or r['length']==length]
                summary.append(dict(book=b,length=length or 'all',test=x+'_'+y,**paired(pairs,rng)))
    write(D/'common-para-summary.tsv',summary)
    print(len(keys),len(rows))
    for b in books:
        for a in paragraphs(b):
            assert all(r.p==a[0].p for r in a) and a[0].start and a[-1].end
    from source import load
    for b in books:
        profiles=load(D/f'{b}-para-profile.tsv')
        d={(r['stream'],r['length'],r['direction'],int(r['index'])):r for r in profiles}
        for (f,n,direction,i),r in d.items():
            if n.isdigit() and direction=='start':
                assert r['pooled']==d[f,n,'end',int(n)+1-i]['pooled']

if __name__=='__main__':common()
