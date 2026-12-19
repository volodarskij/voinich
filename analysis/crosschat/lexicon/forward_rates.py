from forward import *
for ed in ['ZL','IT']:
 d=build(ed)
 for key in ['same','edit','end']:
  by=defaultdict(lambda:np.zeros(3))
  for q,p,line,i,start,w,a,b,h in d:
   def hits(seq):
    return sum((w==t if key=='same' else one(w,t) if key=='edit' else w!=t and not one(w,t) and label(t)==label(w)!=16) for t in seq)
   by[re.match('f[0-9]+',p)[0]]+=[hits(a[:-1]),hits(b),3]
  z=np.array(list(by.values()));sim=np.random.default_rng(16).multinomial(len(z),np.ones(len(z))/len(z),size=5000)@z
  print(ed,key,z.sum(0),np.quantile((sim[:,0]-sim[:,1])/sim[:,2],[.025,.5,.975]).round(5))
