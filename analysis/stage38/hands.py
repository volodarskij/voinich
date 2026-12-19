from theme import *
def direction():
 y=labels('heads',0);q=np.array(qs);lang=np.array([raw[p][0].lang for p in ids]);hand=np.array([fol(p)['hand'] for p in ids])
 u=defaultdict(list);faces=defaultdict(list)
 for i,p in enumerate(ids):
  if y[i]<0:continue
  sh=sheets[i];u[sh].append(i)
  side=(int(p[1:-1])==min(int(k[1:-1])for k,f in zip(ids,sheets)if f==sh))^(p[-1]=='r')
  faces[sh,side].append(i)
 def unequal(z):return len({y[i]for i in z})>1
 assert all(len(set(hand[v]))==1 and len(set(lang[v]))==1 for v in u.values())
 rng=np.random.default_rng(383683)
 out=[];samples=[]
 for mode,groups in [('sheet',u),('surface',faces)]:
  Y=np.tile(y,(20000,1));train=np.zeros_like(Y,dtype=float);pairs=defaultdict(list)
  for key,ii in groups.items():
   if not unequal(ii):continue
   sh=sheets[ii[0]]
   Y[1:,ii]=rng.permuted(Y[1:,ii],axis=1)
   den=len(ii)if mode=='sheet'else sum(len(k)for(h,s),k in faces.items()if h==sh and unequal(k))
   train[:,ii]=(Y[:,ii]-Y[:,ii].mean(axis=1,keepdims=True))/den
   pairs[sh].extend(combinations(ii,2))
  for src,mask in [('otherAB',lang[:,None]!=lang[None,:]),('samehand',hand[:,None]==hand[None,:]),('any',np.ones((n,n),dtype=bool))]:
   mask=mask&(q[:,None]!=q[None,:])
   for tag,ed,join in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
    score=train@(matrix(sets(ed,join))*mask);each=defaultdict(list);count=Counter()
    for sh,pair in sorted(pairs.items()):
     i,j=map(np.array,zip(*pair));k=i[0]
     taught=int(np.sum((train[0]!=0)&mask[:,k]))
     if not taught:continue
     d=score[:,i]-score[:,j];target=np.sign(Y[:,i]-Y[:,j])
     den=int(sum(target[0]!=0));assert den and np.all(np.sum(target!=0,axis=1)==den)
     v=.5+.5*np.sum(np.sign(np.where(abs(d)<1.e-10,0,d))*target,axis=1)/den
     for group in ('all',lang[k],'hand'+hand[k]):each[group].append(v);count[group]+=den
     samples.append(dict(mode=mode,learn=src,book=tag,sheet=sh,language=lang[k],hand=hand[k],pairs=den,used=taught,score=round(v[0],6)))
    for group,vals in sorted(each.items()):
     a=np.mean(vals,axis=0)
     out.append(dict(mode=mode,learn=src,book=tag,group=group,sheets=len(vals),pairs=count[group],score=round(a[0],6),null=round(a.mean(),6),p=round(np.mean(a>=a[0]-1.e-10),6)))
 write(T/'hands.tsv',out);write(T/'hand_detail.tsv',samples)
if __name__=='__main__':direction()
