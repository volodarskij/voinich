"""Descriptive follow-up. Compare labels and sector paragraphs on f67r2."""
from math import comb
from itertools import product
from test_disk import D,books,write,variants,sizes
import re
def all_words(r):
    # Every explicitly bracketed alternative is expanded and compared at token level.
    # '?' or @ escapes: word excluded from denominator, reported separately.
    s=re.sub('<[^>]*>','',r.raw)
    return [set(variants(w)) for w in re.split(r'[.,]',s)]
def count_words(rs):
    pos=neg=bad=0
    for r in rs:
        for alt in all_words(r):
            if any('?' in v or '@' in v for v in alt): bad+=1
            elif all('i' in v for v in alt):pos+=1
            elif all('i' not in v for v in alt):neg+=1
            else:bad+=1
    return pos,neg,bad
def exact(sizes,k):
    # Toy model. Place k i-bearing words uniformly at random in the observed word slots.
    # Product of generating functions, excluding 0 occupied words in each sector.
    poly=[1]+[0]*k
    for n in sizes:
        poly=[sum(poly[a-b]*comb(n,b) for b in range(1,min(n,a)+1)) for a in range(k+1)]
    return poly[k]/comb(sum(sizes),k)
def run():
    sectors=[];summary=[]
    starts=[13,16,19,23,26,29,32,35,38,41,44,48,52]
    for book,text in books.items():
        pg={i:text[f'f67r2.{i}'] for i in range(1,75)}
        for zone in ['red','Pb','Ls']:
            grp=[]
            for n,(a,b) in enumerate(zip(starts,starts[1:]),start=1):
                ids={'red':[n],'Pb':[i for i in range(a,b) if pg[i].kind=='Pb'],'Ls':[n+51]}[zone]
                rs=[pg[i] for i in ids]
                x,y,z=count_words(rs)
                vals=[max(x) for x in product(*[{q[0] for q in sizes(r.raw)} for r in rs])]
                grp.append(dict(book=book,zone=zone,sector=n,lines=' '.join(map(str,ids)),words_with_i=x,words_without_i=y,unknown=z,maxrun_min=min(vals),maxrun_max=max(vals),text=' / '.join(r.raw for r in rs)))
            sectors.extend(grp)
            k=sum(row['words_with_i'] for row in grp)
            lengths=[row['words_with_i']+row['words_without_i'] for row in grp]
            summary.append(dict(book=book,zone=zone,n_units_with_i=sum(row['words_with_i']>0 for row in grp),n_units=len(grp),n_words_with_i=k,n_known_words=sum(lengths),n_unclear=sum(row['unknown'] for row in grp),p_coverage_if_shuffled=round(exact(lengths,k),5) if zone=='Pb' else ''))
    write(D/'zones.tsv',sectors)
    write(D/'zone_summary.tsv',summary)
if __name__=='__main__':run()
