"""Generate the candidate Latin tables, the controls and the test matrices."""
import csv, sys, json, re, hashlib, random
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
B=Path(__file__).resolve().parent
S=B.parents[1]/'sixprobe'
sys.path.insert(0,str(S))
from grid import load,check,LEX
from blocks import split
def combos(words):
    rev=defaultdict(set)
    for p,sufs in split(words).items():
        if len(sufs)>=5:
            for s in sufs: rev[s].add(p)
    items=sorted((s,v) for s,v in rev.items() if len(v)>=14)
    def walk(t,stems,opts):
        if len(t)==5:
            pool=sorted(stems,key=lambda p:(-sum(words[p+s] for s in t),p))[:14]
            forms=[p+s for p in pool for s in t]
            if len(set(forms))==70:
                yield pool,t,[words[w] for w in forms]
            return
        for i,(s,v) in enumerate(opts):
            if len(opts)-i<5-len(t):break
            shared=stems&v if stems else v
            if len(shared)<14:continue
            nxt=[(x,z) for x,z in opts[i+1:] if len(z&shared)>=14] if len(t)<4 else []
            yield from walk((*t,s),shared,nxt)
    yield from walk((),None,items)
def open_data():
    rows=list(csv.DictReader((S/'five.tsv').open(),delimiter='\t'))
    suf=list(rows[0])[1:-1]
    stems=[r['start'] for r in rows]
    obs=np.array([[int(r[s]) for s in suf] for r in rows])
    fol=lambda a:re.match('f[0-9]+',a)[0]
    parts=json.loads((LEX / check.P).read_text())
    skip={fol(addr) for group in parts for par in group for addr in par}
    samples={'open56':obs}
    for v in ['ZL','IT']:
        c=Counter(w for row in check.c.iv.read(v) if row.kind.startswith('P') and fol(row.p) not in skip for w in row.words)
        samples[v]=np.array([[c[p+s] for s in suf] for p in stems])
    return stems,suf,samples
def save(f,name,t):
    f.write(name+' '+' '.join(str(int(x)) for x in t.flat)+'\n')
def prepare(folder):
    bank,_=load()
    lat=Counter(w for b in bank.values() for w in b)
    rng=np.random.default_rng(62581)
    with (folder/'library').open('w') as f,(folder/'names').open('w') as labels:
        n=0
        for p,s,vals in combos(lat):
            labels.write(' '.join((*p,*s))+'\n')
            f.write(' '.join(map(str,vals))+'\n')
            n+=1
    print('Latin templates',n,flush=True)
    raw=np.loadtxt(folder/'library',dtype=np.int32).reshape(n,14,5)
    lab=(folder/'names').read_text().splitlines()
    with (folder/'controls').open('w') as f,(folder/'truth').open('w') as g:
        for i,ix in enumerate(rng.choice(n,16,replace=False)):
            a=rng.permutation(14)
            b=rng.permutation(5)
            t=raw[ix][a,:][:,b]
            save(f,'exact'+str(i),t)
            draw=1+rng.multinomial(1636,t.ravel()/t.sum()).reshape(14,5)
            save(f,'noisy'+str(i),draw)
            g.write(' '.join(map(str,[ix,*a,*b]))+'\n')
    p,s,obs=open_data()
    t=obs['open56']
    rr,cc=np.indices(t.shape).reshape(2,-1)
    r=np.repeat(rr,t.ravel()-1)
    c=np.repeat(cc,t.ravel()-1)
    with (folder/'tests').open('w') as f:
        save(f,'ms',t)
        for i in range(199):
            m=1+np.bincount(r*5+rng.permutation(c),minlength=70).reshape(14,5)
            assert all(m.sum(axis=0)==t.sum(axis=0)) and all(m.sum(axis=1)==t.sum(axis=1))
            save(f,'perm'+str(i),m)
    print('library checksum',hashlib.sha256((folder/'library').read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':prepare(Path(sys.argv[1]))
