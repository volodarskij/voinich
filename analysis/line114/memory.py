from common import *
from multiprocessing import Pool
def encode(w):
 if min(w)==1:return np.r_[I[1],I[1],I[1]]
 return np.r_[I[w[-1]],I[w[0]],I[w].mean(0)]
def features():
 meta=[];F=[]
 for i,ws in enumerate(words):
  fast=np.zeros(3*D,'f');slow=fast.copy();prev=fast.copy()
  for j,w in enumerate(ws):
   if j and min(w)>1 and min(ws[j-1])>1:
    meta.append((i,j,w[0],min(len(w),7),w[1] if len(w)>1 else 0))
    F.append(np.concatenate([prev,fast,slow]))
   fast=.5*fast+.5*prev;slow=.85*slow+.15*prev
   prev=encode(w)
 return np.array(meta),np.array(F,dtype='f')
M,F=features();lines,j,t,length,second=M.T;tr=split[lines]!=2
assert (~tr).sum()==1329
def run(mode):
 size=[D,3*D,9*D][mode%3]
 x=np.hstack([I[length,:8],F[:,:size]]+([I[second]] if mode>=3 else []))
 q=fit(x,t,tr,D)
 print(mode,metric(q,t[~tr]),flush=True)
 return q
if __name__=='__main__':
 with Pool(4) as pool:qs=pool.map(run,range(6))
 R=dict(zip(['end','word','memory','end2','word2','memory2'],qs))
 np.savez_compressed(P/'memory.npz',**R)
 save('memory',head,records(R,t[~tr],lines[~tr]))
 save('memoryChanges',ch,changes(R,t[~tr],lines[~tr],[('end','word'),('word','memory'),('end','memory'),('word2','memory2'),('end2','memory2')]))
 save('starts','line ordinal actual '+' '.join(R),([names[i],j+1,signs[y],*[signs[q[k].argmax()] for q in qs]] for k,(i,j,y,*_) in enumerate(M[~tr])))
