from layout import *
from itertools import combinations
K=B/'knee'
def poses():
 legs={v['id']:v for v in load(K/'knee.tsv')}
 figures=load(B/'gesture/figures.tsv')
 assert sorted(t['id']for t in figures)==sorted(legs)
 labels={}
 for r in figures:
  i=r['id'];k=legs[i]
  a=[s+'-'+r[s] for s in ('event','reach','hip','face','object','contact') if r[s] not in ('0','?','U')]
  if r['object'] not in ('0','?'):a+=['held']
  a+=[s for s in ('upright','mouth','knee','deeper') if k[s]=='Y']
  if k['event']=='Y':a+=['pose']
  labels[i]=set(a+['+'.join(sorted(t)) for t in combinations(a,2)])
 counts=Counter(x for ls in labels.values()for x in ls)
 write(K/'features.tsv',[dict(feature=x,n=counts[x],id=' '.join(k for k in labels if x in labels[k]))for x in sorted(counts)])
 return figures,legs,labels,{x for x in counts if counts[x]<=12}
def records():
 figures,legs,labels,rare=poses()
 g=panels();spots=defaultdict(list);coords=[];roots=[]
 for t in figures:
  p=t['page'];i=t['id'];y=int(t['y']);s=t['side'];a=g[p]
  j,d=locate(a,y,s);span=a[j:j+3] if d<=2 else []
  for u in span:spots[u.key].append(i)
  info=dict(id=i,page=p,bi=rightside(p),x=t['x'],y=y,side=s,event=legs[i]['event'])
  coords.append(dict(**info,near=a[j].key,d=round(d,3),lines=' '.join(u.key for u in span),starts=' '.join(u.key for u in span if u.r.start)))
  for u in a:
   for j,w in enumerate(u.r.words,1):
    if w in ('psheoldy','sheoldy'):
     d=(u.coord(s)-y)/spacing(a)
     roots.append(dict(**info,line=u.key,idx=j,word=w,offset=round(d,4),fits=int(-.5<=d<=3),spot=int(u in span)))
 write(K/'locations.tsv',coords);write(K/'distance.tsv',roots)
 sites=[];feats=[]
 for p,a in g.items():
  for j,u in enumerate(a):
   if not u.r.start or not u.r.words[0]:continue
   ids=spots[u.key];fs=set().union(*(labels[i]for i in ids))
   hits=[i for i in ids if legs[i]['event']=='Y']
   uncertain=[i for i in ids if legs[i]['event']=='U']
   sites.append(dict(id=u.key,page=p,bi=rightside(p),word=u.r.words[0],top=int(j==0),ids=' '.join(ids),yes=' '.join(hits),maybe=' '.join(uncertain),rare=' '.join(sorted(fs&rare))))
   feats.append(fs)
 write(K/'addresses.tsv',sites)
 return sites,feats,rare
def main():
 a,f,rare=records()
 pairs=[(i,j)for i,j in combinations(range(len(a)),2)if a[i]['word']==a[j]['word'] and a[i]['bi']!=a[j]['bi']]
 write(K/'echo.tsv',[dict(word=a[i]['word'],left=a[i]['id'],right=a[j]['id'],shared=' '.join(sorted(rare&f[i]&f[j]))) for i,j in pairs])
 t=[j for j,v in enumerate(a)if v['word']=='psheoldy']
 assert len(t)==2 and len({a[j]['page']for j in t})==2
 poses=np.array(['pose'in x for x in f])
 soft=np.array([bool(v['yes'] or v['maybe']) for v in a])
 shared=np.array([[bool(rare&x&y) for y in f] for x in f])
 rows=[];rng=np.random.default_rng(36481);reps=24999
 for mode in ('page','position','initial','length'):
  bins=defaultdict(list)
  for i,v in enumerate(a):
   k=(v['page'],)
   if mode!='page':k+=(v['top'],)
   if mode in ('initial','length'):k+=(v['word'][0]=='p',)
   if mode=='length':k+=(int(len(v['word'])>=6)+int(len(v['word'])>=8),)
   bins[k].append(i)
  which=np.empty((reps+1,len(a)),dtype=np.int16)
  prob=softprob=1;choices={}
  for ls in bins.values():
   which[:,ls]=rng.permuted(np.broadcast_to(ls,(reps+1,len(ls))),axis=1)
   if set(ls)&set(t):
    prob*=poses[ls].mean();softprob*=soft[ls].mean()
    choices[a[ls[0]]['page']]=str(poses[ls].sum())+'/'+str(len(ls))
  which[0]=np.arange(len(a))
  for cut in (8,4):
   i,j=np.array([(i,j) for i,j in pairs if len(a[i]['word'])>=cut]).T
   l=which[:,i];r=which[:,j]
   for label,x in [('pose',poses[l]&poses[r]),('rare',shared[l,r]),('soft',soft[l]&soft[r])]:
    c=x.sum(axis=1)
    rows.append(dict(mode=mode,cut=cut,feature=label,pairs=len(i),**choices,exact=round(prob,6),soft_exact=round(softprob,6),observed=c[0],mean=round(c[1:].mean(),6),any=round(np.mean(c>=1),6),tail=round(np.mean(c>=c[0]),6)))
 write(K/'scan.tsv',rows)
if __name__=='__main__':main()
