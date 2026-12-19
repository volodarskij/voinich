from check import *
def material(book):
    fragments=defaultdict(set)
    single=defaultdict(set)
    words=set()
    for join in (True,False):
        for r in iv.read(book,join=join):
            if r.kind!='P0':continue
            for w in r.words:
                if not w:continue
                words.add(w)
                fragments[w].add((r.p,r.name))
                single[w].add((r.p,r.name))
            for a,b,cut in zip(r.words,r.words[1:],r.cuts):
                if a and b and cut in ('.',','):fragments[a+b].add((r.p,r.name))
    return fragments,single,words
z,z1,_=material('ZL')
i,i1,voc=material('IT')
both={s:z.get(s,set())&ls for s,ls in i.items()}
b1={s:z1.get(s,set())&ls for s,ls in i1.items()}
reserved={a+b for _,_,a,b in queries}
def counts(rows):
    n=len(rows)
    return (n,sum(x for x,y in rows),sum(y for x,y in rows))
print('Показаны N разных последовательностей, совпало на иной странице в обеих редакциях, из них как одно слово в обеих.')
for _,_,a,b in queries:
    s=a+b;k=len(a)
    prefixes=defaultdict(set)
    for w,locs in i.items():
        if len(w)>k:prefixes[w[:k]].update(locs)
    prefixset={u for u,ls in prefixes.items() if len(ls)<=10}
    print(s,'частота префикса',len(prefixes[a]),'ZL',sorted(z.get(s,())),'IT',sorted(i.get(s,())),'слитно обе',sorted(b1.get(s,())))
    data={}
    for w,ls in i.items():
        if w in reserved or len(w)!=len(s) or w[:k] not in prefixset:continue
        # Один представитель на строку букв. Провенанс — первая по алфавиту страница.
        p=min(ls)[0]
        data[w]=(any(h!=p for h,_ in both[w]),any(h!=p for h,_ in b1.get(w,())))
    print('  Все окончания',counts(list(data.values())))
    selected={w:v for w,v in data.items() if w.endswith(b)}
    print('  То же окончание',counts(list(selected.values())),'примеры',[w for w in selected if selected[w][0]][:6])
    for seen in [True,False]:
        made=[u+b for u in sorted(prefixset) if (u in voc)==seen and u+b not in reserved]
        print('  Замена начала, встречается отдельно',seen,'включая все страницы',
              counts([(bool(both.get(w)),bool(b1.get(w))) for w in made]),
              'примеры слитных',[w for w in made if b1.get(w)][:10])
print('\nРазведочная проверка. Если разрешить одну замену, вставку или удаление в цельной группе')
def near(u,v):
    if len(u)>len(v):return near(v,u)
    if len(u)==len(v):return sum(x!=y for x,y in zip(u,v))<=1
    return len(u)+1==len(v) and any(u==v[:k]+v[k+1:] for k in range(len(v)))
for _,_,a,b in queries:
    s=a+b
    print(s,sorted((w,l) for w,locs in b1.items() if near(s,w) for _,l in locs))
    print('  Все цельные такой длины с тем же окончанием',
          sorted((w,l) for w,locs in b1.items() if len(w)==len(s) and w.endswith(b) for _,l in locs))
