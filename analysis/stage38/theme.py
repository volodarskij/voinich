from test import *
from PIL import Image
T=B/'theme'
features0=['heads','blue','red','sides','root']
items=load(T/'list.tsv')
ids=[r['p']for r in items];sheets=[r['sheet']for r in items];qs=[r['q']for r in items];n=len(ids)
labelsets=[{t['id']:t for t in load(T/m/'labels.tsv')}for m in ('observer','second')]
def labels(f,a):
 d=[[m[t['id']][f]for t in items]for m in labelsets]
 data=d[a]if a<2 else [x if x==y else '?' for x,y in zip(*d)]
 return np.array([-1 if v=='?'else int(v) for v in data])
def sets(ed,join):
 r=defaultdict(list)
 for t in read(ed,join):
  if t.kind.startswith('P')and t.p in ids:r[t.p].extend(x for x in t.words if x)
 return [set(r[i])for i in ids]
def matrix(sets):
 return np.array([[cosine(x,y)for y in sets]for x in sets])
def triples(ls):return [{w[i:i+3]for w in row for i in range(len(w)-2)}for row in ls]
def norm(z):
 v=np.array(z,float);v=(v-v.mean(axis=0))/np.maximum(v.std(axis=0),1.e-7)
 return v@v.T/v.shape[1]
def controls():
 layout=[];photo=[]
 for item in items:
  p=item['p'];f=fol(p);lines=[l[3]for l in f['lines']if l[1]=='P'and l[3]]
  x,y,j,k=np.array(lines).T
  layout.append([len(lines),sum(j-x),min(x),max(j),min(y),max(k),np.std(j-x),sum(t.raw.count('<->')for t in raw[p])])
  im=np.array(Image.open(T/'pics'/(item['id']+'.jpg')).convert('RGB')).astype(float)
  r,g,b=im.transpose(2,0,1)
  photo.append([np.mean((b>g+6)&(b>r+15)),np.mean((r>g+40)&(r>b+32)),np.mean((g>r+10)&(g>b+10))])
 info,x=grp('all');idx=defaultdict(list)
 for i,t in enumerate(info):idx[t['p'],t['g']].append(i)
 z=transform(x,'hinge')
 page=[np.concatenate([z[idx[p,g]].mean(axis=0)for g in symbols])for p in ids]
 d=np.array(page)
 return dict(layout=norm(layout),colour=norm(photo),writer=d@d.T)
raw=defaultdict(list)
for t in read():
 if t.kind.startswith('P'):raw[t.p].append(t)
class Trial:
 def __init__(self,y,mode,N=4999):
  rng=np.random.default_rng(388810);g=defaultdict(list);p=defaultdict(list)
  for i,t in enumerate(y):
   if t>=0:g[sheets[i]].append(i);p[ids[i][:-1]].append(i)
  self.Y=Y=np.tile(y,(N,1));self.train=np.zeros_like(Y,dtype=float);pr=[];self.ng=0
  for ii in (g if mode=='sheet'else p).values():
   Y[1:,ii]=rng.permuted(Y[1:,ii],axis=1)
  for sh,ii in g.items():
   self.train[:,ii]=(Y[:,ii]-Y[:,ii].mean(axis=1,keepdims=True))/len(ii)
   den=sum(y[i]!=y[j] for i,j in combinations(ii,2))
   if not den:continue
   self.ng+=1
   pr.extend((i,j,1/den)for i,j in combinations(ii,2))
  self.i,self.j,self.w=map(np.array,zip(*pr));self.w/=self.ng
  self.goal=np.sign(Y[:,self.i]-Y[:,self.j])
  self.pairs=int(np.count_nonzero(self.goal[0]));self.mode=mode
 def test(self,m,**kw):
  v=self.train@(m*(np.array(qs)[:,None]!=np.array(qs)[None,:]))
  d=v[:,self.i]-v[:,self.j]
  s=.5+.5*(np.sign(np.where(np.abs(d)<1.e-10,0,d))*self.goal)@self.w
  return dict(**kw,perm=self.mode,n=self.ng,pairs=self.pairs,score=round(s[0],6),null=round(s.mean(),6),p=round(np.mean(s>=s[0]-1.e-10),6)),v[0]
def run():
 matrices={}
 for book,j,tag in [('ZL',False,'ZL'),('IT',False,'IT'),('ZL',True,'join')]:
  ls=sets(book,j)
  matrices[tag+'_word']=matrix(ls);matrices[tag+'_tri']=matrix(triples(ls))
 matrices.update(controls())
 out=[];pred=[];agree=[]
 for f in features0:
  a,b=labels(f,0),labels(f,1);valid=(a>=0)&(b>=0)
  counts=lambda x:','.join(str(int(sum(x==i)))for i in [-1,0,1,2])
  eq=int(np.count_nonzero(a[valid]==b[valid]));overlap=int(valid.sum())
  expected=sum((a[valid]==i).mean()*(b[valid]==i).mean() for i in (0,1,2))
  agree.append(dict(f=f,first=counts(a),second=counts(b),both=overlap,same=eq,kappa=round((eq/overlap-expected)/(1-expected),5)))
  for judge in [0,1,2]:
   y=labels(f,judge)
   for mode in ['sheet','leaf']:
    t=Trial(y,mode)
    for k,m in matrices.items():
     row,score=t.test(m,f=f,judge=judge,method=k);out.append(row)
     if mode=='sheet':pred.extend(dict(f=f,judge=judge,method=k,p=ids[i],id=items[i]['id'],sheet=sheets[i],actual=y[i],pred=round(score[i],10))for i in range(n)if y[i]>=0)
 write(T/'scores.tsv',out);write(T/'pred.tsv',pred);write(T/'agreement.tsv',agree)
if __name__=='__main__':run()
