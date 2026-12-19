"""Independent check of ungapped, direct windows of length 19 in either direction."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *
B=Path(__file__).resolve().parent
def canon(s):
    letters={}
    return bytes(letters.setdefault(c,len(letters)) for c in s)
def exact(q,b):
    f={};r={}
    for i,(x,y) in enumerate(zip(q,b)):
        if f.setdefault(x,y)!=y or r.setdefault(y,x)!=x:return i
    return min(len(q),len(b))
def direct(versions):
    books=dict(zip([r['source'] for r in read_tsv(OUT/'catalog.tsv')],(ROOT/'corpus/book.txt').read_text().splitlines()))
    tests=[];totals=[];prev=None
    for v in versions:
        seqs=list(segments('ZL' if v.startswith('mix') else v,int(v[-1]) if v.startswith('mix') else 0))
        subset={(row['entry'],int(row['dir']),row['book'],int(row['offset'])) for row in read_tsv(OUT/f'{v}_hits.tsv') if row['seed_nulls']=='0'}
        index=defaultdict(list)
        for k,(_,_,s,loc) in enumerate(seqs):
            for d in (-1,1):
                q=s[::d]
                for i in range(len(q)-18):
                    index[canon(q[i:i+19])].append((k,d,i))
        counts=Counter();new=set()
        # The library is enumerated independently for each transliteration.
        for name,b in books.items():
            for j in range(len(b)-18):
                hit=index.get(canon(b[j:j+19]))
                if not hit:continue
                for k,d,i in hit:
                    _,_,s,loc=seqs[k]
                    raw=s[::d][i:]
                    n=exact(raw,b[j:])
                    assert n>=19
                    start=loc[::d][i]
                    counts[n]+=1
                    new.add((start,d,name,j))
                    tests.append([v,start,d,name,j,n,raw[:n],b[j:j+n]])
        assert new==subset,(v,list(new-subset)[:4],list(subset-new)[:4])
        totals.append((v,len(new),max(counts,default=0),sum(counts.values())))
        print(totals[-1],flush=True)
    tsv('direct.tsv','edition entry direction book offset length input reading',tests)
    tsv('direct_counts.tsv','edition direct19 max all',totals)
if __name__=='__main__':direct(sys.argv[1:] or ('ZL','IT','mix1','mix2','mix3','ZL+'))
