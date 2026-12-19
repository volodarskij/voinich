"""Diagnostic with QOT withheld, without a required LK or available QOT."""
from test_rows import *
from math import comb

def count(words):
    tails={p:ends for p,ends in split(words).items() if len(ends)>=5}
    following=defaultdict(list)
    for ot in sorted(tails):
        for i in range(1,len(ot)):
            following[ot[:i]].append(ot)
    totals=Counter()
    for qok in sorted(tails):
        for i in range(1,len(qok)-1):
            q,ok=qok[:i],qok[i:]
            if ok not in tails:continue
            both=tails[qok]&tails[ok]
            if len(both)<5:continue
            for j in range(1,len(ok)):
                o,k=ok[:j],ok[j:]
                if k not in tails:continue
                shared=both&tails[k]
                if len(shared)<5:continue
                for ot in following[o]:
                    qot=q+ot
                    if len({k,ok,qok,ot,qot})!=5:continue
                    train=shared&tails[ot]
                    if len(train)<5:continue
                    hits=sum(qot+s in words for s in train)
                    for n in range(6):
                        totals[n]+=comb(hits,n)*comb(len(train)-hits,5-n)
    return [totals[n] for n in range(6)]

if __name__=='__main__':
    bank,_=load()
    small={w for ws in bank.values() for w in ws}
    full=small|set(re.findall('[a-z]+',check.normalize((ROOT/'../../data/ref/latin.txt').read_text())))
    rows=[]
    for words in [small,full]:
        weights=count(words)
        print(len(words),weights,sum(weights))
        rows.append([len(words),*weights,sum(weights)])
    tsv('hidden_qot.tsv','bank hit0 hit1 hit2 hit3 hit4 hit5 all',rows)
