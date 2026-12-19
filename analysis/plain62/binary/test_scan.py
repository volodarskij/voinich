"""Cross-check packed candidate filtering by direct key fitting."""
from search import HERE, probe, EVA
import random, subprocess

rng=random.Random(7462)
queries=[''.join(rng.choices('01',k=100)) for _ in range(129)]
rows=[''.join(rng.choices(EVA,k=n)) for n in [1,39,40,59,60,78,101]]
for i in [0,63,64,127,128]:
    seq=probe(queries[i],rng)
    rows.extend(['aai'+seq,seq[:40],seq[:50],seq[:45]+'a'*55])
data=str(len(queries))+'\n'+'\n'.join(queries)+'\n0 '+str(len(rows))+'\n'+'\n'.join(rows)+'\n'
lines=subprocess.check_output([HERE/'scanner'],input=data,text=True).splitlines()
observed=sorted(tuple(map(int,x.split()[2:])) for x in lines[:-1])
expected=[];best=held=0
for i,row in enumerate(rows):
    for j in range(len(row)):
        for k,bits in enumerate(queries):
            mapping={};mx=0
            for c,b in zip(row[j:],bits):
                if c in mapping and mapping[c]!=b:break
                mapping[c]=b
                mx+=1
                if mx in [40,60]:expected.append((i,j,k,mx))
                if mx==60 and set(row[j+40:j+60])<=set(row[j:j+40]):held+=1
            best=max(best,mx)
assert observed==sorted(expected)
assert list(map(int,lines[-1].split()[5:7]))==[held,best]
print('OK',sum(map(len,rows))*len(queries),'comparisons')
