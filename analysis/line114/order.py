from memory import *
def past(v):
 f=np.zeros(3*D,'f');s=f.copy()
 for a in v:f=.5*f+.5*a;s=.85*s+.15*a
 return np.r_[f,s]
def check(secondKnown):
 rng=np.random.default_rng(184);controls=[]
 for i,j,*_ in M[~tr]:
  v=[encode(w) for w in words[i][:j-1]]
  controls.append(np.stack([past(v),past(v[::-1])]+[past([v[k] for k in rng.permutation(len(v))]) for _ in range(20)]))
 z=np.stack(controls).transpose(1,0,2)
 assert np.allclose(z[0],F[~tr,3*D:])
 x=np.hstack([I[length,:8],F]+([I[second]] if secondKnown else []))
 a=np.tile(x[None,~tr,:],(len(z),1,1));a[:,:,8+3*D:8+9*D]=z
 preds=np.mean([net(x[tr],t[tr],a.reshape(-1,x.shape[1]),D,'joint',s) for s in (51,52,53)],0).reshape(len(z),-1,D)
 name='memory2' if secondKnown else 'memory'
 assert np.allclose(preds[0],np.load(P/'memory.npz')[name],atol=1e-5)
 return [[name,k,*metric(q,t[~tr])] for k,q in enumerate(preds)]
if __name__=='__main__':
 with Pool(2) as pool:out=pool.map(check,[False,True])
 save('order','model run hits accuracy bits',out[0]+out[1])
 for v in out:print(v[:2],np.mean([r[2:] for r in v[2:]],0))
