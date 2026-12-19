"""Variable-length codewords, exhaustive for lengths 1..32. See SHAPE.md."""
from collections import Counter
import csv, subprocess, tempfile, itertools, random
from pathlib import Path
from extend import prepared, parts, BASE, table

# The independent all-period search in tandems.py found 57 as the longest
# repeated unit XX in the prepared texts. Every A..E is required to form XX.
CAP=57


def patterns():
    codes={r['code'] for r in csv.DictReader((BASE/'contexts.tsv').open(),delimiter='\t')}
    assert {'AA','BB','CC','DD','EE','CCC','DDD','DDCCD','BCDCE','CCCC'}<=codes
    return sorted(codes|{'ABCDDE'},key=lambda k:(-len(k),k))


def build(k,p):
    return ''.join(k[ord(w)-65] for w in p)


def run(exe,blocks,order,limit,spec,verbose=False):
    chars=sorted(set(''.join(x for _,x in blocks)))
    alphabet=[chr(i) for i in range(33,127) if i!=35]
    assert len(chars)<=len(alphabet) and '#' not in chars
    enc=str.maketrans(dict(zip(chars,alphabet)))
    dec=str.maketrans(dict(zip(alphabet,chars)))
    groups=sorted(set(cat for cat,x in blocks))
    data=[f'{limit} {len(blocks)}']
    for cat,x in blocks:
        data.append(str(groups.index(cat))+' '+x[::order].translate(enc))
    data+=spec
    p=subprocess.run([exe],input='\n'.join(data)+'\n',text=True,check=True,capture_output=True)
    if verbose:print(order,limit,p.stderr,flush=True)
    allowed=lambda mask:tuple(cat for i,cat in enumerate(groups) if int(mask)&(1<<i))
    keys={}
    for line in p.stdout.splitlines():
        *values,basic,gap=line.split()
        key=tuple(w.translate(dec) for w in values)
        assert len(key)==5 and key not in keys
        keys[key]=(allowed(basic),allowed(gap))
    return keys,p.stderr


def brute(blocks,order,spec,limit):
    pool={g:'#'.join(t[::order] for cat,t in blocks if cat==g) for g,_ in blocks}
    pooltext='#'.join(pool.values())
    values=set(pooltext[i:i+l] for l in range(1,limit+1) for i in range(len(pooltext)-l+1)
               if '#' not in pooltext[i:i+l] and pooltext[i:i+l]*2 in pooltext)
    check=[p for p in spec if p!='CCCC']
    result={}
    for key in itertools.product(values,repeat=5):
        if all(build(key,p) in pooltext for p in check):
            result[key]=(tuple(g for g in sorted(pool) if all(build(key,p) in pool[g] for p in check)),
                         tuple(g for g in sorted(pool) if key[2]*4 in pool[g]))
    return result


def control(exe,spec):
    rng=random.Random(74131)
    for it in range(8):
        blocks=[(g,''.join(rng.choices('ab',k=length))) for g,length in [('x',90),('y',140),('x',20)]]
        for order in (1,-1):
            real,_=run(exe,blocks,order,2,spec)
            assert real==brute(blocks,order,spec,2)
    for order in (1,-1):
        key=('aab','bxy','ck','d','e'*2+'z')
        blocks=[('test',build(key,p)[::order]) for p in spec]
        real,_=run(exe,blocks,order,CAP,spec)
        assert real[key]==(('test',),('test',))
    print('16 direct enumerations and two inserted variable-length controls passed.',flush=True)


def main(exe):
    spec=patterns()
    control(exe,spec)
    blocks=[(g,x) for g,b,p,x in parts(prepared(),'letter')]
    rows=[];summary=[];checks=[]
    for order in (1,-1):
        hits,msg=run(exe,blocks,order,CAP,spec,True)
        checks.append((order,' '.join(msg.split())))
        for key,(one,gap) in sorted(hits.items()):
            length=max(map(len,key))
            rows.append([order,*key,len(set(key)),length,''.join('1' if len(w)>1 else '0' for w in key),
                         ','.join(one),int(bool(gap)),','.join(sorted(set(one)&set(gap)))])
        for require in (0,1):
            for scope in ['pool']+sorted(set(g for g,x in blocks)):
                for dist in ('any','five','CDonly'):
                    cnt=Counter()
                    for key,(one,gap) in hits.items():
                        if require and not gap:continue
                        if scope!='pool' and (scope not in one or (require and scope not in gap)):continue
                        if dist=='five' and len(set(key))!=5:continue
                        if dist=='CDonly' and (len(set(key))!=4 or key[2]!=key[3]):continue
                        cnt[max(map(len,key))]+=1
                    summary.append([order,require,scope,dist,sum(cnt.values()),cnt[1],sum(cnt.values())-cnt[1],
                                  max(cnt,default=0),' '.join(str(s)+':'+str(cnt[s]) for s in sorted(cnt))])
    table('variable_keys.tsv','direction A B C D E distinct longest long_fields same_collection_no_gap CCCC same_collection_all',rows)
    table('variable.tsv','direction need_CCCC scope kind n length_one longer max_length lengths',summary)
    table('variable_log.tsv','direction diagnostics',checks)
    with (BASE/'clean_letter_keys.tsv').open() as fp:
        old={(int(r['direction']),r['kind']):r for r in csv.DictReader(fp,delimiter='\t')}
    for ord_,req,g,kind,n,ones,m,maxlen,dist in summary:
        if g=='pool':
            r=old[ord_,kind.replace('CDonly','CD_only')]
            assert ones==int(r['all' if req else 'all_except_CCCC'])
            print(ord_,req,kind,n,ones,m,maxlen)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:
        exe=Path(td)/'variable'
        subprocess.run(['g++','-O3','-Wall','-Wextra','-std=c++17',str(BASE/'variable.cpp'),'-o',str(exe)],check=True)
        main(exe)
