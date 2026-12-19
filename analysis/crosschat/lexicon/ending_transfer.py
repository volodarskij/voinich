from lex import *
ends=['am','ar','al','ain','aiin']
def run(ed,inner=False,export=False):
 pages={};data=[];freq=defaultdict(lambda:np.zeros(5))
 for r in read(ed):
  if r.kind!='P0' or not re.fullmatch('f[0-9]+[rv]',r.p):continue
  pages[r.p]=(r.q,r.hand,r.lang,r.ill)
  for i,w in enumerate(r.words):
   if not w or (inner and i in (0,len(r.words)-1)):continue
   for j,e in enumerate(ends):
    if not w.endswith(e):continue
    stem=w[:-len(e)]
    pos=(i==0,i==len(r.words)-1,r.start)
    keys=[(pos,),(pos,r.lang),(pos,r.lang,stem)]
    for k in keys:
     freq[k,None][j]+=1;freq[k,r.q][j]+=1
    data.append((r.p,r.line%2,stem,keys,j));break
 blocks=defaultdict(list)
 for p,k in sorted(pages.items()):
  if p.endswith('r') and pages.get(p[:-1]+'v')==k:blocks[k].append(p[:-1])
 blocks=[b for b in blocks.values() if len(b)>1]
 stems={s:i for i,s in enumerate(sorted(set(t[2] for t in data)))}
 d=defaultdict(lambda:np.zeros((2,len(stems),5)));counts=Counter()
 for p,h,s,keys,j in data:
  pr=np.ones(5)/5
  for k in keys:
   n=freq[k,None]-freq[k,pages[p][0]]
   pr=(n+5*pr)/(n.sum()+5)
  d[p][h,stems[s]]+=np.eye(5)[j]-pr
  counts[p]+=1
 for p in counts:d[p]/=np.sqrt(counts[p]+5)
 if export:return blocks,pages,data,d,stems,freq
 print(ed,inner,len(blocks),sum(map(len,blocks)),sum(counts[l+c] for b in blocks for l in b for c in 'rv'))
 rng=np.random.default_rng(59)
 for mode in ['rv','split','same']:
  sims=np.zeros((10000,5));out=[]
  for b in blocks:
   n=len(b);idx=np.arange(n);perm=rng.random((len(sims),n)).argsort(1);perm[0]=idx
   mat=np.zeros((n,n,5))
   for a,c in (['rv'] if mode!='split' else ['rr','vv']):
    x,y=[np.array([d[l+side] for l in b]) for side in (a,c)]
    x,y=(x[:,0],y[:,1]) if mode=='split' else (x.sum(1),y.sum(1))
    same=np.einsum('isk,jsk->ijk',x,y)
    mat+=same if mode=='same' else x.sum(1)[:,None,:]*y.sum(1)[None,:,:]-same
   mat-=mat.mean(1,keepdims=True)
   sims+=mat[idx,perm].sum(1)
   out.append((pages[b[0]+'r'][0],mat[idx,idx].sum()))
  t=sims.sum(1)
  print(mode,round(t[0],3),round(np.mean(t>=t[0]),4),'each',sims[0].round(2),np.mean(sims>=sims[0],0).round(3),'byQ',{q:float(round(sum(v for k,v in out if k==q),2)) for q in sorted(set(k for k,v in out))})
if __name__=='__main__':
 for ed in ['ZL','IT']:
  for inner in [False,True]:run(ed,inner)
