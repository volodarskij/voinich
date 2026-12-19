"""Brute-force reference by enumerating every key on a tiny alphabet. No pruning."""
from query import *
import subprocess,tempfile,string
def solver(seqs,books,k,limits):
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)/'s';target=Path(tmp)/'t'
        seqfile(source,seqs);seqfile(target,books)
        result=subprocess.run([D/'errors',source,target,str(k),*map(str,limits)],check=True,text=True,capture_output=True)
    return list(parse(result.stdout.splitlines()))
def parse(lines):
    for line in lines:
        *ints,ops=line.split()
        yield (*map(int,ints),ops)
def verify(row,q,b,k):
    idx,ref,i,j,u,v,c,n,ops=row
    f={};inverse={};z=0;ok=False
    assert len(ops)-ops.count('=')==c
    y0=v
    while z<len(ops):
        if (u,v)==(i,j) and ops[z:z+k]=='='*k:ok=True
        t=ops[z];z+=1
        if t=='=':
            x,y=q[u],b[v]
            assert f.setdefault(x,y)==y and inverse.setdefault(y,x)==x
        if t!='+':u+=1
        if t!='-':v+=1
    assert ok and v-y0==n and u<=len(q) and v<=len(b)
    return f
def align(a,b):
    # For each edit budget, longest target prefix with some matching prefix of a.
    best=[0]*4
    p=list(range(len(a)+1))
    for j,y in enumerate(b,1):
        col=[j]
        for i,x in enumerate(a,1):
            col.append(min(col[-1]+1,p[i]+1,p[i-1]+(x!=y)))
        for d in range(min(col),4):best[d]=j
        p=col
    return best
def oracle(seqs,books,k,abc):
    values=defaultdict(lambda:[0]*4)
    for r,s in enumerate(seqs):
        for key in itertools.permutations(abc):
            q=s.translate(str.maketrans(abc,''.join(key)))
            for t,b in enumerate(books):
                for i in range(len(s)-k+1):
                    seed=q[i:i+k]
                    for j in range(len(b)-k+1):
                        if seed!=b[j:j+k]:continue
                        left=align(q[:i][::-1],b[:j][::-1]);right=align(q[i+k:],b[j+k:])
                        ref=values[r,t,i,j]
                        for d in range(4):ref[d]=max([ref[d]]+[left[l]+k+right[d-l] for l in range(d+1)])
    return values
def compare():
    rng=random.Random(631500);abc='abc'
    for k in (1,2,4,6):
        queries=[''.join(rng.choices(abc,k=rng.randint(3,13))) for _ in range(12)]
        books=[''.join(rng.choices(abc,k=rng.randint(4,14))) for _ in range(10)]
        expect=oracle(queries,books,k,abc)
        for limits in ([k]*4,[k+3,k+3,k+6,k+6]):
            result=solver(queries,books,k,limits)
            got=defaultdict(lambda:[0]*4)
            for row in result:
                r,t,i,j,_,_,errors,length,_=row
                verify(row,queries[r],books[t],k)
                entry=got[r,t,i,j]
                for d in range(errors,4):entry[d]=max(entry[d],length)
            for m,row in expect.items():
                for j,a in enumerate(row):
                    if a>=limits[j]:assert got[m][j]==a,(m,got[m],row,k,j)
                    else:assert got[m][j]<=a
            assert not set(got)-set(expect)
        print(k,len(expect),'anchors',flush=True)
def planted():
    rng=random.Random(6317502)
    ref=(D/'references.txt').read_text().splitlines();seqs=[];books=[];records=[]
    for i in range(144):
        n=35 if i<36 else 59
        budget=1 if i<36 else 3
        while True:
            source=rng.randrange(len(ref));t=ref[source]
            if len(t)<n:continue
            j=rng.randrange(len(t)-n+1)
            s=t[j:j+n]
            if len(set(s))<=19:break
        key=dict(zip(sorted(set(s)),rng.sample(ABC,19)))
        q=''.join(key[x] for x in s)
        pattern=''
        positions=[17] if budget==1 else ([14,29,44] if i%2 else sorted(rng.sample(range(1,n-1),3)))
        for p in positions[::-1]:
            op=('+-X'[i%3] if i<72 else rng.choice('+-X'))
            pattern=op+pattern
            if op=='+':q=q[:p]+q[p+1:]
            elif op=='-':q=q[:p]+rng.choice(ABC)+q[p:]
            else:q=q[:p]+rng.choice(ABC.replace(q[p],''))+q[p+1:]
        seqs.append(q);books.append(s)
        records.append([i,source,j,n,pattern,','.join(map(str,positions))])
    result=solver(seqs,books,14,[35,35,59,59])
    found=defaultdict(int)
    for row in result:
        i,t,a,b,x,y,e,n,z=row
        verify(row,seqs[i],books[t],14)
        if i==t and e<=(1 if i<36 else 3):found[i]=max(found[i],n)
    for r in records:
        r.append(found[r[0]]);assert r[3]==r[-1],r
    tsv(D/'planted.tsv','id reference offset length error positions decoded',records)
    print('positive controls',len(found),flush=True)
if __name__=='__main__':compare();planted()
