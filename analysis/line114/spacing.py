from common import *
# Each token codes a glyph and whether it starts a word.
def encode(mode,i):
 n=lens[i];b=np.r_[True,np.diff(W[i,:n])!=0]
 if mode=='random':
  widths=np.diff(np.r_[np.where(b)[0],n])
  b[:]=0;b[np.r_[0,np.cumsum(np.random.default_rng(10000+i).permutation(widths))[:-1]]]=1
 if mode=='minus':b[:-1]=b[1:];b[-1]=False
 if mode=='plus':b[1:]=b[:-1];b[1]=False
 if mode=='none':b[:]=False
 b[0]=True
 return X[i,:n]+D*b
def train(mode):
 counts=np.zeros((2*D,2*D,2*D))
 seq=[]
 for i in range(len(X)):
  s=np.r_[0,0,encode(mode,i),0];seq.append(s)
  if split[i]!=2:np.add.at(counts,(s[:-2],s[1:-1],s[2:]),1)
 allowed=np.ones(2*D);allowed[D]=0
 if mode=='none':allowed[D:]=0;allowed[D+1:]=1
 def smooth(a,base):
  w=4+(a>0).sum(-1,keepdims=True)
  return (a+w*base)/(a.sum(-1,keepdims=True)+w)
 return seq,smooth(counts,smooth(counts.sum(0),smooth(counts.sum((0,1)),allowed/allowed.sum())))
def fixed(s,Q,j):
 j+=2
 c=cols+(s[j]>=D)*D
 p=Q[s[j-2],s[j-1],c]*Q[s[j-1],c,s[j+1]]*Q[c,s[j+1],s[j+2]]
 return p/p.sum()
def marginal(s,Q):
 # Sum over every possible spacing using messages on pairs of adjacent tokens.
 v=[np.array([0]),np.array([0])]+[np.array([c,c+D]) for c in s[2:-1]%D]+[np.array([0])]
 v[2]=v[2][1:]
 f=[None,None,np.ones((1,1))]
 for k in range(2,len(v)-1):
  t=(f[k][:,:,None]*Q[np.ix_(*v[k-2:k+1])]).sum(0)
  f.append(t/t.sum())
 b=[None]*len(v);b[-1]=np.ones((len(v[-2]),1))
 for k in range(len(v)-1,2,-1):
  t=(b[k][None,:,:]*Q[np.ix_(*v[k-2:k+1])]).sum(2)
  b[k-1]=t/t.sum()
 a={}
 for k in range(3,len(v)-2):
  c=np.r_[cols,cols+D]
  u=(f[k][:,:,None]*Q[np.ix_(v[k-2],v[k-1],c)]).sum(0)
  u=(u[:,:,None]*Q[np.ix_(v[k-1],c,v[k+1])]).sum(0)
  u=(u[:,:,None]*Q[np.ix_(c,v[k+1],v[k+2])]*b[k+2][None,:,:]).sum((1,2))
  p=u.reshape(2,-1).sum(0);a[k-2]=p/p.sum()
 return a
def viterbi(s,Q):
 v=[np.array([0]),np.array([0])]+[np.array([c,c+D]) for c in s[2:-1]%D]+[np.array([0])]
 v[2]=v[2][1:]
 d=np.zeros((1,1));back=[]
 for k in range(2,len(v)):
  z=d[:,:,None]+np.log(Q[np.ix_(*v[k-2:k+1])])
  d=z.max(0);back.append(z.argmax(0))
 idx=[d[:,0].argmax(),0]
 for t in reversed(back):idx.insert(0,t[idx[0],idx[1]])
 return np.array([v[i][idx[i]] for i in range(len(v))])
def render(s):return ''.join((' ' if c>=D else '')+signs[c%D] for c in s[2:-1]).strip()
test=split[qpos[:,0]]==2;lines,js=qpos[test].T;t=Y[test]
if __name__=='__main__':
 R={}
 for mode in ['none','minus','plus','random','original']:
  seq,Q=train(mode);R[mode]=np.array([fixed(seq[i],Q,j) for i,j in zip(lines,js)])
 cache={};examples=[];actual=[];inferred=[]
 for i in np.unique(lines):
  s=seq[i];cache[i]=marginal(s,Q);v=viterbi(s,Q)
  actual.extend(s[3:-1]>=D);inferred.extend(v[3:-1]>=D)
  examples.append([names[i],render(s),render(v)])
  j=js[lines==i][0];s2=s.copy();s2[j+2]=1
  assert np.allclose(cache[i][j],marginal(s2,Q)[j])
 R['latent']=np.array([cache[i][j] for i,j in zip(lines,js)])
 a,b=map(np.array,(actual,inferred));print('bounds',len(a),a.sum(),b.sum(),(a&b).sum(),(a==b).mean(),2*(a&b).sum()/(a.sum()+b.sum()))
 save('resegmented','line original inferred',examples)
 text=np.load(P.parent/'masked114/rlong.npy');img=np.load(P.parent/'masked114/opt1.npy')
 R.update(text=text,hybrid=.8*text+.2*img)
 for base in ['text','hybrid']:
  for mode in ['none','latent','original']:
   R[base+'+'+mode]=.9*R[base]+.1*R[mode]
 save('spacing',head,records(R,t,lines))
 save('spacingChanges',ch,changes(R,t,lines,[(k,'original') for k in ['none','minus','plus','random','latent']]+[('none','latent')]+[(b,b+'+'+m) for b in ['text','hybrid'] for m in ['none','latent','original']]))
 np.savez_compressed(P/'spacing.npz',**R)
 save('masks','line pos actual '+' '.join(R),([names[i],j+1,abc[t[h]],*[abc[q[h].argmax()] for q in R.values()]] for h,(i,j) in enumerate(zip(lines,js))))
