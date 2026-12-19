"""Re-read every 25-symbol match, including changed controls, from its comparison rule."""
from extract import *
def verify(v):
    ref=dict(zip((r['source'] for r in read_tsv(OUT/'catalog.tsv')),(ROOT/'corpus/book.txt').read_text().splitlines()))
    hits=read_tsv(B/(v+'_hits.tsv'))
    targets=set(r['page'] for r in hits)
    wanted=set((r['page'],r['rule']) for r in hits)
    channels={}
    for pg,(quire,rows) in copies(v).items():
        if not (pg in targets or 'quire.'+quire in targets or 'all' in targets):continue
        for method,seq in path.make_paths(rows):
            tags=[(p,rule) for p,rule in wanted if p in (pg,'quire.'+quire,'all') and rule.rsplit('.',1)[0]==method]
            if not tags:continue
            bank=path.streams(seq)
            for tag in tags:
                ledger=channels.setdefault(tag,[])
                data=bank[tag[1].split('.')[-1]]
                if tag[0]==pg:ledger.extend(data)
                else:ledger.extend(c for c in data if c is not None)
    allrows=[]
    for h in hits:
        p,k,d,j,q,y,n,m=list(h.values());j,y,n,m=map(int,(j,y,n,m))
        signs=channels[p,k][::1 if d=='+' else -1][j:]
        text=ref[q][y:]
        a={};b={}
        length=0
        for x,t in zip(signs,text):
            if x is None or x in a and a[x]!=t or t in b and b[t]!=x:break
            a[x]=t;b[t]=x;length+=1
        assert length==n and m==sum(c in signs[:35] for c in signs[35:min(n,59)])
        render=lambda seq:''.join(str(x) for x in seq) if all(type(x)==str and len(x)==1 for x in seq) else json.dumps(seq,separators=(',',':'))
        allrows.append((v,p,k,d,j,q,y,n,render(signs[:n]),text[:n],''.join(a.get(x,'?') for x in signs[n:n+14]),text[n:n+14],render(list(a)),''.join(a.values())))
    return allrows
def main():
    allrows=[];counts=[]
    for v in ('ZL','IT','mix'):
        records=verify(v);allrows.extend(records)
        q=read_tsv(B/f'{v}_summary.tsv')[0]
        assert int(q['pairs25'])==len(records)
        counts.append([*q.values(),len(set(r[1] for r in records)),len(set(r[9] for r in records))])
        print(counts[-1],flush=True)
    tsv(B/'witness.tsv','version page rule direction offset book start length input reading next expected symbols assignments',allrows)
    tsv(B/'overview.tsv','version paths windows25 pairs25 longest pairs35 pairs59 units different_outputs',counts)
if __name__=='__main__':main()
