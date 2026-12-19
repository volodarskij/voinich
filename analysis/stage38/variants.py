from theme import *
SIX=('dain','dal','dam','dar','daiin','dair')
def main():
 rng=np.random.default_rng(388435);res=[];control=[];cases=[]
 y=labels('heads',0);t=Trial(y,'sheet',4999)
 for book,ed,j in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  vocab=sets(ed,j)
  for merge in (1,2,6):
   sets2=[{('dain'if w in (['dain','daiin']if merge==2 else SIX[:merge])else w)for w in v}for v in vocab]
   s,_=t.test(matrix(sets2),book=book,merge=merge);control.append(s)
  slots=[];a=defaultdict(list)
  for i,s in enumerate(sheets):
   if y[i]>=0:a[s].append(i)
  for r in read(ed,j):
   if not r.kind.startswith('P') or r.p not in ids:continue
   p=ids.index(r.p)
   if y[p]<0:continue
   cuts=['L']+r.cuts+['R']
   for i,w in enumerate(r.words):
    if w not in SIX:continue
    c,d=cuts[i:i+2]
    fix=(c in ('L','<->','<~>'),d in ('R','<->','<~>'),','in(c,d))
    slots.append((p,w,fix))
  N=20000
  for two in (False,True):
   for locked in (False,True):
    pool=defaultdict(list)
    for k,(p,w,fix)in enumerate(slots):
     if two and w not in ('dain','daiin'):continue
     pool[sheets[p],fix if locked else ()].append(k)
    W=np.tile(np.array([SIX.index(w)for p,w,f in slots],dtype=np.int8),(N,1));M=0
    for v in pool.values():
     if len({slots[k][0]for k in v})>1 and len(set(W[0,v]))>1:
      M+=len(v);W[1:,v]=rng.permuted(W[1:,v],axis=1)
    z=np.zeros((N,n),int)
    for i in range(n):
     ix=[k for k,(p,w,f)in enumerate(slots)if p==i]
     z[:,i]=sum(np.any(W[:,ix]==v,axis=1)*s for v,s in [(0,1),(1,1),(2,-1)])
     if y[i]>=0:assert z[0,i]==len({'dain','dal'}&vocab[i])-int('dam'in vocab[i])
    scores=[];sz=0
    for sh,ii in sorted(a.items()):
     part=[]
     for i,l in combinations(ii,2):
      if y[i]==y[l]:continue
      v=.5+.5*np.sign((z[:,i]-z[:,l])*(y[i]-y[l]))
      if np.ptp(v)==0:continue
      part.append(v);sz+=1
      cases.append(dict(book=book,two=int(two),locked=int(locked),sheet=sh,a=ids[i],b=ids[l],a_heads=y[i],b_heads=y[l],a_code=z[0,i],b_code=z[0,l],won=v[0],null=round(np.mean(v[1:]),6)))
     if part:scores.append(np.mean(part,axis=0))
    val=np.mean(scores,axis=0)
    res.append(dict(book=book,two=int(two),locked=int(locked),slots=sum(map(len,pool.values())),eligible=M,sheets=len(scores),pairs=sz,N=N,actual=round(val[0],6),null=round(np.mean(val[1:]),6),p=round(np.mean(val>=val[0]-1.e-10),6)))
 write(T/'variants.tsv',res);write(T/'collapsed.tsv',control);write(T/'contrasts.tsv',cases)
if __name__=='__main__':main()
