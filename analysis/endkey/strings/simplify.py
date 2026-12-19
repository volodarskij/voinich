"""Small unsatisfiable extensions of the two anchor forms via bit-set intersections."""
from pair import *
import numpy as np
from functools import lru_cache
class Profile:
    def __init__(self,masks,n):
        self.a=np.asarray(masks,dtype=np.uint64)
        self.n=np.asarray(n,dtype=np.int64)
        self.all=(1<<len(masks))-1
        self.sets={w:int.from_bytes(np.packbits((self.a>>i)&np.uint64(1),bitorder='little').tobytes(),'little') for i,w in enumerate(CHART)}
    def contains(self,words):
        a=self.all
        for w in words:
            a&=self.sets[w]
            if not a:return False
        return bool(a)
    @lru_cache(maxsize=16384)
    def count(self,m):
        return int(self.n[(self.a&m)==m].sum())
    def support(self,words):return self.count(flag(words))
    def minimal(self,words):
        if self.contains(words):return []
        for n in range(1,len(words)+1):
            levels=[v for v in combinations(words,n) if not self.contains(v)]
            if levels:return levels
def summarize(data):
    masks,weights,mods=map(np.asarray,zip(*data))
    samples={'f66_54_55':['okedy','ykeeody','okeody','qokeey','dyky'],'f66_51_55':['okedy','ykeeody','okeody','qokeey','dyky','qokeedy'],'f66_long':F66[:10],'f66':F66,'qok_ok':[p+s for p in ['qok','ok'] for s in TAIL[:5]],'other_long':[w for w in CHART if len(tokens(w))>=4],'all':CHART}
    loc=[];extra=[];details=[];lists=[]
    for m in [0,1,2]:
        selected=mods==m if m<2 else mods>=0
        table=Profile(masks[selected],weights[selected])
        for tag,lst in samples.items():
            n=table.support(lst)
            z=[] if n else table.minimal(lst)
            print(m,tag,'keys',n,'minimum additions',len(z[0]) if z else '-','sets',len(z),'examples',z[:3],flush=True)
            lists.append([m,tag,n,len(z[0])+2 if z else '',len(z),','.join(ANCHOR+lst)])
            for seq in z:
                drop=[table.support([w for w in seq if w!=x]) for x in seq]
                assert min(drop)>0
                loc.append([m,tag,len(seq)+2,','.join(ANCHOR+list(seq)),','.join(map(str,drop))])
        for w in CHART:extra.append([m,w,table.support([w])])
        for i in range(len(F66)+1):
            details.append([m,i,','.join(ANCHOR+F66[:i]),table.support(F66[:i])])
        hinge=table.support(F66[:4]);plain=table.support(F66[:5])
        print('K 6, K 7',hinge,plain)
        if m==0:assert (hinge,plain)==(87193*2,8512*2)
    write('pair_minimal.tsv','merged_set group total forms keys_dropping_each_nonanchor',loc)
    write('pair_expansion.tsv','merged_set extra keys',extra)
    write('pair_folio.tsv','merged_set additional forms keys',details)
    write('pair_summary.tsv','merged_set group keys minimum_size minimum_sets forms',lists)
def cached():
    with (B/'pair_masks.tsv').open() as f:
        next(f)
        return [(int(b),int(n),int(m)) for m,b,n,*v in (line.split() for line in f)]
if __name__=='__main__':summarize(cached())
