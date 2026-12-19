"""One arbitrary visible mark per word, shared injective key. Second study."""
from bank import *
from paths import real
from collections import Counter
import itertools,random,subprocess,os
ABC='abcdefghijklmnopqrstuvwxyzABCDEF'
UNSEEN=2**32-1
EXE=os.environ.get('ANY_EXE',str(D/'anyword'))
def mask(w):
    if w=='|':return UNSEEN
    glyphs=set(w)
    for pat,glyph in zip(['cth','ckh','cph','cfh','ch','sh'],'ABCDEF'):
        if pat in w:glyphs.add(glyph)
    return sum(1<<ABC.index(x) for x in glyphs)
def orders(lines):
    rows=[[mask(w) for w in line] for line in lines]
    whole=list(itertools.chain.from_iterable(rows))
    yield 'plain',whole
    for side in [0,1]:
        out=[]
        for row in rows:
            a=row[::-1] if side else row
            out.extend(a[-1-j//2] if j%2 else a[j//2] for j in range(len(a)))
        yield 'inward'+str(side),out
    yield 'snake',list(itertools.chain.from_iterable(row[::-1] if i%2 else row for i,row in enumerate(rows)))
    yield 'columns',[x for col in itertools.zip_longest(*rows) for x in col if x is not None]
    for j in (0,1): yield 'skip'+str(j),whole[j::2]
def allrows(probes):
    data=[]
    for page,lines in probes:
        for name,words in orders(lines):
            if len(words)>=59:
                data.append((page,name+'+',words));data.append((page,name+'-',words[::-1]))
    return data
def solve(data,bank):
    names=list(bank)
    body=[str(len(data))]+[str(len(w))+' '+' '.join(map(str,w)) for _,_,w in data]+list(bank.values())
    proc=subprocess.run([EXE],input='\n'.join(body)+'\n',text=True,capture_output=True,check=True)
    results=[]
    for row in proc.stdout.splitlines():
        a,b,c,d,k=row.split()
        page,order,q=data[int(a)];b=int(b);src=names[int(c)];d=int(d);t=bank[src]
        covered=k.replace('.','')
        assert len(set(covered))==len(covered)
        inverse={x:i for i,x in enumerate(k) if x!='.'}
        def good(pos):
            ch=t[d+pos]
            return ch in inverse and bool(q[b+pos]&(1<<inverse[ch]))
        assert all(good(i) for i in range(59))
        following=[good(i) for i in range(59,min(83,len(t)-d,len(q)-b)) if t[d+i] in inverse and q[b+i]!=UNSEEN]
        results.append((page,order,b,src,d,k,sum(following),len(following)))
    return results

def brute(q,t):
    # Independent exhaustive enumeration of all allowed local keys, no matching solver.
    if q.count(UNSEEN)>5:return False
    options={}
    for x,w in zip(t,q):
        options[x]=options.get(x,UNSEEN)&w
        if not options[x]:return False
    def recur(ls,used):
        if not ls:return True
        rest=ls[0]&~used
        while rest:
            bit=rest&-rest
            if recur(ls[1:],used|bit):return True
            rest-=bit
        return False
    return recur(sorted(options.values(),key=int.bit_count),0)
def verify():
    rng=random.Random(620244)
    lib={str(j):''.join(rng.choices('abcdefg',k=i)) for j,i in enumerate([58,59,68,81,92,102])}
    seq=[]
    for i in range(60):
        name=str(i%4+2)
        q=[(1<<('abcdefg'.index(x) if i%4!=3 else 'abcdefg'.index(x)%5))|(1<<rng.randrange(7)) for x in lib[name]]
        if i%3==0:q[rng.randrange(len(q))]=1
        for j in range(i%9):q[rng.randrange(len(q))]=UNSEEN
        seq.append((str(i),'plain',q))
    fast=sorted(r[:5] for r in solve(seq,lib))
    expected=sorted((p,order,i,s,j) for p,order,q in seq for i in range(len(q)-58) for s,t in lib.items()
                    for j in range(len(t)-58) if brute(q[i:i+59],t[j:j+59]))
    assert fast==expected,(len(fast),len(expected))
    print('Exact matches verified',len(fast),flush=True)

def go(mode):
    if mode=='trial':
        seq=allrows((r['id'],r['lines']) for r in json.loads((D/'trial/blind.json').read_text()))
    else:
        seq=allrows((k,lines) for k,lines,wide in real('IT' if mode=='IT' else 'ZL',mode=='shuffle') if not wide)
    lib=sources();stats=Counter()
    for page,label,w in seq:
        stats[label]+=sum(w[i:i+59].count(UNSEEN)<=5 for i in range(len(w)-58))
    write('any_'+mode+'_coverage.tsv',sorted(stats.items()),'order windows59')
    print(mode,'paths',len(seq),'eligible',sum(stats.values()),'targets',sum(max(0,len(t)-58) for t in lib.values()),flush=True)
    hits=solve(seq,lib)
    write('any_'+mode+'.tsv',hits,'page order pos source start alphabet after_hits after_n')
    print(mode,'hits',len(hits),flush=True)
    if mode=='trial':
        truth=json.loads((D/'trial/truth.json').read_text())
        ok=sum(any(r[0]==x['id'] and r[2]==0 and r[3]==x['source'] and r[4]==x['start'] for r in hits) for x in truth)
        neg={x['id'] for x in truth if not x['source']}
        print('after disclosure',ok,'false positives',len({r[0] for r in hits}&neg))
if __name__=='__main__':
    for action in sys.argv[1:]:
        if action=='verify':verify()
        else:go(action)
