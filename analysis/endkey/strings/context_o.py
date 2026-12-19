"""Give the second O a fresh nonempty output, shared across the new columns."""
from probes import *
from bisect import bisect_left

def lookup(c):
    words=sorted(c)
    @lru_cache(maxsize=50000)
    def fill(h,r):
        return frozenset(w[len(h):-len(r)] for w in words[bisect_left(words,h):bisect_left(words,h+'{')]
                         if len(w)>len(h)+len(r) and w.endswith(r))
    return fill

def main():
    c=banks()
    fill=lookup(c)
    count=Counter();ex=defaultdict(list);hist=Counter()
    def hit(mode,vals,x):
        key=mode,int(len(set(vals))==8)
        count[key]+=1
        if len(ex[key])<4:ex[key].append([*vals,x])
    n=0
    add=[]
    with gzip.open(B/'cores.txt.gz','rt') as f:
        for line in f:
            q,o,k,t,e,b,d,y=line.split()
            r=d+y
            for u,v in ((k,t),(t,k)):
                vals=(q,o,u,v,e,b,d,y)
                p=q+o+u
                n+=1
                if b==e+e or e==b+b:hit('ee_twice',vals,'')
                v1=fill(p+e,r); v2=fill(p+b,r)
                if v1 and v2:hit('each_its_own',vals,'')
                xs=sorted(v1&v2)
                if xs:hit('shared_qok_key',vals,xs[0])
                for x in xs:
                    assert x!=o
                    hit('shared_qok',vals,x)
                    hist[x]+=1
                    starts=(p,o+u,q+o+v,o+v)
                    words=[w+z for w in starts for z in [y,e+y,b+y,e+d+y,b+d+y,e+x+d+y,b+x+d+y]]
                    flags=[all(w in c for w in words[j*7:j*7+7]) for j in range(4)]
                    if flags[1]:hit('plus_ok',vals,x)
                    if flags[2]:hit('plus_qot',vals,x)
                    if all(flags):
                        hit('all_28',vals,x)
                        for a1,b1 in ((e,b),(b,e)):
                            distinct=(q,o,u,v,a1,b1,d,y)
                            key=dict(zip(SIGNS,distinct))
                            probes=['qokeeo','okeeo','qoteeo','oteeo','qokeed','okeed','qoteed','oteed','keedy','ykeey','qoeey','qoeedy','keey','kedy']
                            pwords=[dec(w,key) for w in probes]
                            alt=[dec(w[:-1],key)+x for w in probes[:4]]
                            add.append([*distinct,x,*[int(w in c) for w in pwords+alt]])
                        if all(c[w]&4 for w in words):hit('attested_28',vals,x)
                        if all(c[w]&8 for w in words):hit('medieval_28',vals,x)
                        if all(w+z+x in c for w in starts for z in (e,b)):hit('plus_eo_eeo_X',vals,x)
                        if all(w+z+o in c for w in starts for z in (e,b)):hit('plus_eo_eeo_O',vals,x)
                        if all(w+b+o in c or w+e+o in c for w in starts):hit('plus_one_eo_O',vals,x)
                        if all(w+b+x in c or w+e+x in c for w in starts):hit('plus_one_eo_X',vals,x)
                        if all(w+z+x+y in c for w in starts for z in (e,b)):hit('plus_eoy_X',vals,x)
                        if all(w+z+d in c for w in starts for z in (e,b)):hit('plus_ed',vals,x)
    print('oriented starts, unoriented e ee',n)
    for m in ['ee_twice','each_its_own','shared_qok_key','shared_qok','plus_ok','plus_qot','all_28','attested_28','medieval_28','plus_eo_eeo_X','plus_eo_eeo_O','plus_one_eo_X','plus_one_eo_O','plus_eoy_X','plus_ed']:
        print(m,'relaxed',count[m,0]+count[m,1],'eight distinct',count[m,1])
    write('fresh_keys.tsv','q o k t e ee d y X '+' '.join(probes)+' '+' '.join(w+'_X' for w in probes[:4]),add)
    print('survival on new forms',list(zip(probes+[w+'_X' for w in probes[:4]],map(sum,list(zip(*add))[9:]))))
    print('insertions',len(hist),hist.most_common(20))
    write('fresh.tsv','test eight_distinct q o k t e ee d y X',[[m,i,*row] for (m,i),vals in sorted(ex.items()) for row in vals])
if __name__=='__main__':main()
