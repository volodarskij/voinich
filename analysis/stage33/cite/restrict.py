from pathlib import Path
import sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent))
from source import read,load,write,Counter,defaultdict
import random
rng=random.Random(222101)
def index(ed):
    I=defaultdict(set)
    for r in read(ed,join=True):
        if r.kind[0]=='P':
            for w in r.words:
                if w:I[w].add(r.name)
    return I
Z=index('ZL');I=index('IT')
def one(u,v,both=True):
    z=Z.get(u+v,set())
    return next(iter(z)) if len(z)==1 and (not both or z==I.get(u+v,set())) else '-'
def report(method,cases):
    cases=list(cases)
    for both in [True,False]:
        counts=Counter()
        for u,v,addr in cases:
            a=one(u,v,both)
            counts['abstain' if a=='-' else 'correct' if a==addr else 'wrong']+=1
        print(method,'both' if both else 'ZL',len(cases),counts)
def ok(u,v):return 3<=len(u)<=6 and 3<=len(v)<=6 and 8<=len(u)+len(v)<=11
T=load(B/'truth.tsv')
for c in 'ABCD':
 report('blind-'+c,[(r['one'],r['two'],r['name']) for r in T if r['mode']==c])
for r in T:
 if r['mode']=='MS':print('MS',r['id'],r['old'],one(r['one'],r['two']))
seen={r['name'] for r in T}
R=[r for r in read() if r.kind[0]=='P']
vocab=set(w for r in R for w in r.words if w)
S=[]; N=[];D=defaultdict(list); H=defaultdict(list)
for r in R:
 for j,w in enumerate(r.words):
    if 3<=len(w)<=6:D[r.p].append((r,w))
    for k in range(3,len(w)-2):
        u,v=w[:k],w[k:]
        if ok(u,v) and r.name not in seen:
            N.append((u,v,r.name))
            H[len(u),len(v),u[-1],v[0]].append((u,v,r.name))
    if j<len(r.cuts) and r.cuts[j] in ('.',',') and ok(w,r.words[j+1]):S.append((r,w,r.words[j+1]))
W=sum(D.values(),[])
known=[z for z in N if z[0] in vocab and z[1] in vocab]
unknown=[z for z in N if z[0] not in vocab or z[1] not in vocab]
report('new-B',known);report('unknown',unknown)
report('copy-no-intent',[(u,v,'-') for u,v,r in N])
generated=[]
old={(r['one'],r['two']) for r in T}
for cm in 'CDE':
 c=[]
 while len(c)<10000:
    if cm=='C':
        r,u=rng.choice(W);s,v=rng.choice(W)
        if r.p==s.p or not ok(u,v):continue
    elif cm=='D':
        r,u,t=rng.choice(S)
        choices=[v for s,v in D[r.p] if s.name!=r.name and v[0]==t[0] and ok(u,v)]
        if not choices:continue
        v=rng.choice(choices)
    else:
        u,t,r=rng.choice(N);a,v,s=rng.choice(H[len(u),len(t),u[-1],t[0]])
        if r==s:continue
    if (u,v) in old:continue
    c.append((u,v,'-'))
 report('new-'+cm,c);print('types',len(set(c)))
 report('unique-'+cm,sorted(set(c)))
 for u,v,_ in c:
    a=one(u,v)
    if a!='-':generated.append(dict(group=cm,one=u,two=v,hit=a))
write(B/'false.tsv',generated)
print('most common',Counter((a['group'],a['one'],a['two'],a['hit']) for a in generated).most_common(10))
# Strong control requiring BOTH source forms to change and no split inside a bench.
def indivisible(u,v):
    return not any(u.endswith(a) and v.startswith(b) for word in ('ch','sh','cth','ckh','cph','cfh') for a,b in [(word[:j],word[j:]) for j in range(1,len(word))])
def strict():
 c=[]
 while len(c)<10000:
    u,t,r=rng.choice(N);a,v,s=rng.choice(H[len(u),len(t),u[-1],t[0]])
    if r==s or u==a or v==t or (u,v) in old:continue
    if not all(indivisible(x,y) for x,y in [(u,t),(a,v),(u,v)]):continue
    c.append((u,v,'-'))
 report('E-strict',c);report('E-strict types',sorted(set(c)))
strict()
for u,v in [('aror','sheey'),('oror','sheey'),('otcheo','daiin'),('oteeeon','oiil')]:
 for index in [Z,I]:
    for strictness in [1,2,3]:
        L=[w for w in index if w.startswith(u) and w!=u+v and 3<=len(w)-len(u)<=6 and (strictness<=1 or len(w)==len(u+v)) and (strictness<=2 or w[len(u)]==v[0])]
        R=[w for w in index if w.endswith(v) and w!=u+v and 3<=len(w)-len(v)<=6 and (strictness<=1 or len(w)==len(u+v)) and (strictness<=2 or w[-len(v)-1]==u[-1])]
        print(u,v,'ZL' if index is Z else 'IT',strictness,len(L),len(R),sorted(L)[:6],sorted(R)[:6])
