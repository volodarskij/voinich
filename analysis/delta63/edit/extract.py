"""Parameterized substring match across paths made of word edits and repeated slots."""
from pathlib import Path
import tempfile,sys,subprocess,re,hashlib,struct,array,bisect,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *
import paths63 as path
from paths import compact
B=Path(__file__).resolve().parent
def encoding(seq):
    index={None:0}
    out=array.array('H',(index.setdefault(x,len(index)) for x in seq))
    if sys.byteorder!='little':raise RuntimeError('Expected little endian')
    return out
def try_find(books,search,filename=None):
    offsets=[];p=0
    for target in books.values():offsets.append(p);p+=len(target)+1
    names=list(books)
    count=defaultdict(lambda:[0,0]);rulecount=defaultdict(lambda:[0,0])
    ids=[];results=[]
    with tempfile.TemporaryDirectory() as work,tempfile.TemporaryFile() as output:
        if filename is None:
            filename=Path(work)/'index.txt'
            seqfile(filename,books.values())
        proc=subprocess.Popen([B/'stream',filename],stdin=subprocess.PIPE,stdout=output,bufsize=1<<20)
        for label,streams in search:
            seen=set()
            for rule,data in streams:
                if len(data)<25:continue
                if None not in data:cnt=len(data)-24
                else:cnt=sum(max(0,len(list(g))-24) for b,g in itertools.groupby(data,lambda t:t!=None) if b)
                if cnt==0:continue
                for direction in ('+','-'):
                    probe=data if direction=='+' else data[::-1]
                    x=encoding(probe).tobytes()
                    if x in seen:continue
                    seen.add(x)
                    ids.append((label,rule,direction))
                    proc.stdin.write(struct.pack('<I',len(probe)))
                    proc.stdin.write(x)
                    stat=count[label];stat[0]+=1;stat[1]+=cnt
                    stat=rulecount[rule];stat[0]+=1;stat[1]+=cnt
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('matcher failed')
        output.seek(0)
        for line in output:
            i,j,y,n,m=map(int,line.split())
            b=bisect.bisect_right(offsets,y)-1
            results.append((*ids[i],j,names[b],y-offsets[b],n,m))
    return results,count,rulecount
def pagepaths(rows,long):
    for method,seq in path.make_paths(rows):
        channels=path.streams(seq)
        for key,data in channels.items():
            rule=method+'.'+key
            if key in ('oneNew','oneOld','onePair','onePos','oneKind','small','before','posSmall','opSmall','pairSmall','put','take','replace','replaced'):
                if data:
                    long[rule].extend(x for x in data if x!=None)
            if len(data)>=25:yield rule,data
def probes(sample):
    broad=defaultdict(lambda:defaultdict(list));allbook=defaultdict(list);start=time.monotonic()
    for i,(page,(quire,rows)) in enumerate(sample.items()):
        yield page,pagepaths(rows,broad[quire])
        if (i+1)%25==0:print(page,i+1,'after',round(time.monotonic()-start,1),flush=True)
    for q,rules in broad.items():
        for key,seq in rules.items():allbook[key].extend(seq)
        yield 'quire.'+q,rules.items()
    yield 'all',allbook.items()
def copies(v):
    pageset=pages('ZL' if v=='mix' else v,1 if v=='mix' else 0)
    return {p:(lines[0][0].q,[r[1] for r in lines]) for p,lines in pageset.items()}
def controls(lib):
    rng=random.Random(6317423);sample={};truth={}
    for j in range(24):
        for _ in range(500):
            k=rng.choice(list(lib));s=lib[k]
            if len(s)<80:continue
            i=rng.randrange(len(s)-71);target=s[i:i+72]
            if len(set(target))<=17:break
        else:raise ValueError
        same=j<12
        if not same:target=''.join(rng.sample(target,len(target)))
        abc=list(ABC);rng.shuffle(abc)
        key=dict(zip(sorted(set(target)),abc))
        first=[];second=[]
        for c in target:
            new=key[c]
            prev=''.join(rng.choices(ABC,k=rng.randint(3,8)))
            if j%3==0:
                x=rng.randint(0,len(prev));other=prev[:x]+new+prev[x:]
            else:
                x=rng.randrange(len(prev))
                prev=prev[:x]+rng.choice(ABC.replace(new,''))+prev[x+1:]
                other=prev[:x]+new+prev[x+1:]
            first.append(prev);second.append(other)
        if j%3==2:
            lines=[a[t:t+9] for t in range(0,len(first),9) for a in (first,second)]
        else:
            text=list(itertools.chain(*zip(first,second)));lines=[text[t:t+12] for t in range(0,len(text),12)]
        if (j//3)%2:lines=[l[::-1] for l in lines[::-1]]
        name=f'check{j:02d}';sample[name]=('C',lines)
        truth[name]=(k if same else None,i,j%3,(j//3)%2)
    return sample,truth
def stats(v,res):
    hits,counts,byrule=res
    tsv(B/(v+'_hits.tsv'),'page rule dir offset book start length known',hits)
    for kind,d in [('counts',counts),('paths',byrule)]:
        tsv(B/(v+'_'+kind+'.tsv'),'label paths windows25',[(k,*t) for k,t in sorted(d.items())])
    ans=(v,sum(x[0] for x in counts.values()),sum(x[1] for x in counts.values()),len(hits),max((r[-2] for r in hits),default=0),sum(h[-2]>=35 for h in hits),sum(h[-2]>=59 and h[-1]>=16 for h in hits))
    print(ans,flush=True)
    tsv(B/(v+'_summary.tsv'),'edition paths windows25 pairs25 max pairs35 pairs59',[ans])
def go(v):
    lib={r['source']:t for r,t in zip(read_tsv(OUT/'catalog.tsv'),(ROOT/'corpus/book.txt').read_text().splitlines())}
    if v=='check':sample,truth=controls(lib)
    else:sample=copies(v)
    res=try_find(lib,probes(sample),ROOT/'corpus/book.txt')
    stats(v,res)
    if v=='check':
        hits=res[0];summary=[]
        for page,(src,idx,method,mirror) in truth.items():
            guesses=[h for h in hits if h[0]==page and h[3]==0 and h[-2]>=59 and h[-1]>=16]
            found=[h for h in hits if h[0]==page and h[3]==0]
            best=max(guesses or found,key=lambda h:h[-2],default=None)
            full=bool(best and best[4]==src and best[5]==idx and best[-2]>=72) if src else (not guesses)
            success=(guesses and best and best[4]==src and best[5]==idx and best[-2]>=72) if src else (not guesses)
            summary.append((page,src,idx,method,mirror,*(best[1:] if best else ['']*7),int(full),int(bool(success))))
        tsv(B/'controls.tsv','name planted pos method mirror rule dir start read position length forecast recovered ok',summary)
        print('controls',sum(r[-1] for r in summary),len(summary),flush=True)
        assert all(r[-2] for r in summary)
def test():
    rng=random.Random(117)
    books={str(i):''.join(rng.choices('abcdefg',k=i)) for i in [3,20,24,25,26,52,55,61,83]}
    queries=[]
    for i in range(80):
        q=list(rng.choice(list(books.values())[3:]))
        m={k:rng.randrange(1<<21) for k in 'abcdefg'}
        q=[m[c] for c in q]
        if i%2:q[rng.randrange(len(q))]=None
        queries.append((str(i),q))
    seen=try_find(books,[('probe',queries)])[0]
    idx=defaultdict(list)
    for k,t in books.items():
        for i in range(len(t)-24):
            idx[encoding(t[i:i+25]).tobytes()].append((k,i))
    brute=[];signatures=set()
    for label,q in queries:
        if len(q)<25:continue
        for sign,d in [('+',1),('-',-1)]:
            seq=q[::d]
            sig=encoding(seq).tobytes()
            if sig in signatures:continue
            signatures.add(sig)
            for i in range(len(seq)-24):
                if None in seq[i:i+25]:continue
                for k,off in idx[encoding(seq[i:i+25]).tobytes()]:
                    s=seq[i:];a={};b={};n=0
                    for x,y in zip(s,books[k][off:]):
                        if x==None or a.setdefault(x,y)!=y or b.setdefault(y,x)!=x:break
                        n+=1
                    brute.append(('probe',label,sign,i,k,off,n,sum(c in s[:35] for c in s[35:min(n,59)])))
    assert sorted(seen)==sorted(brute),(len(seen),len(brute))
    print('Independent comparison of',len(brute),'hits ok',flush=True)
if __name__=='__main__':
    for action in sys.argv[1:]:
        if action=='test':test()
        else:go(action)
