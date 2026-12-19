from dataset import *
from model import *
a=dict(np.load(P/'corpus.npz'));test=a['test'];C=a['C'];pages=a['pages']
abc,y=np.unique(C[:,1],return_inverse=True);n=len(abc)
signs,E=np.unique(C[:,[0,2]],return_inverse=True);E=E.reshape(-1,2)
assert len(signs)<256
one=np.eye(len(signs),dtype='f')[E].reshape(len(E),-1)
def run(scope):
 train=(~test)&((a['Q']=='T') if scope=='T' else True)
 assert not set(pages[train])&set(pages[test])
 x=a['X'][train];u=x.mean(0);s=np.maximum(.03,x.std(0));Z=np.clip((a['X']-u)/s,-4,4)
 base=np.bincount(y[train],minlength=n)+.5;base/=base.sum()
 r={'prior':np.tile(base,(test.sum(),1)),'EVA':eva(E[train],y[train],E[test],n,base)}
 r['knn']=neighbors(Z[train],y[train],Z[test],n,base)
 for name,F,kind in [('linear',Z,'linear'),('evaLinear',one,'linear'),('separate',Z,'separate'),('joint',Z,'joint'),('evaJoint',one,'joint')]:
  probs=[net(F[train],y[train],F[test],n,kind,i) for i in [51,52,53]]
  r[name]=np.mean(probs,0)
  for j,q in enumerate(probs):r[name+str(j)]=q
  print(scope,name,flush=True)
 r['mix']=.8*r['EVA']+.2*r['joint']
 np.savez_compressed(P/(scope+'.npz'),**r)
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(2) as pool:pool.map(run,['T','all'])
