from test import *
from match import matchings
def run():
 rows,b,pos=blocks()
 ps=load(D/'pairs.tsv')
 gs=defaultdict(list)
 for i,t in enumerate(ps):gs[t['q'],t['lang'],t['hand']].append(i)
 keys=list(ps[0])[8:]
 labels=['hinge','background','grid','box','stroke','contrast','geometry','annotation','frequency']
 def values(a):return np.array([float(t[a])for t in ps])
 z={k:values(k)for k in keys}
 for name,v in z.items():
  for g in gs.values():
   v[g]=(v[g]-v[g].mean())/(v[g].std()or 1.)
 models=dict(thin=['hinge','background'],multi=labels[:7],full=labels,letters=['text3','text6','text0','frequency'])
 out=[];stats0=[];mat={}
 for target in ['text6','text3','IT6','hinge','text0']:
  for k,options in models.items():
   if k=='letters' and target!='hinge'or k!='letters' and target=='hinge':continue
   source=np.stack([z[a]for a in options],axis=1)
   scores={};res=np.zeros(len(ps))
   for q in set(t['q']for t in ps):
    test=np.array([t['q']==q for t in ps]);tr=(~test)&np.array([t['q']!='M'for t in ps])
    x=source[tr];y=z[target][tr]
    coeff=np.linalg.solve(x.T@x+np.eye(x.shape[1])*1.,x.T@y)
    pred=source[test]@coeff
    res[test]=z[target][test]-pred
   for r,v in zip(ps,res):
    p,q=r['a'],r['b']
    scores[p,q]=scores[q,p]=float(v)
    out.append(dict(target=target,model=k,a=p,b=q,pair=r['pair'],residual=round(v,8)))
   stats0+=rating(b,pos,scores,dict(target=target,model=k))
   mat[target+'_'+k]=scores
 write(D/'residual.tsv',out);write(D/'regression.tsv',stats0)
 # These queries are deliberately restricted to mistakes of the other score.
 d=defaultdict(dict);hard=[];summary=[];assignments=[];chosen=[]
 for r in ps:
  a,c=r['a'],r['b']
  for name in ['text3','text6','hinge','grid','background','geometry']:
   d[name][a,c]=d[name][c,a]=float(r[name])
 for query,control in [('text6','hinge'),('text6','grid'),('text6','background'),('text3','hinge'),('hinge','text6'),('hinge','background'),('grid','hinge')]:
  for key,bl in b.items():
   pool=leaves(bl)
   for i,p in enumerate(pool):
    target=pool[i^1]
    hardset=[a for a in pool if a not in (p,target)and d[control][p,a]>d[control][p,target]]
    if hardset:
     rate=mean(vote(d[query][p,target]-d[query][p,a])for a in hardset)
     hard.append(dict(query=query,control=control,q=key[0],p=p,mate=target,n=len(hardset),score=rate,others=' '.join(hardset)))
  for zone in ['main','M']:
   ts=[a for a in hard if a['query']==query and a['control']==control and (a['q']=='M')==(zone=='M')]
   if ts:summary.append(dict(query=query,control=control,zone=zone,places=len(ts),comparisons=sum(a['n']for a in ts),score=round(mean(a['score']for a in ts),6)))
 write(D/'hard.tsv',hard);write(D/'restricted.tsv',summary)
 for key,bl in b.items():
  pool=leaves(bl);n=len(pool);opts=matchings(tuple(range(n)),tuple(tuple(i!=j for j in range(n))for i in range(n)))
  for name in ['text6','hinge','grid','background','geometry','mean','mixture']:
   def pair(i,j):
    a=pool[i];c=pool[j]
    if name not in ('mean','mixture'):return d[name][a,c]
    k=['hinge','grid']if name=='mean'else['hinge','grid','text6']
    return mean((d[h][a,c]-mean(d[h][a,l]for l in pool if l!=a))/(np.std([d[h][p,q]for p,q in combinations(pool,2)])or 1.)for h in k)
   # For mixed measures divide by the block scale only. Centering per first endpoint would depend on order.
   if name in ('mean','mixture'):
    xx=['hinge','grid']if name=='mean'else['hinge','grid','text6']
    scale={h:np.std([d[h][p,q]for p,q in combinations(pool,2)])or 1. for h in xx}
    def pair(i,j):return sum(d[h][pool[i],pool[j]]/scale[h] for h in xx)
   vals=[sum(pair(i,j)for i,j in opt)for opt in opts]
   win=opts[int(np.argmax(vals))]
   assert sum(abs(v-max(vals))<1e-10 for v in vals)==1
   true=tuple((i,i+1)for i in range(0,n,2))
   assignments.append(dict(method=name,q=key[0],hand=key[2],n=n//2,choices=len(opts),higher=sum(u>vals[opts.index(true)]+1.e-10 for u in vals),correct=len(set(win)&set(true)),prediction=' '.join(pool[i]+'-'+pool[j]for i,j in win),actual=' '.join(pool[i]+'-'+pool[j]for i,j in true)))
 write(D/'assignment.tsv',assignments)
if __name__=='__main__':run()
