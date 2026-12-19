from bench_edge import *
from scipy.special import expit,logit
from scipy.optimize import minimize
def build(ed,train=False):
 rows=[];freq=Counter()
 for r in read(ed):
  if r.kind!='P0' or train and r.q not in ('M','T'):continue
  for i,w in enumerate(r.words[1:-1],1):
   a,b=r.words[i-1],r.words[i+1];m=re.findall('[cs]h',w)
   if len(m)!=1 or not a or not b or r.cuts[i-1:i+1]!=['.','.']:continue
   stem=re.sub('[cs]h','_',w);y=int(m[0]=='sh')
   keys=[(r.lang,stem.startswith('_')),(r.lang,r.start,stem.startswith('_'),3*i//len(r.words)),(r.lang,stem)]
   for k in keys:
    for q in [None,r.q]:freq[q,k,y]+=1
   rows.append((r.p,r.q,r.name,i,w,keys,y,int(b.startswith('qo'))))
 out=[];tot=Counter()
 for p,q,name,i,w,keys,y,x in rows:
  pr=.5
  for k in keys:
   a,b=[freq[None,k,t]-freq[q,k,t] for t in (0,1)]
   pr=(b+5*pr)/(a+b+5)
  for s in [None,keys[-1]]:
   tot[p,s,0]+=y-pr;tot[p,s,1]+=pr*(1-pr)
  out.append(dict(p=p,q=q,line=name,i=i,w=w,s=keys[-1],y=y,x=x,z=logit(pr)))
 for r in out:
  a,b=[tot[r['p'],None,t]-tot[r['p'],r['s'],t] for t in (0,1)]
  r['z']+=a/(b+3)
 return out
def metrics(rows,coef=None):
 z,y,x=[np.array([r[k] for r in rows]) for k in ['z','y','x']]
 def loss(b):
  u=z+b[0]+b[1]*x
  return (np.logaddexp(0,u)-u*y)/np.log(2)
 if coef is None:return minimize(lambda b:loss(b).sum(),[0.,0.]).x
 for b in [[0,0],base,coef]:
  pred=z+b[0]+b[1]*x
  print(len(rows),sum(x),round(loss(b).mean(),5),sum((pred>=0)==y),sum(((pred>=0)==y)&(x==1)))
for ed in ['ZL','IT']:
 d=build(ed)
 if ed=='ZL':
  tr=build(ed,True);coef=metrics(tr);base=metrics([{**r,'x':0} for r in tr]);print(base,coef)
 print(ed);metrics([r for r in d if r['q'] not in 'MT'],coef)
 write(D/(ed+'_qo_predict.tsv'),d)
conf=[]
for p in sorted({r.p for r in read('ZL') if r.kind=='P0'}):
 f=fol(p)
 for w,n in zip(f['words'],f['words'][1:]):
  a,b,c=w[3:6]
  if n[1]!=w[1] or f['lines'][w[1]][1]!='P' or not a or not b or not n[3] or n[3]!=n[4]:continue
  if a==b or len(re.findall('[cs]h',a))!=1 or re.sub('[cs]h','_',a)!=re.sub('[cs]h','_',b):continue
  conf.append(dict(id=w[0],zl=a,it=b,rf=c,next=n[3],qo=int(n[3].startswith('qo')),sh=int('sh' in c) if c in [a,b] else -1))
print(Counter((r['qo'],r['sh']) for r in conf))
write(D/'qo_dispute.tsv',conf)
