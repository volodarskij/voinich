from recipe import *
from itertools import combinations
def voyn(book='ZL',join=False):
 data=[];inside=defaultdict(list)
 for r in read(book,join):
  if r.kind not in ('P0','P1'):continue
  key=r.p,r.kind
  if r.start:inside[key]=[]
  inside[key].append(r)
  if r.end:
   v=inside.pop(key)
   if v[0].start and len(v)>=2 and len(v[0].words[0])>=4:
    body=[' '.join(w for w in t.words[int(i==0):] if w) for i,t in enumerate(v)]
    data.append(Entry(book,r.p,r.q,v[0].name,v[0].words[0],body))
 return data
def feats(s,method):
 if method=='exact':return Counter(s.split())
 out=Counter()
 for w in s.split():
  k='^'+w+'$'
  out.update(k[j:j+3]for j in range(len(k)-2))
 return out
def cosine(a,b):
 return sum(v*b[k]for k,v in a.items())/math.sqrt(max(1,sum(v*v for v in a.values())*sum(v*v for v in b.values())))
def matrices(entries,rule,body,scoring):
 groups=defaultdict(list)
 for r in entries:
  if rule=='drop':label=r.head[1:].strip()
  elif rule=='last':label=r.head.split()[-1]
  else:label=r.head
  if body=='inner':v=r.body[1:-1]
  elif body=='core':v=[' '.join(w.split()[1:-1]) for w in r.body]
  elif body=='rest':v=r.body[1:]
  else:v=r.body
  words=' '.join(v)
  if words.strip() and label:groups[r.group].append((r,feats(label,scoring),feats(words,scoring)))
 for g,ls in groups.items():
  if len(ls)<2:continue
  yield g,ls,np.array([[cosine(a,b)for r,_,b in ls]for _,a,_ in ls])
def assess(entries,run,rule,body='all',method='tri',reps=4999):
 rng=np.random.default_rng(36007)
 totals=[];details=[];diff=[]
 for g,ls,m in matrices(entries,rule,body,method):
  n=len(ls)
  order=rng.permuted(np.broadcast_to(np.arange(n),(reps+1,n)),axis=1)
  order[0]=np.arange(n)
  i,j=np.triu_indices(n,1)
  a,b=order[:,i],order[:,j]
  v=m[a,i]+m[b,j]-m[a,j]-m[b,i]
  wins=(v>1.e-10)+.5*(np.abs(v)<=1.e-10)
  totals.append(wins.mean(axis=1))
  diff.append((ls[0][0].block,g,totals[-1][0]))
  for k,(u,w) in enumerate(zip(i,j)):
   r,s=ls[u][0],ls[w][0]
   details.append(dict(run=run,rule=rule,body=body,method=method,group=g,block=r.block,id=r.id,a=r.head,other=s.id,b=s.head,delta=round(v[0,k],6),score=wins[0,k]))
 if not totals:return None,[],[]
 avg=np.mean(totals,axis=0)
 return dict(run=run,rule=rule,body=body,method=method,panels=len(totals),pairs=len(details),ties=sum(r['score']==.5 for r in details),acc=round(avg[0],6),p=round(np.mean(avg>=avg[0]-1.e-11),6)),details,diff
def compare(name,da,db):
 assert [x[:2]for x in da]==[x[:2]for x in db]
 by=defaultdict(list)
 for (q,g,a),(_,_,b)in zip(da,db):by[q].append(a-b)
 if not by:return
 rng=np.random.default_rng(36062)
 vals=np.array([[sum(z),len(z)]for z in by.values()])
 s=vals[rng.integers(len(vals),size=(9999,len(by)))].sum(axis=1)
 lo,hi=np.quantile(s[:,0]/s[:,1],[.025,.975])
 return dict(run=name,panels=len(da),blocks=len(by),diff=round(vals[:,0].sum()/len(da),6),lo=round(lo,6),hi=round(hi,6))
def main():
 tables=[];details=[];diff=[]
 for ed,join in [('ZL',False),('IT',False),('ZL',True)]:
  src=voyn(ed,join)
  name='join' if join else ed
  if not join:write(C/(ed+'.tsv'),[t.row() for t in src])
  for group in ('p','t','k','f','all','M','T','nonMT'):
   if name!='ZL' and group not in ('p','M','T'):continue
   if group=='all':data=src
   elif group in ('M','T','nonMT'):data=[z for z in src if z.head[0]=='p'and (z.block==group or group=='nonMT'and z.block not in ('M','T'))]
   else:data=[z for z in src if z.head[0]==group]
   for body,method in [('all','tri'),('all','exact'),('rest','tri'),('inner','tri'),('core','tri')]:
    held=[]
    for rule in ['drop','full']:
     res,d,delta=assess(data,name+'-'+group,rule,body,method)
     if not res:continue
     tables.append(res);details+=d;held.append(delta)
    if held and body=='all' and method=='tri':
     diff.append(compare(name+'-'+group,*held))
 src,_=recipes()
 for key in ['b4','bs1','w4','m5']:
  for how in ['full','last']:
   for body in ['all','rest']:
    res,d,_=assess([r for r in src if r.book==key],key,how,body)
    if res:tables.append(res);details+=d
 write(C/'metrics.tsv',tables);write(C/'difference.tsv',diff);write(C/'comparisons.tsv',details)
if __name__=='__main__':main()
