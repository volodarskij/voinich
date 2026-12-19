from pathlib import Path
import sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent))
from source import read,write,Counter,defaultdict
import random
rng=random.Random(236421)
T=[a for a in read() if a.kind[0]=='P']
rng.shuffle(T)
ids=rng.sample(range(65536),len(T))
C={a.name:f'{v:04X}' for a,v in zip(T,ids)}
def body(a):
    s=''
    for i,w in enumerate(a.words):
        if i:s+=a.cuts[i-1] if a.cuts[i-1] in ('.',',') else '#'
        s+=w or '#'
    return s
write(B/'packet/book.tsv',[dict(code=C[a.name],text=body(a)) for a in T])
write(B/'lines.tsv',[dict(code=C[a.name],name=a.name) for a in T])
def ok(u,v):return 3<=len(u)<=6 and 3<=len(v)<=6 and 8<=len(u)+len(v)<=11
vocab=Counter(w for r in T for w in r.words if w)
S=[]; N=[];D=defaultdict(list)
for r in T:
 for j,w in enumerate(r.words):
    if 3<=len(w)<=6:D[r.p].append((r,w))
    for k in range(3,len(w)-2):
        u,v=w[:k],w[k:]
        if ok(u,v) and u in vocab and v in vocab:N.append((r,u,v))
    if j<len(r.cuts) and r.cuts[j] in ('.',',') and ok(w,r.words[j+1]):S.append((r,w,r.words[j+1]))
W=sum(D.values(),[]);R=[]
def add(arm,u,v,r=None,err=False):
    a,b=u,v
    if err:
        switch=dict([pair for x,y in ['ao','kt','rs','fp','ly','de','in'] for pair in [(x,y),(y,x)]])
        i=rng.choice([j for j,x in enumerate(u+v) if x in switch])
        s=u+v;s=s[:i]+switch[s[i]]+s[i+1:];a,b=s[:len(u)],s[len(u):]
    R.append(dict(mode=arm,one=a,two=b,error=int(err),old=u+' '+v,target=C[r.name] if r else '-',name=r.name if r else '-'))
for arm,A in [('A',S),('B',N)]:
 print(arm,'sources',len(A),len(set(r.name for r,u,v in A)))
 assert all(any(c in 'aoktrs fplydein' for c in u+v) for r,u,v in A)
 for i,(r,u,v) in enumerate(rng.sample(A,48)):add(arm,u,v,r,i>=32)
for i in range(48):
 while True:
    r,u=rng.choice(W);s,v=rng.choice(W)
    if r.p!=s.p and ok(u,v):break
 add('C',u,v)
 while True:
    r,u,t=rng.choice(S)
    choices=[v for s,v in D[r.p] if s.name!=r.name and v[0]==t[0] and ok(u,v)]
    if choices:break
 add('D',u,rng.choice(choices))
for u,v in [('aror','sheey'),('otcheo','daiin'),('oteeeon','oiil')]:add('MS',u,v)
rng.shuffle(R)
for i,a in enumerate(R):a.update(id='Q%03d'%(1+i))
write(B/'truth.tsv',R)
write(B/'packet/query.tsv',[dict(id=a['id'],one=a['one'],two=a['two']) for a in R])
