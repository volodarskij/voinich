from theme import *
def permutations():
 y=labels('heads',0);t=Trial(y,'sheet',2)
 sets0=sets('ZL',False);sets1=sets('ZL',True)
 mat=np.stack([matrix(s)for s in (sets0,sets1)])*(np.array(qs)[:,None]!=np.array(qs)[None,:])[None,:,:]
 obs=t.train[:1]@mat
 i,j,w=t.i,t.j,t.w
 score=lambda d,g:.5+.5*(np.sign(np.where(np.abs(d)<1.e-10,0,d))*g)@w
 real=score(obs[:,:,i]-obs[:,:,j],t.goal[0])[:,0]
 out=[];rng=np.random.default_rng(389111)
 for mode in ('sheet','leaf','face'):
  g=defaultdict(list);alt=defaultdict(list)
  pos={sh:sorted({int(x[1:-1])for x,s in zip(ids,sheets)if s==sh}) for sh in set(sheets)}
  for k,p in enumerate(ids):
   if y[k]<0:continue
   sh=sheets[k];side=(p.endswith('v'))^(int(p[1:-1])!=pos[sh][0])
   h=sh if mode=='sheet'else (p[:-1]if mode=='leaf'else(sh,side))
   g[sh].append(k);alt[h].append(k)
  step=2500;N=200000;z=np.zeros(2,dtype=int);s=np.zeros(2)
  for rep in range(N//step):
   Y=np.tile(y,(step,1));train=np.zeros_like(Y,dtype=float)
   for ii in alt.values():
    if len(ii)>1:Y[:,ii]=rng.permuted(Y[:,ii],axis=1)
   for ii in g.values():train[:,ii]=(Y[:,ii]-Y[:,ii].mean(axis=1,keepdims=True))/len(ii)
   pred=train@mat;v=score(pred[:,:,i]-pred[:,:,j],np.sign(Y[:,i]-Y[:,j]))
   z+=np.sum(v>=real[:,None]-1.e-10,axis=1);s+=v.sum(axis=1)
  for k,m in enumerate(['ZL','join']):
   out.append(dict(mode=mode,edition=m,n=N,upper=z[k],mean=round(s[k]/N,7),obs=round(real[k],7),p=round((1+z[k])/(1+N),7)))
 print(out,flush=True);write(T/'fine.tsv',out)
def inject():
 rng=np.random.default_rng(38033)
 data=sets('ZL',False);v=labels('heads',0);t=Trial(v,'sheet',1999)
 # Unit overlap matrix, one new marker for each nonzero class. No selection by the guessed score.
 out=[]
 for model in ('exact','changed'):
  s=data if model=='exact'else triples(data)
  base=np.array([[len(x&y)for y in s]for x in s]);length=np.array(list(map(len,s)))
  for rate in [0,.25,.5,1.]:
   result=[]
   for trial in range(100 if 0<rate<1 else 1):
    index=np.where((v>0)&(rng.random(n)<rate),v,0)
    # Exact words share a class-specific marker. Changed endings retain two shared intraword triples of four.
    bonus=(index[:,None]==index[None,:])&(index[:,None]>0)
    new=base+bonus*(1 if model=='exact'else 2)
    scale=np.sqrt(length+(index>0)*(1 if model=='exact'else 4))
    z=t.test(new/(scale[:,None]*scale[None,:]))[0]
    result.append(z)
   out.append(dict(model=model,rate=rate,n=len(result),mean=round(mean(z['score']for z in result),6),wins=sum(z['score']>=.65 and z['p']<.01 for z in result)))
 write(T/'power.tsv',out)
if __name__=='__main__':permutations();inject()
