from data import *
D=dict(np.load(P/'masked.npz'));S=D['S'];H=D['H'];d=len(D['signs'])
# Histogram in dyadic bands, keeping left and right separate
bands=[1,2,4,8,16,32]
def run(mode):
 text=[];out={};r=mode if isinstance(mode,int) else (32 if mode=='long' else 2)
 start=0
 for stop in bands:
  vals=S[:,2*start:2*stop].reshape(len(y),-1,2)
  u=np.zeros((len(y),2,d),'f')
  for j in range(vals.shape[1]):
   for side in range(2):u[np.arange(len(y)),side,vals[:,j,side]]+=1/(stop-start)
  text.append(u.reshape(len(y),-1));start=stop
  if stop==r:break
 if mode=='word':text.append(H[:,:2])
 if mode=='line':text.append(H[:,:4])
 if mode in ('para','long'):text.append(H)
 if mode=='state':text.append(H[:,2:])
 x=np.hstack(text).astype('f')
 q=np.mean([net(x[~test],y[~test],x[test],len(abc),'joint',s) for s in [51,52,53]],0)
 np.save(P/f'r{mode}.npy',q)
 print(mode,np.mean(q.argmax(1)==y[test]),flush=True)
if __name__=='__main__':
 with Pool(5) as pool:list(pool.imap_unordered(run,[1,2,4,'word','para',8,16,32,'line','state','long']))
