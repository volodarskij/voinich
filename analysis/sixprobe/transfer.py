"""Test any four prefixes and extend all near readings outside the grid."""
from report import load, matrix, prefixes, endings, near, rectangle, tsv
from grid import LEX, check, Counter, defaultdict, json, combinations
from itertools import product


def free_starts(words, n, min_length=1):
    """Maximise the size of the suffix intersection of n distinct arbitrary prefixes."""
    tails=defaultdict(set)
    for w in words:
        for i in range(min_length,len(w)):
            tails[w[:i]].add(w[i:])
    items=sorted(tails,key=lambda p:(-len(tails[p]),p))
    best=(0,(),())
    def search(chosen,shared,rest):
        nonlocal best
        if len(chosen)==n:
            if len(shared)>best[0]:
                best=(len(shared),chosen,tuple(sorted(shared)))
            return
        for i,p in enumerate(rest):
            if len(tails[p])<=best[0] or len(rest)-i < n-len(chosen):
                break
            s=tails[p] if not chosen else shared & tails[p]
            if len(s)<=best[0]:
                continue
            if len(chosen)+1==n:
                search(chosen+(p,),s,[])
                continue
            keep=[]
            for j in range(i+1,len(rest)):
                x=rest[j]
                if len(tails[x])<=best[0]: break
                if len(s & tails[x])>best[0]:
                    keep.append(x)
            if len(keep)+len(chosen)+1>=n:
                search(chosen+(p,),s,keep)
    search((),None,items)
    return best


def main():
    bank,counts=load()
    lat=Counter(w for words in bank.values() for w in words)
    stats=[]
    for source,d in [('Latin',lat),('open56',counts[0]+counts[1])]:
        for m in [1,2]:
            for n in [2,4]:
                score,p,t=free_starts(d,n,m)
                assert all(a+b in d for a in p for b in t)
                stats.append([source,m,n,score,','.join(p),','.join(t)])
                print(source,m,n,score,p,flush=True)
    tsv('free.tsv','collection min_prefix_length prefix_count shared prefixes suffixes',stats)
    obs=Counter(w for p in json.loads((LEX / check.P).read_text()) for w in check.flat(check.rows(p)))
    table={p+s for p in prefixes(('q','o','k','t')) for s in endings(('e','ee','d','y'))}
    base=sorted(near(lat,rectangle(lat,2)),reverse=True)
    summary=[]
    forecast=[]
    for n,h,z in base:
        if n<13: break
        for (k,t),(a,b) in product((h[2:],h[2:][::-1]),(z[:2],z[:2][::-1])):
            out=(h[0],h[1],k,t,a,b,z[2],z[3])
            key=dict(zip(('q','o','k','t','e','ee','d','y'),out))
            ident=len(summary)+1
            r=[]
            for w in sorted(obs,key=lambda w:(-obs[w],w)):
                if not set(w)<=key.keys():continue
                dec=''.join(key[i] for i in w)
                r.append((int(check.name(w) in table),check.name(w),obs[w],dec,lat[dec]))
            if n==base[0][0]:
                forecast.extend((ident,*row) for row in r)
            inside=sum(1 for g,w,c,u,f in r if g and f)
            assert inside==n
            other=[(w,c,f) for g,w,c,u,f in r if not g]
            hit=[c for w,c,f in other if f]
            summary.append((ident,n,*out,len(other),len(hit),sum(c for w,c,f in other),sum(hit)))
    tsv('extended.tsv','id hits16 q o k t e ee d y other_types type_hits other_tokens token_hits',summary)
    tsv('predictions.tsv','id grid form manuscript_count predicted Latin_count',forecast)
    for result in summary[:4]:
        print('extension',result)
    print('best outside incl 13/16,14/16',max(summary,key=lambda x:x[-3]))
if __name__=='__main__':
    main()
