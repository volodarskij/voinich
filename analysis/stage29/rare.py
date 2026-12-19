from iv import read
from paths import save
from collections import defaultdict
from itertools import combinations
def candidate(book,join=False,outer=True):
    allwords=defaultdict(list)
    pages={}
    for r in read(book,join):
        if r.kind=='Cc' and r.ill=='Z':pages.setdefault(r.p,r.name)
        for w in r.words:
            if w:allwords[w].append((r.p,r.name))
    words=defaultdict(set)
    for w,L in allwords.items():
        if len(L)!=2:continue
        (a,x),(b,y)=L
        if a==b or not all(t in pages for t in [a,b]):continue
        if not outer or (x==pages[a] and y==pages[b]):words[a,b].add(w)
    return words,pages
def near(a,b):
    if a==b:return False
    if len(b)<len(a):a,b=b,a
    if len(a)==len(b):return sum(c!=d for c,d in zip(a,b))==1
    return len(b)==len(a)+1 and any(a==b[:i]+b[i+1:] for i in range(len(b)))
if __name__=='__main__':
    out=[]
    for outer in [True,False]:
        z,panels=candidate('ZL',False,outer)
        y,_=candidate('ZL',True,outer)
        it,_=candidate('IT',False,outer)
        for (i,a),(j,b) in combinations(enumerate(panels),2):
            k=(a,b)
            out.append(dict(outer=int(outer),left=a,right=b,dist=j-i,twins=int(i in (1,3) and j==i+1),
                     ZL=' '.join(sorted(z[k])),IT=' '.join(sorted(it[k])),both=' '.join(sorted(z[k]&it[k])),
                     plus=' '.join(sorted(z[k]&it[k]&y[k]))))
    save('rare.tsv',out)
    neighbors=[]
    for ed in ('ZL','IT'):
        for r in read(ed):
            for i,w in enumerate(r.words,1):
                if near(w,'okeodaly'):
                    neighbors.append(dict(edition=ed,locus=r.name,kind=r.kind,section=r.ill,word=i,form=w))
    save('neighbors.tsv',neighbors)
