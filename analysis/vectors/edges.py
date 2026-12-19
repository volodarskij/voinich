from train import *
def check(mode):
 train=~test
 x=a['X'].reshape(-1,2,132)[:,:,:96].reshape(-1,2,12,8)
 if mode=='away':x=np.stack([x[:,0,:,:6],x[:,1,:,2:]],1)
 if mode=='toward':x=np.stack([x[:,0,:,2:],x[:,1,:,:6]],1)
 x=x.reshape(len(x),-1)
 u=x[train].mean(0);s=np.maximum(.03,x[train].std(0))
 z=np.clip((x-u)/s,-4,4)
 q=np.mean([net(z[train],y[train],z[test],n,'separate',i) for i in [51,52,53]],0)
 np.save(P/(mode+'.npy'),q)
 print(mode,np.mean(q.argmax(1)==y[test]),-np.log2(q[np.arange(test.sum()),y[test]]).mean(),flush=True)
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:pool.map(check,['away','toward','density'])
