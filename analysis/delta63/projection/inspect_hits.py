"""Recompute every match and maximal right extension with explicit choices."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *
from check import inspect
def possible_length(word,candidate,seed):
    # Start with exactly the observed seed. For each target letter enumerate all
    # positions which could encode it, permanently suppressing anything skipped.
    enc={};dec={}
    # 'word' holds the tail only. A period in the initial mapping fixes a null.
    for c,v in seed.items():
        if v!='.':
            enc[v]=c;dec[c]=v
        else:dec[c]=None
    def rec(t,x,enc,dec):
        if t==len(candidate):return t
        want=candidate[t]
        best=t
        for i in range(x,len(word)):
            ch=word[i]
            if ch in dec:
                if dec[ch]==None:continue
                if dec[ch]==want:return max(best,rec(t+1,i+1,enc,dec))
                return best
            if want not in enc:
                best=max(best,rec(t+1,i+1,enc|{want:ch},dec|{ch:want}))
            dec=dec|{ch:None}
        return best
    return rec(0,0,enc,dec)
def report(v):
    mix=int(v[3:]) if v.startswith('mix') else 0
    data=list(segments('ZL' if mix else v,mix))
    qs=[s for _,_,s,_ in data]
    assert qs==(ROOT/f'corpus/{v}.txt').read_text().splitlines()
    books=(ROOT/'corpus/book.txt').read_text().splitlines()
    names=[r['source'] for r in read_tsv(OUT/'catalog.tsv')]
    raw=read_tsv(OUT/f'{v}.raw.tsv')
    uniq=set()
    stats=list(map(int,(OUT/(v+'.stats')).read_text().split()))
    result=[];columns='page dir entry end book offset length predicted span raw read next_char expected key seed_nulls nulls complete first_full last_full'
    for hit in raw:
        (p,d,i,j,b,y,projection),(n,known)=inspect(hit,qs,books)
        assert (p,d,projection,b,y) not in uniq
        uniq.add((p,d,projection,b,y))
        pg,off,q,loc=data[p]
        q=q[::d];loc=loc[::d]
        last=int(hit['last'])
        t=books[b]
        key=dict(zip(ABC,hit['key']))
        seed={c:key[c] for c in set(q[i:j+1])}
        assert '?' not in seed.values()
        assert 19+possible_length(q[j+1:],t[y+19:y+180],seed)==n,hit
        a=i;r=last
        while a>0 and loc[a-1].rsplit('.',1)[0]==loc[i].rsplit('.',1)[0]:a-=1
        while r+1<len(q) and loc[r+1].rsplit('.',1)[0]==loc[last].rsplit('.',1)[0]:r+=1
        kept=lambda text:all(key[c]=='.' for c in text)
        whole=kept(q[a:i]+q[last+1:r+1])
        nxt=''.join(key[c] for c in q[last+1:last+25] if key[c]!='.')[:8]
        result.append((pg,d,loc[i],loc[last],names[b],y,n,known,last+1-i,q[i:last+1],t[y:y+n],nxt,t[y+n:y+n+8],hit['key'],sum(k=='.' for k in seed.values()),hit['key'].count('.'),int(whole),int(a==i),int(r==last)))
    assert len(uniq)==stats[3] and max((r[6] for r in result),default=0)==stats[4]
    result.sort(key=lambda r:(-r[6],r[15],r))
    tsv(v+'_hits.tsv',columns,result)
    tsv(v+'_top.tsv',columns,result[:100])
    tsv(v+'_strong.tsv',columns,[r for r in result if r[6]>=35])
    tsv(v+'_counts.tsv','class n pairs seed_locations sources',lengths(result))
    print(v,stats,'without nulls',len([r for r in result if not r[15]]),'starts',len({r[1:3] for r in result}),flush=True)
    for r in result[:2]:print(r[:11])
    return stats,result
def lengths(rows):
    for group,f in [('all',lambda r:True),('direct',lambda r:not r[15]),('whole',lambda r:r[16]),('strict',lambda r:r[17] and r[18])]+[(n,lambda r,n=n:r[4].startswith(n+'.')) for n in ('west','heb','recipe','herb','manual')]:
        part=[r for r in rows if f(r)]
        for n in [19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,59]:
            q=[r for r in part if r[6]>=n]
            yield group,n,len(q),len({(r[1],r[2]) for r in q}),len({(r[4],r[5]) for r in q})
def allstats(versions):
    out=[]
    for v in versions:
        vals,rows=report(v)
        def longest(test):return max((r[6] for r in rows if test(r)),default=0)
        out.append((v,*vals,len({r[1:3] for r in rows}),sum(r[6]>=20 for r in rows),sum(r[6]>=24 for r in rows),longest(lambda r:not r[15]),longest(lambda r:r[16]),longest(lambda r:r[17] and r[18])))
    tsv('projection.tsv','input alphabets frames distinct hits longest starts at20 at24 direct whole exact_edges',out)
if __name__=='__main__':allstats(sys.argv[1:] or ['ZL','IT','mix1','mix2','mix3','ZL+'])
