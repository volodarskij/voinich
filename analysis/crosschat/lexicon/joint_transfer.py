from lex import *
from scipy.special import expit,logit
def run(ed,local=False):
 meta={};data=defaultdict(list);count=Counter()
 for r in read(ed):
  if r.kind!='P0' or not re.fullmatch('f[0-9]+[rv]',r.p):continue
  p=r.p;group=meta[p]=(r.q,r.hand,r.lang,r.ill)
  for i,w in enumerate(r.words):
   if not w:continue
   m=list(re.finditer('([cs])h',w));a=re.search('a(i{1,2})n$',w)
   if (m and a) or len(m)>1 or not(m or a):continue
   j=int(bool(m));z=m[0] if j else a
   y=int(z[1] in ('s','ii'))
   u,v=z.span(1);stem=w[:u]+'_'+w[v:]
   pos=(i==0,i==len(r.words)-1,r.start)
   keys=[(j,),(j,r.lang,u==0),(j,r.lang,u==0,pos),(j,r.lang,pos,stem),(j,group,pos,stem)]
   data[p,j].append((r.name,i,stem,keys,y))
   for k in keys:
    for l in [None,p[:-1]]:count[l,k,y]+=1
 groups=defaultdict(list)
 for p,g in sorted(meta.items()):
  l=p[:-1]
  if p.endswith('r') and g==meta.get(l+'v') and all(data[l+c,j] for c in 'rv' for j in [0,1]):groups[g].append(l)
 rows=[];x={};raw={}
 for g,ls in groups.items():
  if len(ls)<2:continue
  for l in ls:
   for c in 'rv':
    p=l+c
    for j in [0,1]:
     rec=[]
     for name,i,s,keys,y in data[p,j]:
      pr=.5
      for k in keys:
       a,b=[count[None,k,t]-count[l,k,t] for t in (0,1)]
       pr=(b+5*pr)/(a+b+5)
      rec.append((name,i,s,y,pr))
     raw[p,j]=rec
     x[p,j]=sum(y-pr for _,_,_,y,pr in rec)/(len(rec)+5)
  for l in ls:
   for c,h in [('r','v'),('v','r')]:
    p=l+c;other=l+h
    for name,i,s,y,pr in raw[p,1]:
     rows.append(dict(q=g[0],leaf=l,p=p,line=name,i=i,stem=s,y=y,base=pr,ai=x[other,0],sh=x[other,1]))
 write(D/f'{ed}_joint_transfer.tsv',rows)
 if local:return raw,meta
 rng=np.random.default_rng(16)
 for label in ['outside','M','T']:
  valid=lambda q:q==label or label=='outside' and q not in ('M','T')
  sims=np.zeros(20000)
  for g,ls in groups.items():
   if len(ls)<2 or not valid(g[0]):continue
   a,b=[np.array([[x[l+c,j] for c in sides] for l in ls]) for j,sides in [(0,'rv'),(1,'vr')]]
   perm=rng.random((len(sims),len(ls))).argsort(1);perm[0]=np.arange(len(ls))
   sims+=((a-a.mean(0))[perm]*(b-b.mean(0))).sum((1,2))
  d=[r for r in rows if valid(r['q'])]
  leaves=sorted(set(r['leaf'] for r in d));idx=np.array([leaves.index(r['leaf']) for r in d])
  print(ed,label,len(leaves),len(d),'score',round(sims[0],4),'p',np.mean(sims<=sims[0]+1e-10))
  y,pr,a,b=[np.array([r[k] for r in d]) for k in ['y','base','ai','sh']]
  for name,z in [('base',0),('ai',-2*a),('sh',2*b),('both',2*(b-a))]:
   pred=expit(logit(pr)+z)
   loss=-np.log2(np.where(y,pred,1-pred))
   if name=='base':base=loss
   gain=np.bincount(idx,base-loss)
   print(name,round(loss.mean(),5),sum((pred>=.5)==y),sum(gain>0),round(gain.sum(),2))
if __name__=='__main__':
 for ed in ['ZL','IT']:run(ed)
