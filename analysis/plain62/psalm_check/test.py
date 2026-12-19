"""Enumerate all retained symbol subsets on a small set of checks."""
from run import matches, TARGET, D
import random,itertools,csv
def brute(s):
    out=set()
    for alphabet in itertools.combinations(sorted(set(s)),9):
        pos=[j for j,c in enumerate(s) if c in alphabet]
        for j in range(len(pos)-18):
            part=pos[j:j+19]
            key=dict(zip(TARGET,[s[t] for t in part]))
            if len(set(key.values()))!=9 or any(key[c]!=s[t] for c,t in zip(TARGET,part)):continue
            extra=int(j+19<len(pos) and s[pos[j+19]]==key['i'])
            out.add((part[0],part[-1],''.join(key[c] for c in 'deusmrpic'),extra))
    return out
rng=random.Random(631)
with (D/'keys.tsv').open() as f:
    s=next(csv.DictReader(f,delimiter='\t'))['span']
cases=[s+'e',TARGET,TARGET[:19],TARGET[::-1]]
for _ in range(25):
    t=''.join(''.join(rng.choices('xyz',k=rng.randrange(4)))+x for x in TARGET)
    cases.extend([t,t.replace('u','x',1)])
got=[set() for _ in cases]
for j,a,b,key,ok,*_ in matches([(t,) for t in cases]):got[j].add((a,b,key,ok))
for i,t in enumerate(cases):assert got[i]==brute(t)
assert len(got[0])==8 and len(got[1])==1
print('Full subset checks',len(cases))
