"""Measure how much of the overlap survives within-length Markov shuffles."""
from shared import *
from cores import pairs,boxes
from markov import scramble,moments
import random

def units(w):return tuple(re.findall('c[ktpf]h|[cs]h|i{1,3}n|ee+|.',w))
def metrics(data):
    pool=set(data)
    lookup=pairs(pool,False)
    e,a=[set(map(units,ss)) for ss in (SUF,ALT)]
    E={p for p,v in lookup.items() if v>=e}
    Z={p for p,v in lookup.items() if v>=a}
    H=E&Z
    link=lambda x:{p for p in H if p+units(x) in Z}
    d,b,l=map(link,('ed','eed','e'))
    full=(len(E)>=14 and len(Z)>=36 and len(H)>=8 and len(d)>=5 and
          len(d&b)>=2 and len(d&l)>=1 and len((d&b)|(d&l))>=3)
    roots=list(map(units,'ch sh k lk ok qok ot qot'.split()))
    five=list(map(units,'ch sh ok qok ot'.split()))
    tails=lambda stems:set.intersection(*(lookup.get(p,set()) for p in stems))
    # Other boxes may have coincident word forms. Count them as a relaxed control.
    any8=int(next(boxes(lookup,8,22),None) is not None)
    all22=tails(roots)
    same=sum(p+s in pool for p in roots for s in FIXED)
    same234=sum(w in pool for w in OVER)
    return [len(E),len(Z),len(H),len(d),len(d&b),len(d&l),int(full),len(all22),len(tails(five)),any8,same,same234]

if __name__=='__main__':
    data=original()
    FIXED={units(r['ending']) for r in csv.DictReader((B/'rectangles.tsv').open(),delimiter='\t') if r['rows']=='8'}
    OVER={units(r['word']) for r in csv.DictReader((B/'cells.tsv').open(),delimiter='\t')}
    obs=metrics(data)
    assert obs==[14,36,8,5,2,1,1,22,31,1,176,234],obs
    stats=[['orig',0,*obs]]
    print('E A both ed ed_eed ed_e complete tails8 tails5 any8_22 n176 n234')
    print('original',obs)
    for k in range(4):
        rng=random.Random(55086+k)
        sample=[]
        for i in range(199):
            m=scramble(data,k,rng)
            if i<2:assert moments(data,k)==moments(m,k)
            v=metrics(m)
            sample.append(v)
            stats.append([k,i,*v])
        print(k,'mean',*[round(sum(x)/len(x),2) for x in zip(*sample)],flush=True)
        print(k,'ge',*[sum(n>=t for n in x) for t,x in zip(obs,zip(*sample))],flush=True)
        print(k,'range',*[(min(x),max(x)) for x in zip(*sample)],flush=True)
    write('shuffle.tsv','order trial E A both ed ed_eed ed_e complete tails8 tails5 any8_22 n176 n234',stats)
