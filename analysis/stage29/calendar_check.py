from iv import read
from paths import save
from collections import defaultdict,Counter
from itertools import combinations
def compare(book,kind,groups):
    for i,(l,r) in enumerate(zip(groups,list(groups)[1:])):
        rest=set().union(*(w for s,w in groups.items() if s not in [l,r]))
        unique=groups[l]&groups[r]-rest
        mock='zz_hidden_name_1'
        assert mock not in rest and ((groups[l]|{mock})&(groups[r]|{mock})-rest)==unique|{mock}
        yield dict(book=book,kind=kind,left=l,right=r,matched=int(i in (1,3)),
                count=len(unique),tokens=' '.join(sorted(unique)))
if __name__=='__main__':
    out=[]
    for ed in ('ZL','IT'):
        for kind in ('Lz','Cc','both'):
            pages=defaultdict(set)
            for r in read(ed):
                if r.ill=='Z' and r.kind in (('Lz','Cc') if kind=='both' else (kind,)):
                    pages[r.p].update(w for w in r.words if w)
            assert list(pages)[:5]==['f70v2','f70v1','f71r','f71v','f72r1'] and len(pages)==12
            out+=list(compare(ed,kind,pages))
    save('calendar.tsv',out)
