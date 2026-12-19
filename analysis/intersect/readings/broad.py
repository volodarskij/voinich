"""Extension to all less-constrained word triples. Keep the main key IDs stable."""
from report import *
def broad():
    out=[];summary=[];keys=[]
    for v in versions:
        rows,tri,_=pickle.loads((T/f'{v}.pkl').read_bytes())
        pick=holds(rows);stat=Counter()
        for cat in cats:
            cor=Corpus('word',cat)
            headers=[];payload=[]
            for d in [1,-1]:
                for line in (T/f'{v}.word.{cat}.{d}.0').read_text().splitlines():
                    pre=line.split(maxsplit=9);h=int(pre[8])
                    if not h:continue
                    q=tri[int(pre[1])];c=constraints(rows,q)
                    if c>=10:continue
                    assert c==9
                    if h>5000:pre=engine('word',cat,d,query(rows,[q]),cap=h).split(maxsplit=9)
                    points=list(map(int,pre[9].split()));assert len(points)==h*3
                    for i in range(0,len(points),3):
                        starts=points[i:i+3];k=cor.mapping(rows,q,starts,d)
                        held=pick(q)
                        payload.append(cor.check(rows,q,starts,d,k,held[0]))
                        headers.append((q,d,starts,held))
            for (q,d,starts,held),(count,at) in zip(headers,cor.batch(payload)):
                stat['all']+=1
                if count:
                    k=cor.mapping(rows,q,starts,d)
                    shared={x for x in k if sum(x in rows[n]for n in q)>1}
                    stat['pass_1']+=1
                    extra=cor.batch([cor.check(rows,q,starts,d,k,h) for h in held[1:]])
                    if all(n for n,p in extra):stat['pass_3']+=1
                    mask=' '.join(cor.ids[k[x]] if x in k else '_' for x in rows[held[0]])
                    code=f'W{len(out)+1:06d}'
                    out.append((code,v,cat,d,*q,*starts,held[0],mask,count,extra[0][0],extra[1][0],len(shared),len(set(k[x]for x in shared))))
                    for x,y in k.items():
                        names=[n for n in q if x in rows[n]]
                        p=starts[q.index(names[0])]
                        keys.append((x,cor.ids[y],'word',cat,*cor.where(p,len(rows[names[0]])),names[0],code,v,d,9,count,'pass_3' if all(n for n,p in extra) else 'pass_1',len(names),','.join(names)))
        print(v,stat,flush=True)
        summary.append((v,9,stat['all'],stat['pass_1'],stat['pass_3']))
    tsv('broad.tsv','version constraints triples pass_1 pass_3',summary)
    tsv('weak.tsv','key_id version collection direction locus1 locus2 locus3 offset1 offset2 offset3 test_locus predictions transfer transfer2 transfer3 n_shared n_shared_values',out)
    tsv('weak_candidates.tsv','eva reading unit collection source start context locus key_id version direction constraints transfer status n_loci loci',keys)
if __name__=='__main__':broad()
