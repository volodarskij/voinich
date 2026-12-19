"""Enumerate commutative spelling edits and check coverage across T leaves."""
import csv, re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
G=HERE.parents[1]/'lingraph/out'
DATA=HERE.parents[1]/'experts/data'
ED=('ZL','IT')
REPS=19999

def read(path):
    with path.open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))

def save(name,rows,keys=None):
    with (HERE/(name+'.tsv')).open('w',encoding='utf8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=keys or list(rows[0]),delimiter='\t',lineterminator='\n')
        out.writeheader();out.writerows(rows)

def edit(w,changes):
    t=['']*(2*len(w)+1)
    t[1::2]=w
    for pos,c in changes:t[pos]=c
    return ''.join(t)

def kind(w,change):
    pos,c=change
    return w[pos//2]+'/'+c if pos%2 else '+'+c

def lexicon(words):
    words=set(words)
    chars=sorted(set(''.join(words)))
    pairs={}
    motifs={}
    for w in sorted(words):
        possible=[]
        for i in range(2*len(w)+1):
            for c in chars:
                if i%2 and w[i//2]>=c:continue
                q=edit(w,[(i,c)])
                if q not in words:continue
                possible.append((i,c))
                pairs[tuple(sorted((w,q)))]=kind(w,(i,c))
        for dim in [2,3]:
            for changes in combinations(possible,dim):
                if len({x for x,c in changes})!=dim:continue
                values=[edit(w,[ch for i,ch in enumerate(changes) if mask>>i&1]) for mask in range(2**dim)]
                if len(set(values))!=len(values) or not set(values)<=words:continue
                sides=sorted({tuple(sorted((v,values[j^(1<<i)]))) for i in range(dim) for j,v in enumerate(values)})
                k=tuple(sides)
                if k not in motifs:
                    t=['']*(len(w)*2+1);t[1::2]=w
                    for i,c in changes:t[i]='['+(t[i] or '∅')+'/'+c+']'
                    motifs[k]=dict(dimension=dim,template=''.join(t),edits=' '.join(kind(w,ch) for ch in changes),words=' '.join(values))
    return pairs,motifs

def leaf(addr):return re.match(r'^f\d+',addr)[0]

def get_test(ed):
    marks={}
    for r in read(DATA/(ed+'_test_gold.tsv')):
        for i,w in enumerate(r['words'].split()):
            addr=r['id']+':'+str(i+1)
            assert addr not in marks
            marks[addr]=(w,',' in r['cuts'][max(0,i-1):i+1])
    return marks

def addresses(words):
    zd,it=map(get_test,ED)
    common={k:(x,b or it[k][1]) for k,(x,b) in zd.items() if k in it and it[k][0]==x}
    maps={}
    for scope,entries in [('ZL',zd),('IT',it),('both',common)]:
        occ={w:defaultdict(list) for w in words}
        for k,(w,uncertain) in entries.items():
            if w in occ:occ[w][leaf(k)].append(k+('?' if uncertain else ''))
        maps[scope]=occ
    return maps

def assign(pool):
    """Match all words to distinct folios or return an empty list."""
    take={}
    def augment(i,seen):
        for f in pool[i]:
            if f in seen:continue
            seen.add(f)
            if f not in take or augment(take[f],seen):
                take[f]=i
                return True
        return False
    if not all(augment(i,set()) for i in range(len(pool))):return []
    return [f for f,i in sorted(take.items(),key=lambda x:x[1])]

def hall(x):
    count=np.asarray([i.bit_count() for i in range(4096)])
    ok=np.ones(x.shape[:-1],dtype=bool)
    for n in range(1,5):
        for p in combinations(range(4),n):
            ok &= count[np.bitwise_or.reduce(x[...,list(p)],axis=-1)]>=n
    return ok

def shuffle(values,keys,seed):
    rng=np.random.default_rng(seed)
    y=np.tile(values,(REPS,1))
    groups=defaultdict(list)
    for i,k in enumerate(keys):groups[k].append(i)
    for ids in groups.values():
        y[:,ids]=rng.permuted(y[:,ids],axis=1)
    return y

def summary(test,obs,sim,n,seed):
    lo,hi=np.quantile(sim,[.025,.975])
    return dict(test=test,n=n,actual=obs,expected=sim.mean(),lo=lo,hi=hi,
                p=(1+np.sum(sim>=obs))/(1+len(sim)),draws=len(sim),seed=seed)

def run():
    nodes=read(G/'nodes.tsv')
    words=[r['label'] for r in nodes]
    freqs=[Counter(w for r in read(DATA/(e+'_train_gold.tsv')) for w in r['words'].split()[1:-1]) for e in ED]
    freq=freqs[0]&freqs[1]
    assert words==sorted(w for w,n in freq.items() if n>=12 and len(w)>=2)
    pairs,motifs=lexicon(words)
    es=list(pairs);emap={k:i for i,k in enumerate(es)}
    net={tuple(sorted((r['source'],r['target']))) for r in read(G/'similar.tsv')}
    assert len(net)==213 and len(es)==297
    present=np.array([k in net for k in es])
    maps=addresses(words)
    rows=[];att=[];sq=[];full=[]
    for i,(sides,m) in enumerate(motifs.items(),1):
        vv=m['words'].split()
        active=[e for e in sides if e in net]
        record=dict(id=i,**m,total=len(sides),active=len(active),complete=int(len(active)==len(sides)),
                    missing=' '.join('/'.join(e) for e in sides if e not in net))
        if m['dimension']==2:
            sq.append([emap[e] for e in sides])
            if record['complete']:full.append([words.index(w) for w in vv])
        for scope,source in maps.items():
            places=[source[w] for w in vv]
            match=assign(places)
            same=set.intersection(*(set(p) for p in places))
            record[scope+'_present']=sum(bool(p) for p in places)
            record[scope+'_distinct']=int(bool(match))
            if scope=='both':record['shared_leaves']=' '.join(sorted(same))
            record[scope+'_proof']=' '.join(p[f][0] for p,f in zip(places,match))
            for w,p in zip(vv,places):
                att.append(dict(id=i,scope=scope,word=w,leaves=len(p),addresses=' '.join(a for x in p.values() for a in x)))
        rows.append(record)
    save('motifs',rows);save('addresses',att)
    mask=np.array(sq)
    tally=shuffle(present,list(pairs.values()),8132)[:,mask].all(2).sum(1)
    a=summary('four_sides',len(full),tally,len(sq),8132)
    cl=maps['both']
    leaves=sorted({f for p in cl.values() for f in p})
    assert len(leaves)==12
    raw=np.array([sum(1<<leaves.index(f) for f in cl[w]) for w in words],dtype=np.uint16)
    keys=[(int(len(w)>4)+int(len(w)>5),int(freq[w]>=20)+int(freq[w]>=40)) for w in words]
    val=np.array(full,dtype=int).reshape(-1,4)
    seen=int(hall(raw[val]).sum())
    assert seen==sum(t['both_distinct'] for t in rows if t['dimension']==2 and t['complete'])
    b=summary('four_leaves',seen,hall(shuffle(raw,keys,8133)[:,val]).sum(1),len(full),8133)
    p,q=sorted([a,b],key=lambda x:x['p'])
    p['holm']=min(1,2*p['p'])
    q['holm']=max(p['holm'],q['p'])
    save('scores',[a,b])
    for d in [2,3]:
        r=[t for t in rows if t['dimension']==d]
        print(d,len(r),sum(t['complete'] for t in r))
    print(a,b)

if __name__=='__main__':run()
