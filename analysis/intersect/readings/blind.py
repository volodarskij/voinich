"""Conditional false transfer frequency for the primary letter search.
Shuffle known positions within each further row. Keep the same permutation for
all candidates for a given triangle, including different collections and directions."""
from report import *
import random
from hashlib import sha256
R=99

def blind():
    rows,_,_=pickle.loads((T/'ZL.pkl').read_bytes());p=holds(rows)
    groups=defaultdict(lambda:defaultdict(set))
    corp={cat:Corpus('letter',cat)for cat in cats}
    for r in csv.DictReader(open('tested.tsv'),delimiter='\t'):
        if r['version']!='ZL' or r['unit']!='letter': continue
        q=tuple(r['locus'+str(j)]for j in range(1,4));h=p(q)
        starts=tuple(int(r['offset'+str(i)])for i in [1,2,3])
        cat=r['collection'];direction=int(r['direction']);m=corp[cat].mapping(rows,q,starts,direction)
        ws=tuple(tuple(m.get(x,-rows[t].index(x)-1)for x in rows[t]) for t in h)
        groups[cat][q,direction,ws].add(starts)
    @lru_cache(None)
    def order(q,rank,places,rep):
        if not rep:return places
        seed=sha256(repr((q,rank,places,rep)).encode()).digest()
        x=list(places)
        random.Random(seed).shuffle(x)
        return x
    total=np.zeros((R+1,3),dtype=int)
    for cat,gg in groups.items():
        alts={(q,d,ws,rep):starts for (q,d,ws),starts in gg.items() for rep in range(R+1)}
        for rank in range(3):
            allq=defaultdict(list)
            for x in alts:
                q,d,ws,rep=x;w=ws[rank];s=list(w)
                locs=tuple(i for i,t in enumerate(w) if t>0)
                for i,j in zip(locs,order(q,rank,locs,rep)):s[i]=w[j]
                allq[tuple(s[::d])].append(x)
            specs=[' '.join(map(str,[len(t),-1,0,-1,0,-1,0,*t]))for t in allq]
            positions=subprocess.check_output(['./check',str(corp[cat].fn),'all'],input='\n'.join(specs)+'\n',text=True).splitlines()
            assert len(positions)==len(allq)
            survived={}
            for (w,queries),line in zip(allq.items(),positions):
                if not line:continue
                hits=list(map(int,line.split()))
                for x in queries:
                    q,d,ws,rep=x
                    keep={starts for starts in alts[x]if any(all(pos+len(w)<=a or pos>=a+len(rows[name]) for a,name in zip(starts,q)) for pos in hits)}
                    if keep:
                        survived[x]=keep;total[rep,rank]+=len(keep)
            alts=survived
            if not alts:break
        print(cat,total[0],flush=True)
    assert total[0,0]==12 and total[0,2]==1
    tsv('blind.tsv','permutation pass1 pass2 pass3',[(i,*a)for i,a in enumerate(total)])
    print('at least observed',np.sum(total>=total[0],axis=0),'out of',R+1)
if __name__=='__main__':blind()
