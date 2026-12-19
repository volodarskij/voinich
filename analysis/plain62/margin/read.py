"""Read the shifted columns as an affine index with within-word progression."""
import sys, csv, re, unicodedata, hashlib, itertools, json
from pathlib import Path
from collections import defaultdict, Counter
import numpy as np
B=Path(__file__).resolve().parent
A=B.parents[1]
sys.path[:0]=[str(A/'stage38'),str(A/'stage61')]
sys.dont_write_bytecode=True
import iv,wikilatin
assert hashlib.sha256((B/'PLAN.md').read_bytes()).hexdigest()==(B/'plan.sha256').read_text()[:64]
def table(name,head,rows):
    with (B/name).open('w') as f:
        wr=csv.writer(f,delimiter='\t',lineterminator='\n');wr.writerow(head.split());wr.writerows(rows)
abc='abcdefghiklmnopqrstuxyz'
src=list(csv.DictReader((A/'stage33/groups/labels.tsv').open(),delimiter='\t'))
assert ''.join(r['roman'].replace('j?k?','k') for r in src)==abc
digits={row['strict']:j for j,row in enumerate(src) if row['strict']!='-'}
known=sorted(digits.values()); assert len(known)==15
rng=np.random.default_rng(6201)
def norm(w):
    w=unicodedata.normalize('NFD',w.translate(str.maketrans('jvw','iuu')).replace('æ','ae').replace('œ','oe'))
    return ''.join(t for t in w if t in abc)
ref=[]; hold=[]
for file in sorted((A/'stage61/sources').glob('*.html')):
    dst=hold if file.stem.startswith('celsus') else ref
    dst.extend(filter(None,map(norm,wikilatin.extract(file.read_text()))))
freq=Counter(ref); vocab=set(ref)
pairs=Counter(x+y for w in ref for x,y in zip(w,w[1:]))
pr=np.array([pairs[x+y]+.5 for x in abc for y in abc]); log=np.log2(pr/pr.sum())
# Word indices for matching all visible places at a fixed length.
bits=defaultdict(int)
for n,g in itertools.groupby(sorted(vocab,key=lambda s:(len(s),s)),len):
    for i,w in enumerate(g):
        for j,c in enumerate(w):bits[n,j,c]|=1<<i
def fits(text):
    yes=cnt=0
    for w in text:
        if len(w)-w.count('?')<3:continue
        cnt+=1
        mask=-1
        for j,c in enumerate(w):
            if c!='?':mask&=bits.get((len(w),j,c),0)
            if mask==0:break
        yes+=int(mask!=0)
    return yes,cnt,yes/cnt
def load(book):
    out=[[],[]]
    for r in iv.read(book):
        if not (re.fullmatch(r'f[1-8][rv]',r.p) and r.kind.startswith('P')):continue
        for j,w in enumerate(r.words):
            seq=tuple(digits.get(t,-1) for t in re.findall('c[ktfp]h|sh|ch|in|.',w))
            out[int(r.p!='f1r')].append((r.name,j+1,w,seq))
    return out
tr,te=load('ZL'); _,alt=load('IT')
def data(records):return [r[-1] for r in records]
def counts(rows):
    c=Counter((j,u,v) for w in rows for j,(u,v) in enumerate(zip(w,w[1:])) if min(u,v)>=0)
    j,u,v=np.array(list(c.keys()),dtype=np.int32).T
    return j,u,v,np.array(list(c.values()))[:,None]
keys=np.array(list(itertools.product(range(1,23),range(23),range(23))),dtype=np.int16)
# Distributions of all 11638 keys at each observed pair (pos, row1, row2).
lmax=max(map(len,hold+data(tr)))+1
a,b,c=keys.T
cell=((np.arange(lmax,dtype=np.int16)[:,None,None]*c+
        np.arange(23,dtype=np.int16)[None,:,None]*a+b)%23)
def fit(cnt,perm):
    j,u,v,n=cnt
    s=log[23*cell[j,perm[u]]+cell[j+1,perm[v]]]
    avg=(n*s).sum(0)/n.sum()
    return int(np.argmax(avg)),avg
def dec(rows,k,p):
    a,b,c=map(int,keys[k])
    return [''.join(abc[(a*int(p[r])+b+c*j)%23] if r!=-1 else '?' for j,r in enumerate(w)) for w in rows]
def runs(records,words):
    # A missing word interrupts the chain. Do not cross folios.
    rr=[]; run=[]; prev=None
    for r,w in zip(records,words):
        page=r[0].split('.')[0]
        if page!=prev or w not in vocab or len(w)<2:
            if run:rr.append(run)
            run=[]
        if w in vocab and len(w)>=2:run.append((r[0]+'#'+str(r[1]),r[2],w))
        prev=page
    if run:rr.append(run)
    return sorted(rr,key=len,reverse=True)
orig=np.arange(23)
ct=counts(data(tr))
k,avg=fit(ct,orig)
print('f1r',keys[k],len(ref),len(hold),len(vocab),len(tr),len(te),flush=True)
rr=[]; summary=[]
for ed,records in [('ZL_f1r',tr),('ZL',te),('IT',alt)]:
    rows=data(records)
    words=dec(rows,k,orig)
    run=runs(records,words)
    rr.extend([[ed,len(g),' '.join(z[0] for z in g),' '.join(z[1] for z in g),' '.join(z[2] for z in g)] for g in run])
    summary.append([ed,len(rows),sum(len(w)-w.count('?') for w in words),sum(map(len,words)),*fits(words),len(run[0]) if run else 0])
    table(ed+'.tsv','locus pos EVA rows0 left right best in_vocab',
          [[addr,pos,w,','.join(str(r) if r!=-1 else '?' for r in seq),left,right,best,int(best in vocab)]
           for (addr,pos,w,seq),left,right,best in zip(records,dec(rows,0,orig),dec(rows,23,orig),words)])
table('runs.tsv','edition n loci eva words',rr)
table('summary.tsv','edition positions known units matches eligible ratio longest',summary)
table('keys.tsv','a b c mean_log2',[[*keys[h],avg[h]] for h in np.argsort(-avg)])
table('margin.tsv','row0 left middle right chosen_j0 chosen_j1',[[j,abc[j],src[j]['strict'],abc[(j+1)%23],*dec([(j,j)],k,orig)[0]] for j in range(23)])
print(summary,flush=True)
null=[]
for i in range(200):
    p=orig.copy()
    if i:p[known]=rng.permutation(known)
    km,av=fit(ct,p)
    null.append([i,*keys[km],av[km],fits(dec(data(te),km,p))[2],fits(dec(data(alt),km,p))[2]])
table('null.tsv','trial a b c train_log2 ZL IT',null)
def enc(words,key):
    a,b,c=map(int,keys[key]); inv=pow(a,-1,23)
    def row(ch,j):
        r=((abc.index(ch)-b-c*j)*inv)%23
        return r if r in known else -1
    return [tuple(row(x,j) for j,x in enumerate(w)) for w in words]
pos=[]
for i in range(100):
    ki=int(rng.integers(len(keys))); at=int(rng.integers(len(hold)-1199))
    train,test=hold[at:at+200],hold[at+200:at+1200]
    kh,_=fit(counts(enc(train,ki)),orig)
    ctst=enc(test,ki)
    truth=dec(ctst,ki,orig)
    assert all(len(w)==len(x) and all(t=='?' or t==s for t,s in zip(w,x)) for w,x in zip(truth,test))
    pos.append([i,at,ki,kh,int(ki==kh),fits(truth)[2],fits(dec(ctst,kh,orig))[2]])
table('positive.tsv','trial offset true_key_idx recovered_key_idx success true_ratio recovered_ratio',pos)
stats=dict(ref=len(ref),vocab=len(vocab),heldout=len(hold),key=keys[k].tolist(),correct=sum(t[4] for t in pos),q05=float(np.quantile([t[5] for t in pos],.05)),
           tails={label:sum(int(r[j]>=null[0][j]) for r in null) for j,label in enumerate(['f1r','ZL','IT'],4)})
(B/'results.json').write_text(json.dumps(stats,indent=2)+'\n')
print(stats)
# Follow-up. Exhaustive bound using signatures of all known places.
from functools import lru_cache
bylen=defaultdict(list)
for w in vocab:bylen[len(w)].append(w)
@lru_cache(None)
def signatures(n,pos):
    assert 23**len(pos)<2**63
    return np.array(sorted({sum(abc.index(w[j])*23**t for t,j in enumerate(pos)) for w in bylen[n]}),dtype=np.int64)
def optimum(seq):
    totals=np.zeros(len(keys),int)
    for w,multiplicity in Counter(seq).items():
        pos=tuple(i for i,d in enumerate(w) if d>=0)
        if len(pos)<3:continue
        refcodes=signatures(len(w),pos)
        sig=np.zeros(len(keys),np.int64)
        for t,j in enumerate(pos):sig+=cell[j,w[j]].astype(np.int64)*23**t
        if not len(refcodes):continue
        guess=np.minimum(np.searchsorted(refcodes,sig),len(refcodes)-1)
        totals+=(refcodes[guess]==sig)*multiplicity
    best=int(np.argmax(totals)); num= fits(dec(seq,best,orig))
    assert num[0]==totals[best]
    for q in (0,23,k):assert fits(dec(seq,q,orig))[0]==totals[q]
    return [int(totals[0]),int(totals[23]),int(totals[k]),*keys[best],*num]
merged=[tuple(digits.get(t,-1) for t in re.findall('c[ktfp]h|sh|ch|in|.',w)) for r in iv.read('ZL',join=True) if re.fullmatch(r'f[1-8][rv]',r.p) and r.p!='f1r' and r.kind.startswith('P') for w in r.words]
table('upper.tsv','name left right chosen a b c max eligible upper',[[name,*optimum(seq)] for name,seq in [('ZL_f1r',data(tr)),('ZL',data(te)),('IT',data(alt)),('ZL_join',merged)]])
# Search adjacent words within books.
hits=[]
for file in sorted((A/'stage61/sources').glob('*.html')):
    ww=list(filter(None,map(norm,wikilatin.extract(file.read_text()))))
    for j,w in enumerate(ww):
        if w in ('fiet','atstat','adstat','stat','at') or ww[j:j+2]==['at','stat']:
            hits.append([file.stem,j,w,' '.join(ww[max(0,j-3):j+4])])
            if ww[j:j+2]==['at','stat']:hits.append([file.stem,j,'at stat',' '.join(ww[max(0,j-3):j+4])])
table('latin.tsv','file pos form context',hits)
rng=np.random.default_rng(6201); chains=[]
for i,row in enumerate(null):
    p=orig.copy()
    if i:p[known]=rng.permutation(known)
    km=(int(row[1])-1)*529+int(row[2])*23+int(row[3])
    chains.append([i,max(map(len,runs(te,dec(data(te),km,p))),default=0)])
table('null_runs.tsv','trial longest',chains)
