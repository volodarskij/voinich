"""Separate scoring of the first twelve words and unmasking of the centers."""
from collections import Counter, defaultdict
from itertools import product
from corpus import corpus, write, read, HERE, basic
from discover import ms
import sys

FAMILIES = {
    "first": ((0,), (1,2,3,4,5,6)),
    "right": (tuple(range(6)),(1,2,3,4,5,6)),
    "both": (tuple(range(3,9)),(-3,-2,-1,1,2,3))
}
def trials(pairs):
    groups=defaultdict(set)
    for a,b in sorted(pairs):groups[ms(a),ms(b)].add((a,b))
    for group,edges in sorted(groups.items()):
        left=sorted({a for a,_ in edges})
        right=sorted({b for _,b in edges})
        for a,b in product(left,right):
            yield ("selected" if (a,b) in edges else "crossed"),a,b

def signature(v,i,deltas):
    return tuple(v[i+d].norm for d in deltas)

def mask(v,i,deltas):
    return " ".join("□" if not j else v[i+j].mark() for j in sorted((*deltas,0)))

def masked(prefix):
    pairs={(r["a"],r["b"]) for r in read(HERE/"pairs.tsv")}
    sig={(k,kind): [(i,signature(v,i,deltas)) for i in offsets] for k,v in prefix.items()
            for kind,(offsets,deltas) in FAMILIES.items()}
    out=[]
    stats=defaultdict(Counter)
    for group,a,b in trials(pairs):
        for kind,(offsets,deltas) in FAMILIES.items():
            n=0
            for i,l in sig[a,kind]:
                for j,r in sig[b,kind]:
                    s=(l[0]==r[0])+(l[1]==r[1])+(l[2]==r[2])+(l[3]==r[3])+(l[4]==r[4])+(l[5]==r[5])
                    if s>=5:
                        out.append([kind,group,a,b,i+1,j+1,s,mask(prefix[a],i,deltas),mask(prefix[b],j,deltas)])
                        n+=1
            for label in ("all",ms(a)+"+"+ms(b)):
                c=stats[kind,group,label]
                c.update(pairs=1,positions=len(offsets)**2,passing_pairs=int(n>0),passing=n)
    write("blind.tsv","test group a b i j score context_a context_b",out)
    fields="pairs positions passing_pairs passing".split()
    write("blind_counts.tsv","test group manuscripts "+" ".join(fields),
          ([*key,*[v[k] for k in fields]] for key,v in sorted(stats.items())))
    for key,v in sorted(stats.items()):
        if key[-1] in ("all","b4+w1"):print(key,v)

def annotation(t):
    return [t.loc,int(t.first),t.expanded,t.base,t.flags]

def letter(a,b):
    if not a or not b or a==b:return ""
    if a[1:]==b:return "a+"
    if b[1:]==a:return "b+"
    return ""

def reveal(prefix):
    out=[]
    stats=defaultdict(Counter)
    for row in read(HERE/"blind.tsv"):
        kind,group,a,b,i,j,s,left,right=row.values()
        i=int(i)-1
        j=int(j)-1
        u,v=prefix[a][i],prefix[b][j]
        assert mask(prefix[a],i,FAMILIES[kind][1])==left
        assert mask(prefix[b],j,FAMILIES[kind][1])==right
        equal=u.norm==v.norm
        same=basic(u.expanded)==basic(v.expanded)
        first_shift=u.first!=v.first
        abbr_shift=("ex" in u.flags)!=("ex" in v.flags)
        missing=("missing" in u.flags)!=("missing" in v.flags)
        delta=letter(basic(u.base),basic(v.base))
        out.append([*row.values(), *annotation(u),*annotation(v),int(equal),int(same),int(first_shift),
                    int(abbr_shift),int(missing),delta])
        for label in ("all",ms(a)+"+"+ms(b)):
            stats[kind,group,label].update(n=1,same_norm=int(equal),same_reading=int(same),line_shift=int(first_shift),
                        match_shift=int(first_shift and equal),abbr_shift=int(abbr_shift),
                        abbr_same_reading=int(abbr_shift and same),initial_delta=int(bool(delta)),
                        delta_missing=int(bool(delta) and missing),missing=int(missing))
    write("open.tsv","test group a b i j score context_a context_b loc_a first_a expanded_a base_a flags_a loc_b first_b expanded_b base_b flags_b equal_norm equal_reading line_shift ex_shift missing_shift initial_delta",out)
    fields="n same_norm same_reading line_shift match_shift abbr_shift abbr_same_reading initial_delta delta_missing missing".split()
    write("open_counts.tsv","test group manuscripts "+" ".join(fields),
          ([*key,*[v[k] for k in fields]] for key,v in sorted(stats.items())))
    for key,v in sorted(stats.items()):
        if key[-1] in ("all","b4+w1"):print(key,v)

if __name__=="__main__":
    prefix={k:v[:12] for k,v in corpus().items()}
    mode=sys.argv[1]
    if mode=="blind":masked(prefix)
    elif mode=="open":reveal(prefix)
    else: raise SystemExit("use blind or open")
