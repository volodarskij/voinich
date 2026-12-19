"""Uniform reassignment of the next symbol within each length, offset and history."""
from spectrum import maxgrid
from source import *
import random
from itertools import chain
def scramble(data,k,rng):
    by=defaultdict(list)
    for w in data:by[len(w)].append(w)
    result=[]
    for n,words in by.items():
        new=[()]*len(words)
        for j in range(n):
            bags=defaultdict(list)
            for w in words: bags[w[max(0,j-k):j]].append(w[j])
            for seq in bags.values():
                if len(seq)>1:rng.shuffle(seq)
            new=[w+(bags[w[max(0,j-k):j]].pop(),) for w in new]
        result.extend(new)
    return result
def moments(data,k):
    return Counter((len(w),j,w[max(0,j-k):j+1]) for w in data for j in range(len(w)))
def metrics(words):
    c=Counter(words)
    cells=(('e','y'),('e','d','y'),('ee','y'),('ee','d','y'),('y',))
    other=(('y',),('a','r'),('a','l'),('a','in'),('a','iin'))
    def cover(s):
        return len({w[:-1] for w in c if len(w)>1 and w[-1]=='y' and all(w[:-1]+t in c for t in s)})
    return [len(c),sum(n==1 for n in c.values()),cover(cells),cover(other),maxgrid(c)[0],maxgrid(c,2)[0],maxgrid(c,1,False,True)[0]]
if __name__=='__main__':
    words=original()
    obs=metrics(words)
    records=[['original',0,*obs]]
    print('types, singletons, e-set, a-set, max, maxTwice, backwards',flush=True)
    print('original',obs,flush=True)
    for k in range(4):
        rng=random.Random(55086+k)
        sample=[]
        for i in range(99):
            m=scramble(words,k,rng)
            if i<2:assert moments(words,k)==moments(m,k)
            v=metrics(m)
            sample.append(v)
            records.append([k,i,*v])
        print(k,'mean',*[round(sum(x)/len(x),2) for x in zip(*sample)],flush=True)
        print(k,'ge',*[sum(n>=t for n in x) for t,x in zip(obs,zip(*sample))],flush=True)
        print(k,'range',*[(min(x),max(x)) for x in zip(*sample)],flush=True)
    write('markov.tsv','order trial types singleton_types E A max5 two_each max5_back',records)
