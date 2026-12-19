"""Проверка двухсловного копирования. Python 3 и компилятор C++17."""
import sys, subprocess, hashlib, random
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
import iv

queries=[
 ('f116v','f116v.1','aror','sheey'),('f116v','f116v.1','oror','sheey'),
 ('f66r','f66r.82','otcheo','daiin'),('f66r','f66r.82','otcheo','chty'),
 ('f17r','f17r.13','oteeeon','oiil'),('f17r','f17r.13','oteeeol','aim'),
 ('f17r','f17r.13','otaiol','oim')]
def corpus(book,wide=False,join=False):
    pairs=[]; freq=Counter()
    for r in iv.read(book,join=join):
        if not (r.kind.startswith('P') if wide else r.kind=='P0'):continue
        freq.update(w for w in r.words if w)
        for a,b,cut in zip(r.words,r.words[1:],r.cuts):
            if a and b and (wide or cut=='.'):
                pairs.append((r.p,r.name,a,b))
    return pairs,freq
def search(corp,qs):
    txt=str(len(corp))+'\n'+'\n'.join(' '.join(t) for t in corp+qs)+'\n'
    s=subprocess.check_output([exe],input=txt,text=True)
    results=[]
    for ln in s.splitlines():
        all_,out,same,*ids=map(int,ln.split())
        results.append((all_,out,same,[corp[i] for i in ids]))
    assert len(results)==len(qs)
    return results

def desc(items):
    return ' '.join(f'{l}={a}.{b}' for _,l,a,b in items) or '—'
def display(book,wide=False,join=False):
    corp,freq=corpus(book,wide,join)
    print(f'\n{book} {wide=} {join=}, пар {len(corp)}, слов {freq.total()}')
    for (_,_,a,b),(m,_,_,nearest) in zip(queries,search(corp,queries)):
        print(f'{a}.{b}  частоты {freq[a]}/{freq[b]}  d={m}  n={len(nearest)}  {desc(nearest)}')
        if wide:
            alt=[x for x in corp if ''.join(x[2:])==a+b and x[2:]!=(a,b)]
            rev=[x for x in corp if x[2:]==(b,a)]
            if alt or rev or freq[a+b]:
                print('  Другая граница',desc(alt),'одно слово',freq[a+b],'обратный порядок',desc(rev))
def controls():
    zl,_=corpus('ZL')
    it,freq=corpus('IT')
    options=defaultdict(list)
    for itrow in it:
        p,l,a,b=itrow
        if 4<=len(a)<=7 and 3<=len(b)<=5:options[p].append(itrow)
    rng=random.Random(3317)
    real=[rng.choice(pool) for pool in options.values()]
    mix=[]
    for p,l,a,b in real:
        other=[y for _,j,_,y in options[p] if j!=l and len(y)==len(b) and y!=b]
        if other:mix.append((p,l,a,rng.choice(other)))
    print('\nКонтроль. N и число случаев с d ≤ 0, 1, 2 (доли). Для d=0 также число единственных совпадений.')
    observed=search(zl,real)
    mixed=search(zl,mix)
    with open(D/'controls.tsv','w') as f:
        print('kind','page','line','a','b','IT_count_a','IT_count_b','min','outside','line_min','n_best','n_best_outside',sep='\t',file=f)
        for kind,qs,results in [('real',real,observed),('mixed',mix,mixed)]:
            for (p,l,a,b),(m,o,s,t) in zip(qs,results):
                print(kind,p,l,a,b,freq[a],freq[b],m,o,s if s!=999 else 'NA',len(t),
                    sum(x[0]!=p for x in t) if m==o else 'NA',sep='\t',file=f)
    for title,qs,results,k in [('Реальные',real,observed,0),('Та же строка',real,observed,2),
                                ('Чужая страница',real,observed,1),('Из разных строк',mix,mixed,0)]:
        for rare in (False,True):
            subset=[(row[k],sum((j==l if k==2 else h!=p if k==1 else True) for h,j,_,_ in row[3]))
                    for (p,l,a,b),row in zip(qs,results) if not rare or freq[a]<=5]
            n=len(subset)
            out=[sum(d<=v for d,_ in subset) for v in range(3)]
            u=sum(d==0 and count==1 for d,count in subset)
            print(title, 'редкие' if rare else 'все',n,*[f'{x} ({x/n:.3f})' for x in out], 'уник.',u)
            if k==1 or title=='Из разных строк':print('  На 7 попыток',*(round(7*x/n,2) for x in out))
    print('Живые примеры уникальных случайных совпадений (до 3)')
    for title,qs,rows,k in [('С исключением страницы',real,observed,1),('Из разных строк',mix,mixed,0)]:
        hits=[]
        for q,row in zip(qs,rows):
            nearest=[x for x in row[3] if k==0 or x[0]!=q[0]]
            if row[k]==0 and len(nearest)==1:
                hits.append((freq[q[2]],desc([q]),desc(nearest)))
        print(title,sorted(hits)[:3])
if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        exe=Path(tmp)/'distance'
        subprocess.run(['g++','-std=c++17','-O3',str(D/'distance.cpp'),'-o',str(exe)],check=True)
        for file in [Path(iv.__file__),*iv.FILES.values()]:
            print(file.name,hashlib.sha256(file.read_bytes()).hexdigest())
        for book in ('ZL','IT'):display(book)
        for book in ('ZL','IT'):
            display(book,True)
            display(book,True,True)
        controls()
