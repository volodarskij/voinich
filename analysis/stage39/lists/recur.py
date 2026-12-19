from edge import *
from itertools import product
rng=np.random.default_rng(395761)
N=4999
out=B/'lists'
def trial(id,join,keep=True):
 # Compare every pair of suffix variants …ain and …aiin that occur before
 # the same two words within the same part. Look for the same last word in both parts.
 g=defaultdict(list);var=defaultdict(list);tokens=[''];contexts=[]
 for r in read(id,join):
  if not r.kind.startswith('P') or any((x,y)==('dy','daiin')for x,y in zip(r.words,r.words[1:])):continue
  words=r.words;part=int(r.q!='M')
  base=len(tokens);tokens.extend(words)
  for j,u in enumerate(words):
   if u.endswith('aiin'):var[r.p,keep and j==0,keep and j>0 and words[j-1].endswith('y')].append(base+j)
  for j,(a,b,c)in enumerate(zip(words,words[1:],words[2:])):
   if not all([a,b,c])or not (a.endswith('ain') or a.endswith('aiin'))or any(t not in ',.'for t in r.cuts[j:j+2]):continue
   mask=lambda w:'*'if w.endswith('aiin')else w
   g[part,mask(b),mask(c),a.endswith('aiin')].append((base+j,r.name))
 code={w:i for i,w in enumerate(sorted(set(tokens)))}
 orig=np.array([code[w]for w in tokens],dtype=np.int16)
 assert len(code)<2**15
 # Simulate all -aiin identities in matching cells. Each column is one trial.
 m=np.zeros(len(tokens),dtype=int);dictrows=[];n=0
 for idx in var.values():
  z=orig[idx]
  m[idx]=np.arange(n,n+len(z));n+=len(z)
  dictrows.append(np.column_stack((z,rng.permuted(np.broadcast_to(z,(N,len(z))),axis=1).T)))
 X=np.vstack(dictrows)
 def array(k):return X[m[k]]if tokens[k].endswith('aiin')else orig[k]
 def pair(part):
  blocks=[]
  for (q,b,c,z),left in list(g.items()):
   if q!=part or z:continue
   for (i,u),(j,v) in product(left,g.get((q,b,c,True),[])):
    ok=np.ones(N+1,bool)
    for k in [1,2]:ok&=(array(i+k)==array(j+k))
    if not np.any(ok):continue
    w=array(j).astype(np.int64)
    y=np.asarray(array(i+2),dtype=np.int64)
    key=(np.int64(orig[i])*len(code)+w)*len(code)+y
    # Triple codes plus run number. Unique codes ignore within-part repeats.
    p=np.flatnonzero(ok)
    blocks.append(key[p]*(N+1)+p)
    if ok[0]:
     contexts.append(dict(id=id,join=int(join),keep=int(keep),part=q,a=tokens[i],b=tokens[j],u=u,v=v,x=tokens[i+1],y=tokens[i+2]))
  return np.unique(np.concatenate(blocks))
 ab=np.intersect1d(pair(0),pair(1),assume_unique=True)
 target=code['dain']*len(code)+code['qokaiin']
 hits=ab//(N+1)//len(code)
 fixed=np.bincount(ab[hits==target]%(N+1),minlength=N+1)
 allpairs=np.bincount(ab%(N+1),minlength=N+1)
 matches=[]
 labels=sorted(code)
 for v in ab[ab%(N+1)==0]//(N+1):
  pair_id,y=divmod(v,len(code));a,b=divmod(pair_id,len(code))
  matches.append(dict(id=id,join=int(join),keep=int(keep),a=labels[a],b=labels[b],last=labels[y]))
 stats=[]
 for t,stat in [('fixed',fixed),('any',allpairs)]:
  stats.append(dict(id=id,join=int(join),keep=int(keep),mode=t,count=int(stat[0]),mean=round(float(stat[1:].mean()),4),prob_one=float(np.mean(stat>=1)),p=float(np.mean(stat>=stat[0]))))
 return stats,contexts,matches
if __name__=='__main__':
 a=[];b=[];c=[]
 for id in ['ZL','IT']:
  for join in [False,True]:
   for keep in [True,False]:
    r,s,t=trial(id,join,keep);a+=r;b+=s;c+=t
 write(out/'recurrence.tsv',a);write(out/'contexts.tsv',b);write(out/'common.tsv',c)
