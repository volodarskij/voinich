from data import *
def fit(mode):
 X=np.load(P/'masked.npz')['B'][:,mode].reshape(len(y),-1).astype('f')/36
 x=np.clip((X-X[~test].mean(0))/np.maximum(.03,X[~test].std(0)),-4,4)
 q=np.mean([net(x[~test],y[~test],x[test],len(abc),'separate',s) for s in [51,52,53]],0)
 np.save(P/f'opt{mode}.npy',q)
 print(mode,np.mean(q.argmax(1)==y[test]),flush=True)
if __name__=='__main__':
 with Pool(3) as pool:pool.map(fit,range(3))
