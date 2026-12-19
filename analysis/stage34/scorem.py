from source import *
T=B/'imitate'
ref=load(T/'key.tsv')
answers=load(T/'reader/answer.tsv')
A={(r['book'],r['num']):r for r in answers}
assert len(A)==len(ref)==len(answers)
L=[]
for d in ref:
 a=A[d['book'],d['num']];pos=d['id']!='-'
 right=pos and a['id']==d['id']
 sent=a['id']!='-'
 L.append(dict(**d,pred=a['id'],expanded=a['e'],given=int(sent),address=int(right),both=int(right and a['e']==d['e'])))
write(T/'graded.tsv',L)
rows=[]
for method in ('r','in','mixed','shift','copy','query'):
 for flawed in [-1,0,1]:
  sub=[r for r in L if r['method']==method and (flawed<0 or int(int(r['batch'])>=4)==flawed)]
  if not sub:continue
  rows.append(dict(method=method,mutation=flawed,n=len(sub),**{k:sum(r[k] for r in sub) for k in ['given','address','both']}))
write(T/'score.tsv',rows)
def entropy(items):
 c=Counter(items)
 return -sum(t/len(items)*math.log2(t/len(items)) for t in c.values())
out=[]
for method in ('r','in','mixed'):
 z=[r for r in L if r['method']==method]
 tgt=[(r['id'],r['e']) for r in z]
 n=len(tgt);ok=sum(r['both'] for r in z)
 # Conditional on rejection, entropy is at most log2(number of rejected observations).
 assert all(r['both']==r['given'] for r in z)
 out.append(dict(method=method,n=n,correct=ok,unique=len(set(tgt)),entropy=round(entropy(tgt),4),lower=round(entropy(tgt)-(n-ok)/n*math.log2(n-ok),4)))
write(T/'info.tsv',out)
