from search import *
from functools import lru_cache

DEPTH=32
def holds(rows):
    by=defaultdict(list)
    for k,w in rows.items():
        for x,m in Counter(w).items():by[x].append((k,m))
    @lru_cache(None)
    def pick(q):
        used=set(fol(k)for k in q);avail=set(sum((rows[n]for n in q),[]))
        count=defaultdict(int);dist=defaultdict(int)
        for t in avail:
            for k,m in by[t]:count[k]+=m;dist[k]+=1
        ranked=sorted(count,key=lambda k:(-count[k],-dist[k],len(rows[k]),k))
        out=[]
        for k in ranked:
            if fol(k)in used:continue
            used.add(fol(k));out.append(k)
            if len(out)==DEPTH:break
        return out
    return pick

def make():
    tables=list(csv.DictReader(open('../readings/joint.tsv'),delimiter='\t'))
    jobs=[]; meta=[]
    for v in ('ZL','IT','ZL+'):
        rows,tri,lt=pickle.loads((T/f'{v}.pkl').read_bytes())
        pick=holds(rows)
        groups=defaultdict(list)
        for i,r in enumerate(tables):
            if r['version']!=v or r['unit']!='letter': continue
            q=tuple(r['locus'+str(j)] for j in (1,2,3))
            assert q in lt and constraints(rows,q)==int(r['constraints'])
            groups[r['collection'],int(r['direction'])].append((i,q,int(r['n_triples'])))
        for (cat,d),triples in groups.items():
            qs=[q for i,q,n in triples]
            ids={w:j for j,w in enumerate(sorted(set(w for q in qs for k in q for w in rows[k])))}
            names=sorted({n for q in qs for n in q})
            ix={k:j for j,k in enumerate(names)}
            data=[f'{len(names)} {len(qs)}']
            def enc(k):
                w=rows[k][::d]
                return ' '.join(map(str,[len(w)]+[ids.setdefault(t,len(ids)) for t in w]))
            data.extend(enc(k) for k in names)
            for i,q,num in triples:data.append(' '.join(str(ix[k]) for k in q))
            for i,q,num in triples:
                hs=pick(q)
                assert len(hs)==DEPTH
                data.append(f'{i} {num} {len(hs)}')
                data.extend(enc(k) for k in hs)
                meta.append((i,v,cat,d,constraints(rows,q),*q,num,*hs))
            job=f'{v}.{cat}.{d}'
            (T/f'{job}.in').write_text('\n'.join(data)+'\n')
            jobs.append((job,cat,sum(num for i,q,num in triples)))
    tsv('jobs.tsv','job cat n',sorted(jobs,key=lambda r:-r[-1]))
    tsv('masks.tsv','id version collection direction constraints locus1 locus2 locus3 n '+ ' '.join(f'hold{i+1}' for i in range(DEPTH)),meta)
if __name__=='__main__':make()
