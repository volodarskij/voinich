from explore import *
src=collections.defaultdict(list)
for c,w,t in source():
 if len(w)>=8: src[w].append((c,0))
 if t and 3<=len(w)<=7 and 3<=len(t[0])<=6 and len(w+t[0])>=8: src[w+t[0]].append((c,len(w)))
neighbors=collections.defaultdict(list)
for x in src:
 for i in range(len(x)):
  neighbors[x[:i]+'_'+x[i+1:]].append(x)
def inspect(a,b):
 s=a+b
 def find(x,t):
  return [(t,c,x,k) for c,k in src.get(x,[]) if not k or k==len(a)]
 exact=find(s,'=')
 if exact:return exact
 return [a for i in range(len(s)) for x in neighbors.get(s[:i]+'_'+s[i+1:],[]) for a in find(x,s[i]+x[i])]
if __name__=='__main__':
 real=collections.Counter()
 null=collections.Counter()
 for q,a,b in queries:
  for t,c,x,k in inspect(a,b):
   if len(inspect(a,b))==1: real[t]+=1
  for _,_,d in queries:
   if not (counts[a] and counts[b] and counts[d] and b!=d):continue
   opts=inspect(a,d)
   if len(opts)==1:null[opts[0][0]]+=1
 print([(t,n,round(null[t]/160,1)) for t,n in real.most_common()],sum(real.values()),sum(null.values())/160)
 for q,a,b in queries:
  opts=inspect(a,b)
  if not opts or len(opts)>3:continue
  print(q,a,b,counts[a]*counts[b],*[t+':'+x for t,c,x,k in opts])
