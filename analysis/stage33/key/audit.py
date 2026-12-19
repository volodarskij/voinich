"""Повторить подсчёт ar без декодера и проверить оптимизатор исчерпывающим малым тестом."""
from check import *
import random
def audit():
    rows=[]
    for book in iv.FILES:
        for g,rr in raw_rows(book).items():
            words=[w for r in rr for w in r.words if w]
            n=sum(len(w)-1 for w in words)
            m=sum(w.count('ar') for w in words)
            assert all(hist(units(rr,mode,False))[1]['bc']==m for mode in MODES)
            rows.append(dict(book=book,part=g,lines=len(rr),kept=len(words),dropped=sum(r.words.count('') for r in rr),
                all_pairs=n,ar=m,ar_rate=m/n,standalone=words.count('ar')))
    write('raw_ar.tsv',rows)
    refs_table=[]
    for lang in ['latin','italian','german']:
        for i,ww in enumerate(refs(lang)):
            refs_table.append(dict(lang=lang,part=['train','held'][i],words=len(ww),**{k:ww.count(k) for k in ('bc','bd','cc','cd')}))
    write('standalone.tsv',refs_table)
    # Проверка двойственного решения независимо от вычисления потока.
    rnd=random.Random(13)
    for n in range(100):
        side=rnd.choice(['L','R','LR','free10','J'])
        inp=Counter(rnd.choices(['aa','ab','ba','?b','bk','bb','??','ki','cc'],k=12))
        ref=Counter(rnd.choices(['aa','bc','ca','bb','bc','cd','dd','aa','kb','ii','le'],k=14))
        keys=list(inp)
        sol=0
        for mask in range(1<<len(keys)):
            subset=[k for i,k in enumerate(keys) if mask>>i&1]
            dest=set(chain.from_iterable(possibilities(k,choices(side)) for k in subset))
            sol=max(sol,sum(inp[x] for x in subset)/12-sum(ref[x] for x in dest)/14)
        assert abs(sol-flow(inp,ref,side))<1e-12
    print('Проверены 100 малых сетей и 48 сочетаний выборки с разбором.')
if __name__=='__main__':audit()
