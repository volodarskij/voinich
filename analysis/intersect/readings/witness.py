"""One row per line of each top match. Context in the source's native order."""
from report import *
def write():
    corp={};book={v:pickle.loads((T/f'{v}.pkl').read_bytes())[0]for v in versions}
    out=[]
    with open('tested.tsv')as f:
        for r in csv.DictReader(f,delimiter='\t'):
            u=r['unit'];c=r['collection'];v=r['version']
            if int(r['constraints'])<(18 if u=='letter' else 12) and r['key_id']!='K000296':continue
            if (u,c)not in corp:corp[u,c]=Corpus(u,c)
            cor=corp[u,c];rows=book[v];d=int(r['direction'])
            names=[r[f'locus{j}']for j in range(1,4)]
            starts=[int(r[f'offset{j}'])for j in range(1,4)]
            if r['key_id']=='K000296':
                hs=holds(rows)(tuple(names))
                k=cor.mapping(rows,names,starts,d)
                z=cor.batch([cor.check(rows,names,starts,d,k,h)for h in hs])
                assert all(n==1 for n,a in z)
                names+=hs;starts.extend(a for n,a in z)
            key=cor.mapping(rows,names,starts,d)
            for j,(name,p)in enumerate(zip(names,starts)):
                w=rows[name]
                out.append((r['key_id'],v,u,c,d,'fit'if j<3 else 'test',name,' '.join(w),*cor.where(p,len(w)),' '.join(cor.ids[key[x]]for x in w)))
    tsv('witnesses.tsv','key_id version unit collection direction role locus eva source start context reading_in_eva_order',out)
if __name__=='__main__':write()
