from lex import *
def cls(w):
 return (w[:2] if w.startswith(('qo','sh','ch','ok','ot','ol')) else w[0],next((x for x in ('aiin','ain','ar','al','or','ol','dy','ey') if w.endswith(x)),w[-1]))
def run(ed):
 lines=[r for r in read(ed) if r.kind=='P0' and re.fullmatch('f[0-9]+[rv]',r.p)]
 pg=defaultdict(Counter);samples=[]
 for r in lines:
  pg[r.p].update(x for x in r.words if x)
  for i in range(2,len(r.words)-2):
   a,b,w,c,d=r.words[i-2:i+3]
   if not all([a,b,w,c,d]) or r.cuts[i-2:i+2]!=['.']*4:continue
   samples.append((r,i,w,(r.lang,int(r.start),3*i//len(r.words)),(b,c),(a,d)))
 out=[];edges=[]
 for q in sorted(set(r.q for r in lines)):
  train=[s for s in samples if s[0].q!=q]
  vocab=sorted({w for r in lines if r.q!=q for w in r.words if w})
  idx={w:i for i,w in enumerate(vocab)};n=len(idx)
  counts=defaultdict(Counter)
  def keys(pair,mode):
   for j,w in enumerate(pair):
    if mode=='exact':yield (mode,j,w)
    else:
     for h,k in enumerate(cls(w)):yield (mode,j,h,k)
  for r,i,w,pos,pair,far in train:
   for k in ['all',r.lang,pos,*keys(pair,'exact'),*keys(pair,'near'),*keys(far,'far')]:counts[k][idx[w]]+=1
  def vec(c):
   v=np.zeros(n)
   for k,x in c.items():v[k]=x
   return v
  @lru_cache(None)
  def dist(k):
   v=vec(counts[k]);return v,v.sum()
  glob=(dist('all')[0]+.05);glob/=glob.sum()
  @lru_cache(None)
  def prior(pos):
   v,m=dist(pos[0]);a=(v+300*glob)/(m+300)
   v,m=dist(pos);return (v+250*a)/(m+250)
  @lru_cache(None)
  def other(p):
   v=vec({idx[w]:x for w,x in pg[p].items() if w in idx});return v,v.sum()
  pairs=defaultdict(Counter)
  for r,i,w,pos,pair,far in train:
   for h,t in enumerate(cls(w)):
    pairs[r.lang,h,None][t]+=1
    for k in [*keys(pair,'near'),*keys(far,'far')]:pairs[r.lang,h,k][t]+=1
  target=[np.unique([cls(w)[h] for w in vocab],return_inverse=True) for h in range(2)]
  @lru_cache(None)
  def ratio(lang,h,k):
   names,code=target[h]
   a=pairs[lang,h,None];b=pairs[lang,h,k]
   prior=(np.array([a[t] for t in names])+.5)/(sum(a.values())+.5*len(names))
   z=(np.array([b[t] for t in names])/prior+50)/(sum(b.values())+50)
   return z[code]
  def weights(lang,pair,mode):
   u=np.ones(n)
   for k in keys(pair,mode):
    for h in range(2):u*=ratio(lang,h,k)
   return np.sqrt(u)
  def norm(u):return u/u.sum()
  for r,i,w,pos,pair,far in samples:
   if r.q!=q:continue
   p=r.p[:-1]+('r' if r.p.endswith('v') else 'v')
   if p not in pg:continue
   v,m=other(p);base=prior(pos);leaf=(v+500*base)/(m+500)
   rec=dict(q=q,p=r.p,line=r.name,i=i,left=pair[0],word=w,right=pair[1],novel=int(w not in pg[p] and w not in pair),known=int(w in idx))
   def update(start,pair,mode):
    vs=[dist(k) for k in keys(pair,mode)]
    return sum((u+100*start)/(s+100) for u,s in vs)/len(vs)
   exact=update(leaf,pair,'exact')
   a=weights(r.lang,pair,'near');b=weights(r.lang,far,'far')
   for name,z in [('base',base),('leaf',leaf),('exact',exact),('near',norm(a*leaf)),('far',norm(b*leaf)),('mix',norm(a*(leaf+exact))),('no_leaf',norm(a*base)),('smooth',(leaf+exact)/2)]:
    win=np.argpartition(-z,5)[:5]
    rec[name]=vocab[z.argmax()];rec[name+'_5']=int(idx.get(w,-1) in win);rec[name+'_prob']=float(z[idx[w]]) if w in idx else 0
   out.append(rec)
  ratio.cache_clear();dist.cache_clear();other.cache_clear();prior.cache_clear()
 write(D/(ed+'_transition.tsv'),out)
 report(out)
def report(out):
 for name,data in [('all',out),('novel',[r for r in out if int(r['novel'])]),('other',[r for r in out if r['q'] not in ('M','T')])]:
  print(name,len(data),sum(int(r['known']) for r in data))
  for k in ['base','leaf','exact','near','far','mix','no_leaf','smooth']:
   print(k,sum(r[k]==r['word'] for r in data),sum(int(r[k+'_5']) for r in data),round(-np.mean([np.log2(float(r[k+'_prob'])) for r in data if int(r['known'])]),4))
if __name__=='__main__':
 for ed in ['ZL','IT']:print(ed);run(ed)
