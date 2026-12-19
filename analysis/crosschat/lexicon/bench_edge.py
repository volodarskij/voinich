from lex import *
def sample(ed,join,part,clean=False):
 d=defaultdict(list)
 for r in read(ed,join):
  if r.kind!='P0' or (r.q in ['M','T'])!=part:continue
  for i,w in enumerate(r.words[1:-1],1):
   a,b=r.words[i-1],r.words[i+1]
   if not a or not b or r.cuts[i-1:i+1]!=['.','.']:continue
   if clean and re.search('[cs]h',a+' '+b):continue
   m=list(re.finditer('[cs]h',w))
   if len(m)!=1:continue
   stem=re.sub('[cs]h','_',w)
   d[r.p,stem].append((int(m[0][0]=='sh'),set(['L'+a[-n:] for n in (1,2)]+['R'+b[:n] for n in (1,2)]),r.name,i,a,w,b))
 return {k:v for k,v in d.items() if len(set(t[0] for t in v))==2}
def score(d):
 s=defaultdict(lambda:np.zeros(4))
 for v in d.values():
  n=len(v);y=sum(t[0] for t in v)
  c=Counter(k for t in v for k in t[1]);u=Counter(k for t in v if t[0] for k in t[1])
  for k,x in c.items():
   if x<n:s[k]+=np.array([u[k]-x*y/n,x*y*(n-x)*(n-y)/n**2/(n-1),x*(n-x)/n,1])
 return s
def test(d,k):
 rng=np.random.default_rng(59);sim=np.zeros(20000);by=Counter();s=score(d)[k]
 for (p,w),v in d.items():
  n=len(v);y=sum(t[0] for t in v);x=sum(k in t[1] for t in v)
  if x in (0,n):continue
  sim+=rng.hypergeometric(y,n-y,x,len(sim))-x*y/n
  by[p]+=sum(t[0] for t in v if k in t[1])-x*y/n
 if not s[1]:return [None,None,None,0,0,0]
 return [round(float(s[0]/s[2]),3),round(float(s[0]/np.sqrt(s[1])),2),float(round((1+sum(abs(sim)>=abs(s[0])-1e-8))/20001,5)),int(s[3]),len(by),int(sum(a*s[0]>0 for a in by.values()))]
if __name__=='__main__':
 train=sample('ZL',False,True);s=score(train);keys=[]
 for side in 'LR':
  best=sorted([(abs(a/np.sqrt(b)),k) for k,(a,b,c,n) in s.items() if b>=10 and k.startswith(side)],reverse=True)
  print(side,[(k,round(float(z),2)) for z,k in best[:6]])
  keys.append(best[0][1])
 for ed in ['ZL','IT']:
  for part,join,clean in [(True,False,False),(False,False,False),(False,True,False),(False,False,True)]:
   d=sample(ed,join,part,clean)
   print(ed,part,join,clean,len(d),*[test(d,k) for k in keys])
