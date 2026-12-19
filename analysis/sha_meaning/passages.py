"""Exhaustive search for a word-as-letter passage across f1r–f116v."""
from collections import defaultdict, Counter
import subprocess, tempfile, random
from pathlib import Path
from bisect import bisect_right
from extend import BASE, parts, prepared, MODES, read, table
W=96
V=32


def links(seq):
    seen={}
    out=[]
    for j,w in enumerate(seq):
        if w and w in seen:out.append((seen[w],j-seen[w]))
        if w: seen[w]=j
    return tuple(out)


def compiled(exe,text,width,queries):
    # Recode letters, without equating letters from different scripts.
    ren={c:chr(65+i) for i,c in enumerate(sorted(set(text)-{'#'}))}
    if len(ren)>60:
        ren=dict(zip(sorted(ren),[chr(i) for i in range(33,127) if i!=35]))
    assert len(ren)==len(set(text)-{'#'})
    s=text.translate(str.maketrans(ren))
    seq=[f'{width} {len(queries)}',s]
    for i,ls in enumerate(queries):
        seq.append(' '.join(map(str,[i,len(ls)]+[n for l in ls for n in l])))
    response=subprocess.run([exe],input='\n'.join(seq)+'\n',text=True,capture_output=True,check=True)
    return [tuple(map(int,line.split())) for line in response.stdout.splitlines()]


def check(exe):
    rng=random.Random(301212)
    total=0
    for width,n in [(3,16),(7,64),(9,127),(65,383),(96,311),(96,352),(96,353)]:
        text=''.join(rng.choices('abca#',weights=[3,3,2,2,.03],k=n))
        tests=[]
        for _ in range(100):
            idx={}
            for i in rng.sample(range(width),min(rng.randint(0,14),width)):idx[i]=rng.choice('abcd')
            tests.append(links([idx.get(i,'') for i in range(width)]))
        truth=[(i,p) for i,q in enumerate(tests) for p in range(n-width+1)
               if '#' not in text[p:p+width] and all(text[p+k]==text[p+k+d] for k,d in q)]
        assert compiled(exe,text,width,tests)==truth
        total+=len(tests)
    print(total,'brute force checks OK',flush=True)


def score(line,raw):
    baseline={w:c for w,c in zip(line[:W],raw[:W]) if w}
    assert all(not w or baseline[w]==c for w,c in zip(line[:W],raw[:W]))
    mapping=dict(baseline)
    yes=total=0
    fail=-1
    for i,(w,c) in enumerate(zip(line[W:],raw[W:]),W):
        if not w:continue
        if w in baseline:
            total+=1
            if baseline[w]==c:yes+=1
        if mapping.setdefault(w,c)!=c and fail<0:fail=i
    return yes,total,fail


def collect(mode,dr,shuffle=False):
    pages=defaultdict(list)
    rng=random.Random(1584022)
    for name,(kind,line) in read(mode).items():
        if not kind.startswith('P'):continue
        pg=name.split('.')[0]
        if shuffle:
            w=[x for x in line if x];rng.shuffle(w)
            line=[w.pop() if x else '' for x in line]
        pages[pg].extend((w,name+':'+str(i+1)) for i,w in enumerate(line))
    cover=[];qs=[]
    for pg,groups in pages.items():
        line,addresses=zip(*groups[::dr])
        mask=[0]*len(line)
        accepted=0
        for i in range(len(line)-W-V+1):
            segment=line[i:i+W+V]
            ls=links(segment[:W])
            if len(ls)<16:continue
            accepted+=1
            mask[i:i+W+V]=[1]*(W+V)
            qs.append((ls,(mode,dr,pg,addresses[i],addresses[i+W-1],addresses[i+W+V-1],segment)))
        cover.append([mode,dr,pg,len(line),max(0,len(line)-W-V+1),accepted,sum(mask)])
    return qs,cover


def synthetic(exe):
    rng=random.Random(123890)
    bank=''.join(rng.choices('abcdefoiulmnrts',k=30000))
    queries=[]; examples=[]
    for i in range(100):
        j=rng.randrange(len(bank)-W-V+1)
        seq=bank[j:j+W+V]
        encoded=[c+rng.choice('123') if rng.random()>.06 else '' for c in seq]
        queries.append(links(encoded[:W]));examples.append((j,encoded))
    matches=set(compiled(exe,bank,W,queries))
    for k,(j,seq) in enumerate(examples):
        assert (k,j) in matches and len(queries[k])>=16
        correct,known,bad=score(seq,bank[j:j+W+V])
        assert known>=5 and known==correct and bad==-1
    print(len(examples),'injected passages recovered and extended',flush=True)


def run(exe,clean,make_controls):
    chunks=list(parts(prepared(clean),'letter'))
    starts=[];n=0; nt=Counter()
    for cat,name,first,text in chunks:
        starts.append(n);n+=len(text)+1
        nt[cat]+=max(0,len(text)-W+1)
    inp='#'.join(text for _,_,_,text in chunks)
    if make_controls:synthetic(exe)
    tasks=defaultdict(list)
    coverage=[]
    for mode in MODES:
        for dr in (1,-1):
            rows,cf=collect(mode,dr)
            coverage.extend(cf)
            for ls,meta in rows:
                tasks[ls].append(meta)
            print('input',mode,dr,len(rows),flush=True)
    print('query sets',len(tasks),nt,flush=True)
    prefix='' if clean else 'raw_'
    table(prefix+'passage_coverage.tsv','mode direction page slots starts accepted covered',coverage)
    table(prefix+'passage_books.tsv','collection windows96',sorted(nt.items()))
    keys=list(tasks)
    solutions=compiled(exe,inp,W,keys)
    hits=[]
    for ix,j in solutions:
        chunk=bisect_right(starts,j)-1
        cat,b,r,s=chunks[chunk]
        off=j-starts[chunk]
        actual=s[off:off+W+V]
        assert len(actual)>=W
        for mode,dr,pg,start,end,after,line in tasks[keys[ix]]:
            good,total,fail=score(line,actual)
            valid=int(len(actual)==W+V and fail<0 and total>=5)
            hits.append((mode,dr,pg,start,end,after,len(keys[ix]),cat,b,r,off+1,len(actual)-W,good,total,fail,valid))
    table(prefix+'passage_hits.tsv','mode direction page begin end96 end128 links group source run_word char_start extension correct predicted first_conflict_0based passes',hits)
    print('hits',len(hits),sum(r[-1] for r in hits),flush=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        exe=Path(td)/'passages'
        subprocess.run(['g++','-O3','-std=c++17',str(BASE/'passages.cpp'),'-o',str(exe)],check=True)
        check(exe)
        run(exe,True,True)
        run(exe,False,False)
