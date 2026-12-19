"""Association of decoded continuations with attested Latin letter strings."""
from after import paired
from core import *
import numpy as np
import gzip,hashlib
def corpus():
    ref=B.parent/'delta63'
    if not (ref/'corpus/book.txt').is_file():
        with gzip.open(B/'latin_refs.tsv.gz','rt') as f:yield from (line.strip().split('\t') for line in f)
        return
    cat=read(ref/'out/catalog.tsv')
    lines=(ref/'corpus/book.txt').read_text().splitlines()
    assert len(cat)==len(lines)
    for r,s in zip(cat,lines):
        name=r['source']
        if not name.startswith('west.') or name.startswith('west.Dante'):continue
        assert hashlib.sha256(s.encode()).hexdigest()==r['sha256']
        group='pliny' if name.startswith('west.pliny') else 'macer' if name.startswith('west.macer') else 'base'
        s=s.replace('v','u').replace('j','i')
        yield group,name,s
def cut(s,abc):
    return re.sub('[^'+abc+']+','?',s)
def parts(a,abc,w):
    k=len(abc)+1
    d=bytes.maketrans(abc.encode(),bytes(range(1,k)))
    v=np.frombuffer(a.encode().translate(d),dtype='u1').copy()
    v[v>=k]=0
    n=len(v)-w+1
    mask=np.ones(n,dtype=bool)
    for i in range(w):mask&=v[i:i+n]!=0
    return v,np.flatnonzero(mask)
def counts(v,loc,k,w):
    x=np.zeros(len(loc),dtype=np.int32)
    for j in range(w):x=x*k+v[loc+j]
    c=np.bincount(x,minlength=k**w)
    return c
def decode(x,abc,w):
    k=len(abc)+1
    return ''.join(('?'+abc)[x//k**i%k] for i in reversed(range(w)))
def run():
    d=defaultdict(list)
    lines=list(corpus())
    for group,name,s in lines:d[group].append(s)
    if (B.parent/'delta63/corpus/book.txt').is_file():
        with gzip.GzipFile(filename=str(B/'latin_refs.tsv.gz'),mode='wb',mtime=0) as f:
            for r in lines:f.write(('\t'.join(r)+'\n').encode())
    rng=np.random.default_rng(569873)
    outputs=[];samples=[];stats=[];reps=[];size=[]
    for group,ls in d.items():size.append((group,len(ls),sum(map(len,ls))))
    for fit,key in paired().items():
        abc=''.join(sorted(set(key.values())))
        k=len(abc)+1;sgn=-1 if fit=='ZL' else 1
        records={('ref',group):cut('?'.join(ls),abc) for group,ls in d.items()}
        for ed in FILES:
            assignments=defaultdict(list)
            for a,(t,raw,val) in data(ed).items():
                pg=a.split('.')[0]
                if pg in ('f73r','f73v'):continue
                if pg in SIG and t in ('Lz','Cc'):typ='zodiac'
                elif pg not in SIG and t.startswith('P'):typ='body'
                else:continue
                s=flat(val)[::sgn]
                text=''.join(key.get(c,'?') for c in s)
                if a in ('f1r.1','f70v2.1','f72v1.1'):samples.append((fit,ed,typ,a,s,text))
                assignments[typ].append(text)
            for group,ls in assignments.items():records[ed,group]='?'.join(ls)
        for w in [4,5]:
            v,loc=parts(records['ref','base'],abc,w)
            learnt=counts(v,loc,k,w)>0
            for (ed,typ),s in records.items():
                if typ=='base':continue
                v,loc=parts(s,abc,w);n=len(loc)
                assert n>0
                hist=counts(v,loc,k,w)
                nbad=int(hist[~learnt].sum())
                for i in np.argsort(-hist,kind='stable')[:75]:
                    if not hist[i]:break
                    outputs.append((fit,ed,typ,w,decode(i,abc,w),hist[i],int(learnt[i])))
                take=np.flatnonzero(v);letters=v[take].copy();vals=[]
                for j in range(99):
                    v[take]=rng.permutation(letters)
                    x=np.zeros(n,dtype=np.int32)
                    for m in range(w):x=x*k+v[loc+m]
                    val=learnt[x].sum()/n;vals.append(val)
                    reps.append((fit,ed,typ,w,j+1,val))
                stats.append((fit,ed,typ,w,abc,len(take),n,nbad,1-nbad/n,np.mean(vals),min(vals),max(vals),sum(x>=1-nbad/n-1.e-12 for x in vals)))
    write('latin_sizes.tsv','group sections letters',size)
    write('latin_scores.tsv','fit ed section n alphabet letters total absent coverage shuffled_mean shuffled_min shuffled_max ge_of_99',stats)
    write('latin_grams.tsv','fit ed section n gram count attested',outputs)
    write('latin_samples.tsv','fit ed section locus input_order output',samples)
    write('latin_shuffles.tsv','fit ed section n trial coverage',reps)
if __name__=='__main__':run()
