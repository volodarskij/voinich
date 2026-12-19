"""Run python3 study.py. Requires NumPy, Python >=3.9 and g++."""
from pathlib import Path
from collections import defaultdict, Counter
import hashlib, json, re, ctypes as ct, subprocess, tempfile, random
import numpy as np
HERE=Path(__file__).resolve().parent
ZL=HERE/'../../../data/ZL3b-n.txt'
IT=HERE/'../../stage27/IT2a-n.txt'
SEED=290003
def load(path,alt=False):
    rows=defaultdict(list)
    c=Counter()
    raw=path.read_bytes()
    for line in raw.decode().splitlines():
        head=re.match(r'<([^>.,]+)>\s+<!',line)
        if head:
            panel=head[1]
            meta=dict(re.findall(r'\$(\w)=(\S)',line))
            q=meta['Q']
            continue
        m=re.match(r'<([^>.,]+)\.[^,>]+,[@+*]P0>\s+(.*)',line)
        if not m:continue
        assert m[1]==panel
        if q=='A':
            c['excluded_A_lines']+=1
            continue
        c['P0_lines']+=1
        s=re.sub(r'<![^>]*>|<[%$]>','',m[2])
        s=s.replace('<->','.|.')
        if alt:
            s=re.sub(r'\[([^:\]]*):[^\]]*\]',r'\1',s).replace(',','.')
        tmp=[]
        for token in s.split('.')+['|']:
            if re.fullmatch(r'[a-z]+',token):
                tmp.append(token)
                c['readable_tokens']+=1
            else:
                if token!='|': c['excluded_fragments']+=1
                if len(tmp)>=3:
                    rows[(q,panel)].append(tuple(tmp))
                    c['runs']+=1
                    c['used_tokens']+=len(tmp)
                tmp=[]
    return rows,dict(c,panels=len(rows),sha256=hashlib.sha256(raw).hexdigest())
def symbols(w):return tuple(re.findall(r'c[ktpf]h|ch|sh|.',w))
def table(words):
    # One-step neighbourhood via substitutions with a mask and deletion lookup.
    ids={w:i for i,w in enumerate(words)}
    d=np.full((len(words),len(words)),2,dtype='uint8')
    np.fill_diagonal(d,0)
    buckets=defaultdict(list)
    for i,w in enumerate(words):
        for j in range(len(w)):
            short=w[:j]+w[j+1:]
            if short in ids:
                d[ids[short],i]=d[i,ids[short]]=1
            key=(j,short)
            for k in buckets[key]:
                d[i,k]=d[k,i]=3 if 0<j<len(w)-1 else 1
            buckets[key].append(i)
    return d
def build():
    with tempfile.TemporaryDirectory() as tmp:
        lib=tmp+'/relink.so'
        subprocess.run(['g++','-std=c++17','-O3','-shared','-fPIC',str(HERE/'relink.cpp'),'-o',lib],check=True)
        f=ct.CDLL(lib).evaluate
        f.restype=ct.c_longlong
        f.argtypes=[ct.c_int]*2+[ct.c_void_p]*6+[ct.c_int]*3+[ct.c_void_p]
        return f
def run(rows,draws,seed):
    out=defaultdict(lambda:np.zeros((2,draws+1,10),dtype=np.int64))
    rng=random.Random(seed)
    for (q,panel),blocks in rows.items():
        flat=[w for run in blocks for w in run]
        ids={w:i for i,w in enumerate(sorted(set(flat)))}
        words=list(map(symbols,ids))
        letters={v:i for i,v in enumerate(sorted({a for w in words for a in w}))}
        arrays=[np.array(x,'int32') for x in (
            [ids[w] for w in flat],[letters[w[0]] for w in words],
            [letters[w[-1]] for w in words],list(map(len,words)))]
        spans=np.array([len(run) for run in blocks for _ in run],'int32')
        arrays.extend([table(words),spans])
        for mode in (0,1):
            status=evaluate(len(flat),len(words),*[a.ctypes.data for a in arrays], mode,draws,
                            rng.randrange(1<<30),out[q][mode].ctypes.data)
            assert status>=0,(q,panel)
    return out
def stat(x,k=1):
    n=x[:,0]+(x[:,3] if k==3 else 0) if k!=5 else x[:,4]
    if k>=7:n=x[:,6]+(x[:,9] if k==9 else 0)
    r=x[:,k]/np.maximum(1,n)
    v=r[1:]
    return dict(n=int(n[0]),hits=int(x[0,k]),rate=float(r[0]),null=float(v.mean()),delta=float(r[0]-v.mean()),
                p=float((1+np.sum(v>=r[0]))/len(r)),
                null95=np.quantile(v,[.025,.975]).tolist())
def summarize(out):
    allx=sum(out.values())
    largest=sorted(out,key=lambda q:-out[q][0,0,0])[:2]
    other=sum(x for q,x in out.items() if q not in largest)
    result=dict(largest=largest)
    for m,name in enumerate('MS'):
        parts={q:stat(x[m]) for q,x in out.items()}
        relevant=[s['delta'] for s in parts.values() if s['n']>=100]
        result[name]=dict(overall=stat(allx[m]),interior_substitutions=stat(allx[m],2),
                          exact=stat(allx[m],3),unrestricted=stat(allx[m],5),
                          adjacent=stat(allx[m],7),adjacent_internal=stat(allx[m],8),
                          adjacent_exact=stat(allx[m],9),adjacent_small=stat(other[m],7),
                          adjacent_by_quire={q:stat(x[m],7) for q,x in out.items()},
                          small=stat(other[m]),positive=sum(v>0 for v in relevant),
                          eligible=len(relevant),by_quire=parts)
    return result
def save(fname,data):
    (HERE/fname).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':
    evaluate=build()
    for i,(name,path,alt) in enumerate([('ZL',ZL,False),('IT',IT,False),('ZL_alt',ZL,True)]):
        rows,ledger=load(path,alt)
        print(name,ledger,flush=True)
        result=summarize(run(rows,1999,SEED+i))
        save(name+'.json',dict(ledger=ledger,draws=1999,seed=SEED+i,**result))
        for null in 'MS':
            d=result[null]
            print(name,null,d['overall'],d['positive'],d['eligible'],d['small'],flush=True)
