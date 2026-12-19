"""Independent, uncapped check of the C,D tandem constraints."""
import itertools, subprocess, random, csv, tempfile
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
from extend import prepared, parts, BASE, table
from variable import patterns


def find_all(exe,texts):
    letters=sorted(set(''.join(texts)))
    assert len(letters)<90
    coding=str.maketrans({c:chr(33+i) for i,c in enumerate(letters)})
    stream='\n'.join(texts).translate(coding)+'\n'
    response=subprocess.run([exe],input=stream,text=True,check=True,capture_output=True)
    for l in response.stdout.splitlines():
        yield tuple(map(int,l.split()))


def test(exe):
    rng=random.Random(606)
    texts=[''.join(t) for l in range(1,11) for t in itertools.product('ab',repeat=l)]
    texts+=[''.join(rng.choices('awxy',k=150)) for i in range(100)]+['a'*81,'ab'*97,'alpha'*42]
    expected=set()
    for block,seq in enumerate(texts):
        for i in range(len(seq)):
            for p in range(1,(len(seq)-i)//2+1):
                t=seq[i:i+p]
                count=1
                while seq.startswith(t,i+count*p):count+=1
                if count>1:expected.add((block,i,p,count))
    actual=list(find_all(exe,texts))
    assert len(actual)==len(set(actual)) and expected==set(actual)
    print(len(texts),'test strings,',len(actual),'squares verified',flush=True)


def observed(exe):
    blocks=list(parts(prepared(),'letter'))
    texts=[r[3] for r in blocks]
    freq=Counter();examples={};cubes=set();full=set()
    for b,i,n,rep in find_all(exe,texts):
        g,book,first,x=blocks[b]
        unit=x[i:i+n]
        assert len(unit)==n and x.startswith(unit*rep,i) and not x.startswith(unit*(rep+1),i)
        full.add(unit)
        if rep>=3:cubes.add(unit)
        for cat in (g,'total'):
            for r in range(2,min(4,rep)+1):
                freq[cat,r,n]+=1
                examples.setdefault((cat,r,n),(book,first,i+1,sha256(unit.encode()).hexdigest()))
    table('tandem_max.tsv','scope copies length occurrences example_source run_word letter example_sha256',
          ((*key,freq[key],*examples[key]) for key in sorted(freq)))
    print('all square values',len(full),max(map(len,full)),'cubic values',len(cubes),max(map(len,cubes)),flush=True)
    rows=[];stats=[]
    checks=[t for t in patterns() if set(t)<=set('CD') and t not in ('CCCC','DDCCD','CCC','DDD')]
    for sign in [1,-1]:
        candidates=defaultdict(list)
        bundle='#'.join(texts)[::sign]
        values=sorted([t[::sign] for t in cubes],key=lambda t:(len(t),t))
        by_start=defaultdict(list)
        for c in values:by_start[c[0]].append(c)
        for b,(cat,k,start,t) in enumerate(blocks):
            x=t[::sign]
            # DDCCD must contain an adjacent doubled D and doubled C.
            # Use direct string search here, unrelated to variable.cpp.
            for d in values:
                dd=d*2;j=x.find(dd)
                while j>=0:
                    i=j+len(dd)
                    if i<len(x):
                        for c in by_start.get(x[i],()):
                            pattern=dd+c+c+d
                            if x.startswith(pattern,j):
                                pos=j+1 if sign==1 else len(x)-j-len(pattern)+1
                                candidates[c,d].append([cat,k,start,pos])
                    j=x.find(dd,j+1)
        for (c,d),hits in sorted(candidates.items()):
            failures=[p for p in checks if ''.join(c if i=='C' else d for i in p) not in bundle]
            insert=int(len(d)>len(c) and any(c==d[:j]+d[j+len(d)-len(c):] for j in range(len(c)+1)))
            rows.append([sign,c,d,len(c),len(d),len(hits),*hits[0],insert,','.join(failures),int(c*4 in bundle)])
        for k in ('basic','all_CD'):
            matched=[r for r in rows if r[0]==sign and (k=='basic' or not r[-2])]
            stats.append([sign,k,len(matched),max(r[3] for r in matched),max(r[4] for r in matched),
                          sum(r[4]>1 for r in matched),sum(r[4]>r[3] for r in matched)])
        print(stats[-2:],flush=True)
    table('tandem_pairs.tsv','dir C D len_C len_D occurrences source book start_word pos insertion missing_C_D_contexts CCCC',rows)
    table('tandem_test.tsv','dir rule pairs max_C max_D longer_D D_gt_C',stats)
    # Check every reported pooled key directly for the C,D restrictions and length bounds.
    ok={(r[0],r[1],r[2]) for r in rows if not r[-2]}
    with (BASE/'variable_keys.tsv').open() as fp:
        for r in csv.DictReader(fp,delimiter='\t'):
            assert (int(r['direction']),r['C'],r['D']) in ok
            assert all(r[k][::int(r['direction'])] in full for k in 'ABCDE')
    assert sum(r[-3] for r in rows)==0
    return max(map(len,full)),max(map(len,cubes))


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        exe=Path(td)/'tandems'
        subprocess.run(['g++','-std=c++17','-O3',str(BASE/'tandems.cpp'),'-o',str(exe)],check=True)
        test(exe)
        observed(exe)
