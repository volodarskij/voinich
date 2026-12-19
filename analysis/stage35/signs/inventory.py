"""Reproduce the inventory from stage35's original normalized IVTFF files."""
from source import *

targets = ('daiin','dam','dain','dar')
here = B / 'signs'
counts, exact, ends = [], {}, []
for book in FILES:
    for join in (False, True):
        labels = [r for r in read(book,join=join) if r.kind.startswith('L')]
        hit = {(r.name,w):r for r in labels for w in r.words if w in targets}
        exact[book,join] = hit
        for t in targets:
            rs = [r for r in labels for w in r.words if w == t]
            counts.append(dict(book=book,join_commas=int(join),L=len(labels),target=t,
                               instances=len(rs),alone=sum(r.words == [t] for r in rs),
                               loci=' '.join(r.name for r in rs)))
        if not join:
            for r in labels:
                if r.kind != 'Lf' or not all(r.words): continue
                form = ''.join(r.words)
                if form.endswith(('dar','dam')):
                    ends.append(dict(book=book,id=r.name,hand=r.hand,
                                     bifolio=fol(r.p)['bifolio'],raw=r.raw,ending=form[-3:]))
write(here/'counts.tsv',counts)
write(here/'endings.tsv',ends)
both = []
raw = {k:{r.name:r.raw for r in read(k) if r.kind.startswith('L')} for k in FILES}
keys = sorted(set(exact['ZL',False]) | set(exact['IT',False]),
              key=lambda k:[int(x) if x.isdigit() else x for x in re.split('(\\d+)',k[0])])
for key in keys:
    n,w=key
    r=exact['ZL',False].get(key) or exact['IT',False][key]
    both.append(dict(id=n,target=w,type=r.kind,hand=r.hand,bifolio=fol(r.p)['bifolio'],
                     ZL=raw['ZL'].get(n,'-'),IT=raw['IT'].get(n,'-'),
                     both_split=int(all(key in exact[k,False] for k in FILES)),
                     both_join=int(all(key in exact[k,True] for k in FILES))))
write(here/'cases.tsv',both)
prefixes=[]
for k in FILES:
    for group in ('Ln','Lt'):
        rs=[r for r in read(k) if r.kind==group and r.p!='f82r']
        prefixes.append(dict(book=k,exclude='f82r',kind=group,n=len(rs),
                      dar=sum(r.raw.startswith('dar') for r in rs),
                      ok=sum(r.raw.startswith('ok') for r in rs)))
write(here/'prefixes.tsv',prefixes)
