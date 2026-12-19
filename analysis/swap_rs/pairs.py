"""Ask where the 12 preassigned letters make short excerpts possible."""
from transfer import pages,M1
from anchor import mapping
from common import *
def check():
    src=Index({k:''.join(ws) for k,ws in latin().items()})
    m=mapping()
    letter={c:src.bits(src.arr==k) for k,c in enumerate(ALPH)}
    stats=[];allcounts=[];starts_at=[]
    for mode in ('ZL','IT','ZL+'):
        for page,loc,flat,roles,events in pages(mode):
            if page in M1:continue
            groups=defaultdict(list)
            lines=[a.split(':')[0] for a in loc]
            for x,p in events:
                if flat[x] in m and flat[x+1] in m:
                    groups[lines[x],lines[p]].append((x,p))
            for (prev,cur),evs in groups.items():
                what=' / '.join(flat[x]+' '+flat[x+1] for x,p in evs)
                for scope in ['two','second']:
                    a=lines.index(prev if scope=='two' else cur)
                    b=len(lines)-lines[::-1].index(cur)
                    ws=flat[a:b];rs=roles[a:b];size=len(ws)
                    def display(l,r):
                        return ''.join(shift(m[w],u*l+v*r) if w in m else '.' for w,(u,v) in zip(ws,rs))
                    fixed=display(1,-3)
                    # Screen on the letters and equality tests unaffected by any rule.
                    keep=src.valid(size)
                    for j,(w,r) in enumerate(zip(ws,rs)):
                        if w in m and not any(r):keep &= letter[m[w]]>>j
                    links=constraints(ws,[0]*size)
                    for i,j,d in links:
                        if rs[i]==rs[j]:keep &= src.compare(j-i,d)>>i
                    # For remaining positions, solve for allowed shift pairs using
                    # affine forms in both parameters over the alphabet mod 23.
                    def test(i):
                        cons=[]
                        for j,(w,(u,v)) in enumerate(zip(ws,rs)):
                            if w in m and (u or v):cons.append((u,v,delta(m[w],src.s[i+j])%N))
                        for j,k,_ in links:
                            if rs[j]!=rs[k]:
                                cons.append((rs[k][0]-rs[j][0],rs[k][1]-rs[j][1],delta(src.s[i+j],src.s[i+k])%N))
                        return tuple(cons)
                    # Vectorized scan over candidate positions.
                    valid=np.unpackbits(np.frombuffer(keep.to_bytes((len(src.s)+7)//8,'little'),dtype='u1'),bitorder='little')
                    ix=np.flatnonzero(valid)
                    filters=[]
                    for j,(w,(u,v)) in enumerate(zip(ws,rs)):
                        if w in m and (u or v):
                            filters.append((u,v,(src.arr[ix+j]-ALPH.index(m[w]))%N))
                    for j,k,_ in links:
                        if rs[j]!=rs[k]:filters.append((rs[k][0]-rs[j][0],rs[k][1]-rs[j][1],(src.arr[ix+k]-src.arr[ix+j])%N))
                    assert len(filters)>0
                    counts={}
                    for l in range(-11,12):
                        for r in range(-11,12):
                            allowed=np.ones(len(ix),dtype=bool)
                            for u,v,values in filters:allowed&=values==((u*l+v*r)%N)
                            n=int(allowed.sum())
                            counts[l,r]=n
                            allcounts.append([mode,cur,scope,l,r,n])
                            if n:
                                i=int(ix[allowed.argmax()])
                                assert all((u*l+v*r)%N==z for u,v,z in test(i))
                                t=src.s[i:i+size]
                                k=m.copy()
                                for w,(u,v),c in zip(ws,rs,t):
                                    if w:
                                        val=shift(c,-u*l-v*r)
                                        assert k.setdefault(w,val)==val
                                if (l,r) in [(0,0),(1,-3)]:starts_at.append([mode,cur,scope,l,r,n,*src.where(i),t])
                    stats.append([mode,prev,cur,what,scope,display(0,0),fixed,counts[0,0],counts[1,-3],sum(c>0 for c in counts.values())])
    write('pairs.tsv','mode first second groups scope plain_text shifted_text plain_hits shifted_hits working_keys',stats)
    write('pairkeys.tsv','mode second scope left right starts',allcounts)
    write('pair_examples.tsv','mode second scope left right starts book offset0 sample',starts_at)
    for r in stats:print(*r)
if __name__=='__main__':check()
