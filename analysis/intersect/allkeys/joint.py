from make import *
from concurrent.futures import ThreadPoolExecutor

def parse():
    metadata={int(r['id']):r for r in csv.DictReader(open('masks.tsv'),delimiter='\t')}
    out={}
    for fn in T.glob('*.out'):
        for line in fn.read_text().splitlines():
            w=list(map(int,line.split()))
            r=metadata[w[0]]
            assert int(r['n'])==w[1] and w[0] not in out
            out[w[0]]=(r,w[1:34],w[34],w[35:])
    assert len(out)==len(metadata)
    return out

@lru_cache(None)
def lines(v):return pickle.loads((T/(v+'.pkl')).read_bytes())[0]

def q3(r):return [r['locus'+str(j)] for j in (1,2,3)]

@lru_cache(None)
def dyn(v,q):
    rows=lines(v);pick=holds(rows)
    names=list(q)
    for j in range(7):
        used={fol(x)for x in names}
        avail=set(sum((rows[k]for k in names),[]))
        def score(k):
            w=rows[k]
            return (-sum(x in avail for x in w),-len(avail.intersection(w)),len(w),k)
        names.append(min((k for k in rows if fol(k) not in used),key=score))
    return names

def make_input():
    raw=parse();groups=defaultdict(list);linesout=[]
    for i,(r,ns,depth,witness) in sorted(raw.items()):
        if not ns[3]:continue
        v,cat,d=r['version'],r['collection'],int(r['direction'])
        names=dyn(v,tuple(q3(r)+[r['hold'+str(j)]for j in range(1,4)]))
        linesout.append((i,v,cat,d,*names))
        rows=lines(v);ids={}
        payload=[f'{i} {ns[0]} {ns[3]} {len(names)-3}']
        for k in names:
            w=rows[k][::d]
            payload.append(' '.join(map(str,[len(w)]+[ids.setdefault(x,len(ids))for x in w])))
        groups[cat].append('\n'.join(payload))
    tsv('dynamic.tsv','id version collection direction '+ ' '.join('row'+str(i) for i in range(1,14)),linesout)
    for cat,d in groups.items():(T/(cat+'.dyn')).write_text('\n'.join(d)+'\n')
    return list(groups)

def one(cat):
    with open(T/(cat+'.dyn'),'rb') as f,open(T/(cat+'.keys'),'wb') as o:
        subprocess.run(['tmp/joint',f'tmp/letter.{cat}.bin'],stdin=f,stdout=o,check=True)
    print(cat,flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2)as pool:list(pool.map(one,make_input()))
