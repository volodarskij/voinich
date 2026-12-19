from pathlib import Path
import tempfile,os,sys,csv,re,random,itertools,hashlib,subprocess
from collections import Counter,defaultdict
os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT.parents[1]/'sha_repeats'))
from scan import read
def tsv(name,head,rows):
    with open(name+'.tsv','w',newline='') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(head.split())
        out.writerows(rows)
rules={'edges':lambda w:w[0]+w[-1], 'prefix':lambda w:w[:2],
       'suffix':lambda w:w[-2:], 'start_length':lambda w:w[0]+str(len(w)),
       'end_length':lambda w:w[-1]+str(len(w))}
parts=['fit','select','f90-102','f103-116']
def manuscript():
    data=[[] for _ in parts]
    for a,(kind,ws) in read('ZL').items():
        if not kind.startswith('P') or a.startswith('fRos'):continue
        fol=int(re.match(r'f(\d+)',a)[1])
        assert 1<=fol<=116
        idx=sum(fol>=i for i in [70,90,103])
        for ok,words in itertools.groupby(ws,bool):
            if ok:data[idx].append(list(words))
    return data
def book():
    libs=defaultdict(list)
    hidden=defaultdict(str)
    rows=[]
    for row,line in zip(csv.DictReader(open('../../delta63/out/catalog.tsv'),delimiter='\t'),
                         open('../../delta63/corpus/book.txt'),strict=True):
        s=line.strip()
        assert hashlib.sha256(s.encode()).hexdigest()==row['sha256']
        name=row['source']
        lang=name.split('.')[0]
        if lang=='manual':continue
        if lang=='west':
            lang=re.split('[-@_]',name[5:])[0]
            if lang not in ('macer','pliny','celsus','isidore','Dante'):lang='Vulgata'
            if lang!='Dante':s=s.translate(str.maketrans(dict(j='i',v='u',w='u',k='c',z='s',y='i',x='cs')))
        hold=name.startswith('west.celsus_V@') or name=='heb.GEN'
        if hold:hidden[lang]+=s
        else:libs[lang].append(s)
        rows.append((lang,name,len(s),'control' if hold else 'model'))
    tsv('corpora','model document letters use',rows)
    assert len(libs)==9
    return libs,hidden
def model(seq):
    abc=''.join(sorted(set(''.join(seq))))
    n=len(abc)
    tbl=np.zeros(256,dtype=np.int64)
    tbl[list(map(ord,abc))]=np.arange(n)
    triples=np.zeros(27**3)
    for s in seq:
        x=np.r_[26,26,tbl[np.frombuffer(s.encode(),dtype='u1')]]
        triples+=np.bincount(729*x[:-2]+27*x[1:-1]+x[2:],minlength=27**3)
    triples=triples.reshape(27,27,27)[:n,:n,:n]
    bi=triples.sum(axis=0)
    # Include initial pairs and singletons in lower orders.
    for s in seq:
        if len(s)>1:bi[abc.index(s[0]),abc.index(s[1])]+=1
    uni=bi.sum(axis=0)
    for s in seq:uni[abc.index(s[0])]+=1
    p=np.ones((27,27,27))
    p[26,26,:n]=(uni+.5)/(uni.sum()+n*.5)
    p[26,:n,:n]=(bi+10*p[26,26,:n])/(bi.sum(axis=1,keepdims=True)+10)
    p[:n,:n,:n]=(triples+20*p[26,:n,:n])/(triples.sum(axis=2,keepdims=True)+20)
    return abc,np.log2(p)
def simulated(sample,source,sign):
    # Synthetic word pairs at the edges, actual EVA interiors retained.
    rng=random.Random(711+sign)
    freq=Counter(source)
    alloc=Counter({k:1 for k in freq})
    for _ in range(48-len(freq)):
        alloc[max(freq,key=lambda k:freq[k]/alloc[k])]+=1
    ev='oeaydiklrtnqshcpfmg'
    pairs=rng.sample(list(itertools.product(ev,repeat=2)),48)
    key={c:[pairs.pop() for _ in range(n)] for c,n in alloc.items()}
    assert not pairs
    cur=iter(source)
    out=[];answer=[]
    for part in sample:
        block=[];ans=''
        for line in part:
            words=[]
            for w in line:
                c=next(cur);ans+=c
                a,b=rng.choice(key[c])
                words.append(a+w[1:-1]+b)
            block.append(words[::sign])
        out.append(block);answer.append(ans)
    return out,answer
def represent(sample,fn):
    order=Counter(fn(w) for line in sample[0] for w in line)
    names=[k for k,n in order.most_common(47)]+['*']
    assert len(names)==48
    lookup={k:i for i,k in enumerate(names)}
    return names,[[[lookup.get(fn(w),47) for w in line] for line in part] for part in sample]
def sequence(lines,sign):
    return [line[::sign] for line in lines]
def rawcounts(lines):
    return np.bincount(np.fromiter(itertools.chain.from_iterable(lines),dtype=int),minlength=48)
def stats(tbl,p,train,lines):
    counts=train+.5
    probs=counts/counts.sum()
    let=np.bincount(tbl,weights=probs)
    seq=np.fromiter(
        (q for line in lines for q in itertools.chain((-1,-1),line)),dtype=int)
    vals=np.r_[tbl,26][seq]
    mask=seq[2:]>=0
    tok=seq[2:][mask]
    target=vals[2:][mask]
    base=-np.log2(probs[tok]).mean()
    loss=-(p[vals[:-2][mask],vals[1:-1][mask],target]+np.log2(probs[tok]/let[target])).mean()
    empirical=np.bincount(tok,minlength=48)/len(tok)
    ora=-np.log2(empirical[tok]).mean()
    return len(tok),base,ora,loss,base-loss,ora-loss
def picks(samples,models,solver):
    idx=0
    with tempfile.TemporaryFile(mode='w+',dir=ROOT) as f:
        print(len(models),file=f)
        for abc,p in models.values():
            print(len(abc),*p.ravel(),file=f)
        for tag,sample in samples.items():
            for rule,fn in rules.items():
                names,blocks=represent(sample,fn)
                for sign in (1,-1):
                    print(idx,len(blocks[0]),file=f)
                    for line in blocks[0]:print(len(line),*line[::sign],file=f)
                    idx+=1
        f.seek(0)
        with open('fit.out','w') as g:
            subprocess.run([solver],stdin=f,stdout=g,check=True)
def load():
    libs,hidden=book()
    models={k:model(seq) for k,seq in libs.items()}
    data=manuscript()
    rng=random.Random(8261)
    samples={'ZL':data,'shuffled':[[rng.sample(l,len(l)) for l in part] for part in data]}
    truth={}
    for name,sign in [('celsus',1),('heb',-1)]:
        samples[name],truth[name]=simulated(data,hidden[name],sign)
    return samples,models,truth
if __name__=='__main__':
    samples,models,truth=load()
    print('Sizes',[(len(x),sum(map(len,x))) for x in samples['ZL']],flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        solver=Path(temp)/'solve'
        subprocess.run(['g++','-std=c++17','-O3','-fopenmp','solve.cpp','-o',solver],check=True)
        picks(samples,models,solver)
