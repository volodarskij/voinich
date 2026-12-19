from ending_transfer import *
from scipy.special import expit
for ed in ['ZL','IT']:
 blocks,pages,data,_,stems,freq=run(ed,False,True)
 pool=defaultdict(list)
 for p,h,s,keys,j in data:
  if j<3:continue
  pr=.5
  for k in keys:
   n=(freq[k,None]-freq[k,pages[p][0]])[3:]
   pr=(n[1]+5*pr)/(n.sum()+5)
  pool[p].append((s,j-3,pr))
 rows=[]
 for b in blocks:
  for l in b:
   i=int(l[1:])
   for side,other,step in [('r','v',-1),('v','r',1)]:
    if 'f'+str(i+step) not in b:continue
    target=l+side
    src=[l+other,'f'+str(i+step)+other]
    if 'f'+str(i-step) in b:src+=['f'+str(i-step)+other]
    for s,y,pr in pool[target]:
     rec=dict(target=target,q=pages[target][0],stem=s,y=y,base=pr)
     for name,p in zip(['own','face','far'],src):
      a=[(t-r,r*(1-r)) for u,t,r in pool[p] if s!=u]
      shift=sum(v for v,w in a)/(2+sum(w for v,w in a))
      rec[name]=expit(np.log(pr/(1-pr))+shift)
     rows.append(rec)
 write(D/(ed+'_neighbors.tsv'),[{**{'far':''},**r} for r in rows])
 for name,subset in [('all',rows),('three',[r for r in rows if 'far'in r]),('without MT',[r for r in rows if r['q'] not in 'MT']),('T',[r for r in rows if r['q']=='T']),('M',[r for r in rows if r['q']=='M'])]:
  print(ed,name,len(subset))
  for k in ['base','own','face']+(['far'] if name=='three' else []):
   p=np.array([r[k] for r in subset]);y=np.array([r['y'] for r in subset])
   print(k,round(-np.log2(np.where(y,p,1-p)).mean(),5),sum((p>=.5)==y))
 gains=Counter()
 for r in rows:
  p,q=r['own'],r['face']
  gains[r['target'][:-1]]+=float(np.log2(p/q if r['y'] else (1-p)/(1-q)))
 print('own vs facing',len(gains),sum(v>0 for v in gains.values()),gains.most_common(4),gains.most_common()[-3:])
 for l,v in gains.most_common(3):
  print(l,[(p,len(pool[p]),sum(t for u,t,r in pool[p])) for p in (l+'r',l+'v')])
