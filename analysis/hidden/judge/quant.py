from residual import *
net=load_model()
ll=[]
for j in range(0,len(pages),24):
 for y,p,bos in predict(net,pages[j:j+24]):
    q=np.maximum(p>0,np.rint(p*32768))
    q/=q.sum(1,keepdims=True)
    t=np.arange(len(y))
    d=np.log(q[t,y]/p[t,y])
    ll.append([d.sum(),d[320:].sum(),d.max(),d.min(),(p[t,y]<2e-5).sum()])
np.save('quant.npy',ll)
for k in [d1,d2,sus,blank,~test]:
   z=np.array(ll)[k]
   print(len(z),z.mean(0),z.std(0)/len(z)**.5,np.percentile(z[:,0],[0,20,50,80,100]))
