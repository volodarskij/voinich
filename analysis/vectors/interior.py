from train import *
def check(scope):
 train=(~test)&((a['Q']=='T') if scope=='T' else True)
 # Exclude first and last 2 of 8 columns, all derived geometry and projections
 x=a['X'].reshape(-1,2,132)[:,:,:96].reshape(-1,2,12,8)[:,:,:,2:6].reshape(-1,96)
 u=x[train].mean(0);s=np.maximum(.03,x[train].std(0))
 z=np.clip((x-u)/s,-4,4)
 q=np.mean([net(z[train],y[train],z[test],n,'separate',i) for i in [51,52,53]],0)
 np.save(P/(scope+'_interior.npy'),q)
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(2) as pool:pool.map(check,['T','all'])
