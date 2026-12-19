"""Cross-folio candidate generation. Work inside this folder only. Python 3.10+."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import combinations
from bisect import bisect_right
from time import perf_counter
import re,csv,subprocess,pickle,os
import numpy as np
D=Path(__file__).resolve().parent
A=D.parents[1]
sys.path.insert(0,str(A/'sha_meaning'))
from reading import bank,read
T=D/'tmp'
T.mkdir(exist_ok=True)
os.chdir(D)

def tsv(fn,fields,rows):
    with open(fn,'w',encoding='utf8',newline='') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n');out.writerow(fields.split());out.writerows(rows)

def sources():
    yield from bank(True)
    for name in 'english french german spanish finnish portuguese polish swedish'.split():
        s=(A.parent/'data/ref'/f'{name}.txt').read_text(encoding='utf8')
        s=s.split('*** START OF THE PROJECT GUTENBERG',1)[1].split('\n',1)[1].split('*** END OF THE PROJECT GUTENBERG')[0]
        yield name,name,re.findall(r'[^\W\d_]+',s.lower())

def prep():
    cats=defaultdict(list)
    meta=[]
    for cat,name,ws in sources():
        cats[cat].append((name,ws))
        meta.append((cat,name,len(ws),ws.count('#'),sha256(' '.join(ws).encode()).hexdigest()))
    tsv('sources.tsv','collection source n_slots breaks sha256',meta)
    for unit in ('word','letter'):
        for cat,books in cats.items():
            ids={'#':0};starts=[];raw=[]
            for name,words in books:
                seq=words if unit=='word' else ''.join(words)
                starts.append((len(raw),name))
                raw.extend(ids.setdefault(x,len(ids))for x in seq)
                raw.append(0)
            np.array(raw,dtype='i4').tofile(T/f'{unit}.{cat}.bin')
            (T/f'{unit}.{cat}.idx').write_bytes(pickle.dumps((starts,list(ids))))
    return list(cats)

def fol(k):return re.match(r'f\d+',k)[0]
def repeats(w):return len(w)-len(set(w))
def constraints(rows,q):return repeats(sum((rows[n] for n in q),[]))

def triangles(lines):
    seeds={k:set(w)for k,w in lines.items() if repeats(w)>=1}
    f={k:fol(k)for k in seeds}
    edges={k:set()for k in seeds}
    for a,b in combinations(sorted(seeds),2):
        if f[a]!=f[b] and len(seeds[a]&seeds[b])>=3:
            edges[a].add(b)
    return [(a,b,c)for a in sorted(edges)for b in sorted(edges[a]) for c in sorted(edges[a]&edges[b])]

def prepare_queries(version):
    lines={k:w for k,(t,w)in read(version).items()if t.startswith('P')and len(w)>=6 and all(w)}
    tri=triangles(lines)
    letter=[q for q in tri if constraints(lines,q)>=16 or min(repeats(lines[n])for n in q)>=2]
    print('queries',version,len(lines),len(tri),len(letter),flush=True)
    (T/f'{version}.pkl').write_bytes(pickle.dumps((lines,tri,letter)))
    return lines,tri,letter

def query(rows,qs):
    names=sorted({n for q in qs for n in q})
    ix={k:j for j,k in enumerate(names)};ids={}
    data=[str(len(names))+' '+str(len(qs))]
    for n in names:data.append(' '.join(map(str,[len(rows[n])]+[ids.setdefault(w,len(ids)) for w in rows[n]])))
    for q in qs:data.append(' '.join(str(ix[n]) for n in q))
    return '\n'.join(data)+'\n'

def engine(unit,cat,direction,Q,cap=2000,nperm=0):
    return subprocess.check_output(['./engine',str(T/f'{unit}.{cat}.bin'),str(direction),'120526',str(cap),str(nperm)],input=Q,text=True)

def run(version,cats,perm=0,threshold=(0,0)):
    rows,tri,lt=pickle.loads((T/f'{version}.pkl').read_bytes())
    for unit,queries,limit in zip(('letter','word'),(lt,tri),threshold):
        qs=[q for q in queries if constraints(rows,q)>=limit]
        data=query(rows,qs)
        for cat in cats:
            t=perf_counter();count=0;plus=0;largest=0
            for d in (1,-1):
                content=engine(unit,cat,d,data,cap=0 if perm else 5000,nperm=perm)
                (T/f'{version}.{unit}.{cat}.{d}.{perm}').write_text(content)
                for line in content.splitlines():
                    rep,id,_,_,_,_,_,_,hits=map(int,line.split(maxsplit=9)[:9])
                    if not rep and hits:
                        count+=hits;plus+=1;largest=max(largest,constraints(rows,qs[id]))
            print(version,unit,cat,perm,plus,count,largest,round(perf_counter()-t,3),flush=True)
if __name__=='__main__':
    cats=prep()
    for v in sys.argv[1:] or ['ZL','IT','ZL+']:
        prepare_queries(v)
        run(v,cats)
