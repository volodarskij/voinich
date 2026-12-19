from sim import *
def test():
 # Only genuine adjacent positions; randomize legible forms in the same line
 forms=sorted({w for p in target for row in p for w in row if w});ix={s:i for i,s in enumerate(forms)}
 x=[];pairs=[[] for _ in range(8)];off=0;ed=np.zeros((len(forms),len(forms)),bool)
 rng=np.random.default_rng(144)
 for p in target:
  for row in p:
   a=[ix[s] for s in row if s];n=len(a)
   if n==0:continue
   loc={v:off+i for i,v in enumerate(j for j,s in enumerate(row) if s)}
   for d in range(1,9):
    pairs[d-1].extend((loc[i],loc[i+d]) for i in loc if i+d in loc)
   for i in a:
    for j in a:ed[i,j]=edit(forms[i],forms[j])
   z=np.array(a,dtype='int16')
   x.append(np.vstack([z,z[rng.random((4999,n)).argsort(1)]]));off+=n
 S=np.hstack(x);counts=[];headers=[]
 for d,ps in enumerate(pairs,1):
  i,j=np.array(ps).T;l,r=S[:,i],S[:,j]
  for tag,mat in [('edit',ed[l,r]),('exact',l==r)]:
   counts.append(mat.sum(1));headers.append([d,tag,len(ps)])
 a=np.array(counts);null=a[:,1:];mean=null.mean(1);std=null.std(1);z=(a-mean[:,None])/std[:,None]
 mx=np.abs(z[:,1:]).max(0)
 save('local','lag type n observed expected rate excess pMax',([*h,v[0],m,v[0]/h[2],(v[0]-m)/h[2],(1+np.sum(mx>=abs(t[0])))/5000] for h,v,m,t in zip(headers,a,mean,z)))
if __name__=='__main__':test()
