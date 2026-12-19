"""Look for alphabet or length partitions using GF(2) constraints."""
from core import *

def columns(rows, abc):
    words = list(zip(*rows))
    for j in (0,-1,1,-2,2,-3):
        for i,col in enumerate(words):
            vals=[w[j] if -len(w)<=j<len(w) else '' for w in col]
            yield f'char({i},{j})', {c:pack(v==c for v in vals) for c in sorted(set(vals))}
        for kind in ('count','contains'):
            vals=[''.join(w[j] for w in row if -len(w)<=j<len(w)) for row in rows]
            yield f'{kind}({j})', {c:pack((v.count(c)%2 if kind=='count' else c in v) for v in vals) for c in abc}
    for i,col in list(enumerate(words))+[('all',[''.join(row) for row in rows])]:
        for kind in ('count','contains'):
            yield f'{kind}word({i})',{c:pack((w.count(c)%2 if kind=='count' else c in w) for w in col) for c in abc}
        for mod in (0,3,5,7,8):
            vals=[len(w) if not mod else len(w)%mod for w in col]
            yield f'len({i},{mod})',{str(c):pack(v==c for v in vals) for c in sorted(set(vals))}
        if len(set(col))<=35:
            yield f'word({i})',{w:pack(v==w for v in col) for w in sorted(set(col))}
    lens = [[len(w) for w in row] for row in rows]
    yield 'length',{str(k):pack(v.count(k)%2 for v in lens) for k in sorted(set(sum(lens,[])))}

def gf_candidates(cols,n,limit=6):
    m0=((1<<(8*n))-1)//255
    target=m0*2
    def syn(b):
        return (b&m0) | ((b^(b>>1))&(m0*2))
    basis={}
    independent={}
    null={}
    cols={'~':m0*255,**cols}
    def reduce_pair(mapping,b,k):
        while b:
            pos=b.bit_length()
            if pos not in mapping: break
            x,y=mapping[pos]
            b^=x
            k^=y
        return b,k
    def evaluate(k):
        x=0
        for i,v in enumerate(cols.values()):
            if (k>>i)&1: x^=v
        return x
    for i,v in enumerate(cols.values()):
        b,k=reduce_pair(basis,syn(v),1<<i)
        if b:
            basis[b.bit_length()]=(b,k)
        else:
            bb,kk=reduce_pair(null,evaluate(k),k)
            if bb: null[bb.bit_length()]=(bb,kk)
            if len(null)>limit: return
    b,k=reduce_pair(basis,target,0)
    if b: return
    ks=[k]
    for _,extra in null.values():
        ks += [x^extra for x in ks]
    for k in ks:
        b=evaluate(k)
        if check(b,n):
            yield decode(b,n),[c for i,c in enumerate(cols) if (k>>i)&1]

def analyze_partitions(num):
    rows = load(num)
    hits = defaultdict(list)
    for name,cols in columns(rows,gram(rows)):
        for msg,solution in gf_candidates(cols,TRAIN):
            hits[msg].append((name,solution))
    print(num,repr(dict(hits))[:400],flush=True)
    return dict(hits)

if __name__=='__main__':
    data={num:analyze_partitions(num) for num in (sys.argv[1:] or IDS)}
    (BASE / 'partitions.json').write_text(json.dumps(data,indent=2))
