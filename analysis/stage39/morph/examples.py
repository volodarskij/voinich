"""Counts by side and stem family, with example IVTFF loci."""
from experiment import collect,save,K,defaultdict
from collections import Counter
out=[('book','side','Q','L','H','I','family','N','k0','k1','k2','k3','first_examples')]
for book in ('ZL','IT'):
    sides=defaultdict(list)
    for x in collect(book,False): sides[x.side].append(x)
    for side,items in sides.items():
        first=items[0]
        meta=[v for _,v in first.features[0]]
        for name,f in [('d',lambda b:b=='d'),('ending_not_d',lambda b:b[-1:]!='d'),('qok',lambda b:b=='qok')]:
            selected=[x for x in items if f(x.stem)]
            c=Counter(x.k for x in selected)
            examples=' '.join(f'{x.line}/{x.index+1}={x.stem}a{"i"*x.k}n' for x in selected[:5])
            out.append((book,side,first.q,*meta,name,len(selected),*[c[i] for i in range(K)],examples))
save('examples',out)
