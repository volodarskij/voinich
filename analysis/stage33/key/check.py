#!/usr/bin/env python3
"""Оптимистическая нижняя граница для чтений f1r. Python 3.10+, стандартная библиотека."""
from pathlib import Path
import csv, hashlib, math, re, sys, unicodedata
from collections import Counter, defaultdict, deque
from functools import lru_cache
from itertools import product, chain

HERE=Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import iv
REF=iv.ROOT/'data/ref'
ABC='abcdefghiklmnopqrstuxyz'
CORE=dict(d='a',a='b',r='c',o='e',n='g',ch='i',y='k',l='l',f='o',s='p',p='s',t='x',c='h')
WEAK={k:v for k,v in CORE.items() if k in ('d','a','r','o','ch','l','s')}
MODES={
    'an':(CORE|{'an':'d','in':'f'},'an'),
    'ain':(CORE|{'ain':'d','in':'f'},'ain'),
    'aiin':(CORE|{'aiin':'d','in':'f'},'aiin'),
    'no_d':(CORE|{'in':'f'},''),
    'no_minims':(CORE,''),
    'weak':(WEAK,''),
    'single':({k:v for k,v in WEAK.items() if k!='ch'},''),
    'single4':({'d':'a','a':'b','r':'c','o':'e'},'')}
@lru_cache(None)
def segment(w,mode):
    key,dd=MODES[mode]
    more=([dd] if dd else [])+(['in'] if 'in' in key else [])
    rex='|'.join(['c[ktfp]h','sh','ch']+more+['.'])
    return ''.join(key.get(a,'?') for a in re.findall(rex,w))
def raw_rows(book):
    rows=iv.read(book)
    return {name:[r for r in rows if r.kind.startswith('P') and
            (r.p=='f1r' if name=='f1r' else r.p!='f1r' and r.lang==name)]
            for name in ['A','B','f1r']}
def units(rows,mode,join):
    for r in rows:
        s=' '.join(segment(w,mode) if w else '*' for w in r.words)
        if join: s=s.replace(' ','')
        for item in s.replace('*',' ').split(): yield item
def hist(words,join=False):
    one=Counter()
    two=Counter()
    if join: words=[''.join(words)]
    for w in words:
        one.update(w)
        two.update(w[i:i+2] for i in range(len(w)-1))
    return one,two
def refs(lang):
    src=(REF/(lang+'.txt')).read_text()
    if lang=='latin':
        src=src[src.index('Gallia est'):]
        split=src.index('Cicero:')
        return norm(src[:split]),norm(src[split:])
    src=src[src.index({'italian':'Nel mezzo','german':'Ihr naht euch'}[lang]):]
    ww=norm(src.split('*** END OF')[0])
    i=7*len(ww)//10
    return ww[:i],ww[i:]
def norm(src):
    s=unicodedata.normalize('NFD',src.casefold())
    s=''.join(c for c in s if not unicodedata.combining(c))
    return re.findall('[a-z]+',s.translate(str.maketrans('jvw','iuu')))
def choices(side):
    a=ABC+'a'
    out={'?':ABC}
    for i,x in enumerate(ABC):
        y={'L':x,'R':a[i+1],'LR':x+a[i+1],'J':x+a[i+1],'free10':x+a[i+1]}[side]
        if side=='J': y=y.replace('k','i')
        if side=='free10': y=y.replace('k','ik')
        out[x]=''.join(dict.fromkeys(y))
    return out
def possibilities(w,m):
    return (''.join(x) for x in product(*(m[c] for c in w)))
def flow(a,b,side,detail=False):
    """Целые пропускные способности. Минимальный разрез даёт проверяемое свидетельство."""
    m=choices(side)
    N,M=sum(a.values()),sum(b.values())
    inf=N*M+1
    graph=defaultdict(list)
    def edge(u,v,w):
        e=[v,w,None]; rev=[u,0,e]; e[2]=rev
        graph[u].append(e); graph[v].append(rev)
    s,t=0,1
    for k,v in a.items():
        edge(s,k,v*M)
        for z in possibilities(k,m):
            if z in b: edge(k,'@'+z,inf)
    for z,v in b.items():
        edge('@'+z,t,v*N)
    f=0
    while True:
        level={s:0}
        q=deque([s])
        while q:
            u=q.popleft()
            for v,w,_ in graph[u]:
                if w and v not in level: level[v]=level[u]+1; q.append(v)
        if t not in level: break
        ix=defaultdict(int)
        def dfs(u,lim):
            if u==t: return lim
            while ix[u]<len(graph[u]):
                e=graph[u][ix[u]]; v,w,rev=e
                if w and level.get(v)==level[u]+1:
                    dx=dfs(v,min(lim,w))
                    if dx:
                        e[1]-=dx; rev[1]+=dx
                        return dx
                ix[u]+=1
            return 0
        while (d:=dfs(s,inf)): f+=d
    group=[x for x in a if x in level]
    dest=set(chain.from_iterable(possibilities(k,m) for k in group))
    an=sum(a[x] for x in group)
    bn=sum(b[x] for x in dest)
    assert an*M-bn*N==N*M-f
    if detail:
        return {'forced_units':','.join(sorted(group)),'possible_letters':','.join(sorted(dest)),
                'forced_count':an,'ref_count':bn,'forced_rate':an/N,'ref_rate':bn/M}
    return 1-f/(N*M)
def tv(a,b):
    return 1-sum(min(a[x]/a.total(),b[x]/b.total()) for x in a)
def controls(h,ref):
    parts=[w[i:i+2] for w in h for i in range(len(w)-1)]
    blocks=[tv(Counter(parts[i:i+1000]),ref) for i in range(0,len(parts)-999,1000)]
    return len(blocks),sorted(blocks)[math.ceil(.95*len(blocks))-1],max(blocks)
def hide(words,side):
    # Учебный шифр на уровне выделенных единиц. Не имитирует чтение почерка.
    inv={c:{v:k for k,v in choices(c).items() if k in MODES['an'][0].values()} for c in 'LR'}
    pos=0
    for w in words:
        enc=''
        for x in w:
            c=side[pos%len(side)]
            enc+=inv[c].get(x,'?')
            pos+=1
        yield enc
def write(file,rows):
    with (HERE/file).open('w',newline='') as fd:
        writer=csv.DictWriter(fd,fieldnames=list(rows[0]),delimiter='\t')
        writer.writeheader(); writer.writerows(rows)
def main():
    tests=[]; control=[]; cert=[]; examples=[]
    languages=['latin','italian','german']
    inputs=[*iv.FILES.values(),*(REF/(l+'.txt') for l in languages),HERE.parent/'iv.py',Path(__file__),HERE/'PLAN.md']
    write('inputs.tsv',[dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in inputs])
    source={book:raw_rows(book) for book in ('ZL','IT')}
    data={(book,g,mo,j):hist(units(rows,mo,j)) for book,gg in source.items() for g,rows in gg.items()
         for mo in MODES for j in (False,True)}
    for lang in languages:
        train,hold=refs(lang)
        assert not set(''.join(train+hold))-set(ABC)
        ref1,ref2=hist(train)
        h1,h2=hist(hold)
        nb,p95,mx=controls(hold,ref2)
        for side in ['L','R','LR']:
            e1,e2=hist(hide(hold,side))
            assert e1.total()==h1.total() and e2.total()==h2.total()
            val=flow(e2,ref2,'LR')
            assert val<=tv(h2,ref2)+1e-10
            assert flow(e2,h2,side)<1e-10
            control.append(dict(lang=lang,encoded=side,ref_pairs=ref2.total(),held_pairs=h2.total(),
                blocks=nb,block95=p95,blockmax=mx,tv_held=tv(h2,ref2),coverage=1-e1['?']/e1.total(),
                lower_mono=flow(e1,ref1,'LR'),lower_pair=val,only_L=flow(e2,ref2,'L'),only_R=flow(e2,ref2,'R')))
        for join in (False,True):
            r1,r2=hist(train,join)
            for (book,g,mode,j),(a,b) in data.items():
                if join!=j: continue
                for side in (['L','R','LR','J','free10'] if mode=='an' else ['LR','free10']):
                    meta=dict(lang=lang,book=book,part=g,mode=mode,join=int(j),side=side)
                    lb=flow(b,r2,side)
                    tests.append(meta|dict(n=a.total(),pairs=b.total(),unmapped=a['?'],coverage=1-a['?']/a.total(),
                           lower_mono=flow(a,r1,side),lower_pair=lb,above_95pp=(lb-p95)*100 if not j else ''))
                    if not j and side=='LR' and mode in ('an','weak','single','single4'):
                        for size,x,y in [(1,a,r1),(2,b,r2)]:
                            cert.append(meta|dict(size=size,obs=x.total(),ref=y.total())|flow(x,y,side,True))
                    if not j and side=='LR' and mode=='an':
                        for pair,n in b.most_common():
                            if '?' in pair: continue
                            dest=list(possibilities(pair,choices(side)))
                            cnt=sum(r2[k] for k in dest)
                            examples.append(meta|dict(pair=pair,dest=','.join(dest),obs_count=n,ref_count=cnt,obs=b.total(),ref=r2.total(),
                                                gap=n/b.total()-cnt/r2.total()))
    write('tests.tsv',tests); write('controls.tsv',control); write('certificates.tsv',cert)
    write('examples.tsv',sorted(examples,key=lambda d:-d['gap']))
if __name__=='__main__': main()
