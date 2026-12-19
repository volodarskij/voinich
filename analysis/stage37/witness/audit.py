"""Recheck key pairs against independent TEI reads, and verify the anchor optimizer."""
from collections import Counter
import hashlib, random
from corpus import HERE, Reader, basic, documents, read, write
from discover import chain,change,ms
from validate import FAMILIES,signature

CASES=[
    ("b4.0211", "w1.0214", "first",1,1),
    ("bs2.0012", "h2.0077","first",1,1),
    ("b4.0170", "w1.0173","right",3,3),
    ("b4.0094", "w1.0098","right",4,4),
    ("b4.0189","w1.0040","right",5,4)
]
def main():
    rng=random.Random(37)
    for _ in range(500):
        p=sorted(set((rng.randrange(40),rng.randrange(40)) for _ in range(50)))
        lengths={}
        for i,j in p:
            lengths[i,j]=1+max((v for (u,w),v in lengths.items() if u+3<=i and w+3<=j),default=0)
        got=chain(p)
        assert len(got)==max(lengths.values())
        assert all(i+3<=u and j+3<=v for (i,j),(u,v) in zip(got,got[1:]))
    pairs={(r["a"],r["b"]):r for r in read(HERE/"pairs.tsv")}
    seqs={}
    for a,b in pairs:
        if ms(a)=="b4" and ms(b)=="w1" and (change(a,-1),change(b,-1)) not in pairs:
            length=1
            while (change(a,length),change(b,length)) in pairs:length+=1
            seqs[a,b]=length
    print("B4,W1 longest runs", sorted(seqs.items(),key=lambda kv:-kv[1])[:5])
    observed={(r["a"],r["b"],r["test"],int(r["i"]),int(r["j"])):r for r in read(HERE/"open.tsv")}
    docs={}
    counts=Counter()
    for name,src,r in documents():
        if name not in ("b4","w1","bs2","h2"):continue
        parser=Reader(name)
        parser.node(r.find(".//body"))
        docs.update(parser.tokens)
        if name in ("b4","w1"):
            for v in parser.tokens.values():
                for t in v:
                    if basic(t.expanded) in ("czu","zu"):counts[name,basic(t.expanded),int(t.first)]+=1
    print("Czu,Zu",sorted(counts.items()))
    rows=[]
    for case in CASES:
        a,b,kind,i,j=case
        r=observed[case]
        p,q=docs[a],docs[b]
        deltas=FAMILIES[kind][1]
        assert 0 not in deltas
        left=signature(p,i-1,deltas)
        right=signature(q,j-1,deltas)
        assert sum(u==v for u,v in zip(left,right))==int(r["score"])
        assert (r["group"]=="selected")==((a,b) in pairs)
        if (a,b) in pairs:
            pos=[tuple(map(int,s.split(","))) for s in pairs[a,b]["coords"].split()]
            assert all(x>=13 and y>=13 and [t.norm for t in p[x-1:x+2]]==[t.norm for t in q[y-1:y+2]] for x,y in pos)
            assert all(x+3<=u and y+3<=v for (x,y),(u,v) in zip(pos,pos[1:]))
        for side,key,idx in (("a",a,i),("b",b,j)):
            for n,t in enumerate(docs[key][:12],1):
                rows.append([a,b,kind,side,key,n,int(n==idx),t.loc,int(t.first),t.expanded,t.base,t.norm,t.flags])
    write("examples.tsv","a b test side key n target loc line_first expanded base norm flags",rows)
    for r in read(HERE/"images.tsv"):
        assert hashlib.sha256((HERE/r["file"]).read_bytes()).hexdigest()==r["sha256"]
    print("OK")
if __name__=="__main__":main()
