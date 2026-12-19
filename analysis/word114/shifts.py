from common import *
# Each token codes a glyph and whether it starts a word.
def encode(mode,i):
 n=lens[i];b=np.r_[True,np.diff(W[i,:n])!=0]
 if mode=='random':
  widths=np.diff(np.r_[np.where(b)[0],n])
  b[:]=0;b[np.r_[0,np.cumsum(np.random.default_rng(10000+i).permutation(widths))[:-1]]]=1
 if isinstance(mode,int):
  cuts=np.flatnonzero(b)[1:]+mode;b[:]=False;b[cuts[(cuts>0)&(cuts<n)]]=True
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
def fmt(w):return ''.join(signs[np.array(w,int)])
if __name__=='__main__':
 test=split[qpos[:,0]]==2;lines,js=qpos[test].T;t=Y[test]
 rows=[];R={};examples=defaultdict(list)
 for d in range(-3,4):
  seq,Q=train(d);q=np.array([fixed(seq[i],Q,j) for i,j in zip(lines,js)])
  R[str(d)]=q;tr=Counter();te=Counter()
  for i,s in enumerate(seq):
   a=s[2:-1];w=np.split(a%D,np.where(a>=D)[0][1:]);c=te if split[i]==2 else tr
   c.update(tuple(v) for v in w if min(v)>1)
   if split[i]==2:examples[names[i]].append(' '.join(map(fmt,w)))
  rows.append([d,*metric(q,t),len(tr),sum(te.values()),len(te),sum(te[w] for w in te if w in tr)/sum(te.values())])
 save('shifts','shift hits accuracy bits trainTypes tokens types knownRate',rows)
 save('shiftChanges',ch,changes(R,t,lines,[(str(d),'0') for d in range(-3,4) if d]))
 save('lines','id minus3 minus2 minus1 original plus1 plus2 plus3',([k,*v] for k,v in examples.items()))
