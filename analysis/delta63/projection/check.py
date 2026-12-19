"""Small-alphabet check over every subset plus planted textbook fragments."""
from pathlib import Path
import random,itertools,subprocess,tempfile,sys,os
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from core import ABC, OUT, read_tsv, seqfile, tsv
def call(queries,book):
    with tempfile.TemporaryDirectory() as work:
        w=Path(work)
        seqfile(w/'book',book)
        seqfile(w/'probes',queries)
        r=subprocess.run([D/'project',w/'book',w/'probes',w/'res'],check=True,capture_output=True,env={**os.environ,'OMP_NUM_THREADS':'3'})
        return read_tsv(w/'res'),list(map(int,r.stdout.decode().split()))
def code(s):
    d={}
    return bytes(d.setdefault(c,len(d)) for c in s)
def slow(queries,books):
    keys={};uniq=set()
    index={}
    for b,t in enumerate(books):
        for j in range(len(t)-18):index.setdefault(code(t[j:j+19]),[]).append((b,j,t[j:]))
    for p,s in enumerate(queries):
        alpha=sorted(set(s))
        for sign in [1,-1]:
            q=s[::sign]
            for mask in itertools.product((False,True),repeat=len(alpha)):
                keep=set(itertools.compress(alpha,mask))
                sel=[i for i,x in enumerate(q) if x in keep]
                sub=''.join(q[i] for i in sel)
                for i in range(len(sub)-18):
                    uniq.add((p,sign,tuple(sel[i:i+19])))
                    for b,pos,seg in index.get(code(sub[i:i+19]),[]):
                        arg=(p,sign,sel[i],sel[i+18],b,pos,tuple(sel[i:i+19]))
                        ca,ct=code(sub[i:]),code(seg)
                        length=next((k for k,(a,c) in enumerate(zip(ca,ct)) if a!=c),min(len(ca),len(ct)))
                        known=sum(c in set(seg[:35]) for c in seg[35:min(length,59)])
                        keys[arg]=max(keys.get(arg,(0,0)),(length,known))
    return keys,len(uniq)
def inspect(hit,qs,book):
    p,d,i,end,b,y,length,last,known=map(int,list(hit.values())[:9])
    k=dict(zip(ABC,hit['key']))
    s=qs[p][::d]
    m=book[b][y:y+length];selected=tuple(z for z in range(i,last+1) if k[s[z]]!='.')
    assert ''.join(k[s[z]] for z in selected)==m
    assert len(set(m))==len(set(s[z] for z in selected))
    assert selected[0]==i and selected[18]==end and selected[-1]==last
    assert known==sum(x in m[:35] for x in m[35:59])
    return (p,d,i,end,b,y,selected[:19]),(length,known)
def trial():
    rng=random.Random(4342632)
    books=[''.join(rng.choices('abcde',k=n)) for n in [19,20,45,73,92,101,39,58,59]]+['a'*33,'bca'*14]
    qs=['a'*18,'o'*23,'cth'*17,'chdh'*13,'','d'*63]
    for b in books:
        for j in range(3):
            word=b.translate(str.maketrans('abcde','oykds'))
            if j:word=''.join(c+rng.choice(['i','','t','ti']) for c in word)
            if j==2:word=word[::-1]
            qs.append(word)
    qs.append(''.join(rng.choices('chydkot',k=195)))
    hits,stats=call(qs,books)
    wanted,n=slow(qs,books)
    seen=dict(inspect(h,qs,books) for h in hits)
    assert len(hits)==len(seen) and seen==wanted and stats[2]==n,(len(hits),len(seen),len(wanted),n,stats)
    print('Compared',len(qs),'queries,',len(books),'sources,',n,'distinct seeds,',len(hits),'matches',flush=True)
def controls():
    rng=random.Random(61185)
    source=(D.parent/'corpus/book.txt').read_text().splitlines()
    cases=[];refs=[];queries=[]
    for j in range(60):
        for attempt in range(5000):
            b=rng.choice([i for i,t in enumerate(source) if len(t)>=140])
            t=source[b]
            pos=rng.randrange(len(t)-72);m=t[pos:pos+72]
            if len(set(m))<=15:break
        else:raise RuntimeError('No suitable source interval')
        pool=list(ABC);rng.shuffle(pool)
        key=dict(zip(sorted(set(m)),pool));nulls=pool[len(key):][:min(1+j%6,19-len(key))]
        q=''.join(key[x]+''.join(rng.choices(nulls,k=rng.randrange(1+j%5))) for x in m)
        sign=1 if j%2==0 else -1
        queries.append(q[::sign]);refs.append(m)
        cases.append((j,b,pos,sign,len(key),len(nulls),len(q)))
    # Every planted segment begins at the first cell in the chosen direction.
    hits,stats=call(queries,refs);records=[]
    for h in hits:inspect(h,queries,refs)
    for j,b,pos,d,n,z,sz in cases:
        full=[h for h in hits if int(h['segment'])==int(h['book'])==j and int(h['direction'])==d and int(h['pos'])==0 and int(h['first'])==0 and int(h['length'])>=72]
        assert full
        records.append((j,b,pos,d,n,z,sz,len(full),max(int(h['known']) for h in full)))
    tsv('projection_positive.tsv','case book pos direction alphabet available_nulls glyphs hits known',records)
    print('Positive',len(records),'of',len(cases),'all predictions >=16',sum(row[-1]>=16 for row in records))
if __name__=='__main__':trial();controls()
