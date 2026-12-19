from pathlib import Path
from collections import defaultdict
import numpy as np,csv, json,zipfile
P=Path(__file__).resolve().parent
S=P.parent/'states'
globals().update(dict(np.load(S/'lines.npz')))
def save(n,h,rows):
 with open(P/(n+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(rows)
def norm(x):return x/x.sum(axis=-1,keepdims=True)
D=len(signs)
def hist(i,j):
 x=X[i];w=W[i];a=[int(j==0 or w[j]!=w[j-1])]
 for k in range(j-1,max(j-6,-1),-1):a.append(int(x[k])+D*int(k==0 or w[k]!=w[k-1]))
 return a
def calculate(stage):
 counts=defaultdict(lambda:np.zeros(D))
 for i in np.where(split<stage)[0]:
  for j in range(lens[i]):
   if X[i,j]<2:continue
   a=hist(i,j)
   for k in range(len(a)+1):counts[tuple(a[:k])][X[i,j]]+=1
 base=np.ones(D);base[:2]=0;base=norm(base)
 tab={}
 for key in sorted(counts,key=len):
  v=counts[key];tab[key]=norm(v+(4+np.count_nonzero(v))*(tab[key[:-1]] if key else base))
 models=[dict(np.load(S/f'h64_{seed}_{stage}.npz')) for seed in [17,71]]
 out=[];positions=[]
 for i in np.where(split==stage)[0]:
  p=[m['pi'] for m in models]
  for j,x in enumerate(X[i,:lens[i]]):
   if x>1:
    a=hist(i,j);key=tuple(a)
    while key not in tab:key=key[:-1]
    h=np.mean([m['B']@pr for m,pr in zip(models,p)],0)
    out.append([tab[()][2:],tab[key][2:],norm(h[2:])]);positions.append((i,j))
   p=[norm(pr*m['B'][x])@m['A'] for pr,m in zip(p,models)]
 I,J=np.array(positions).T
 return np.array(out).transpose(1,0,2),I,J,X[I,J]-2
def score(q,t):return (q.argmax(1)==t).mean(),-np.log2(q[np.arange(len(t)),t]).mean()
def main():
 q,i,j,t=calculate(1)
 grid=np.arange(101)/100
 vals=[score(v*q[1]+(1-v)*q[2],t) for v in grid]
 w=grid[np.argmin(np.array(vals)[:,1])];print('weight',w)
 save('selection','chain accuracy bits',([v,*r] for v,r in zip(grid,vals)))
 results=[]
 for phase in [1,2]:
  if phase==2:q,i,j,t=calculate(2)
  mix=w*q[1]+(1-w)*q[2]
  for name,pr in zip(['frequency','chain','hmm','mix'],[*q,mix]):
   results.append([phase,name,len(t),*score(pr,t)])
 save('scores','stage model n accuracy bits',results)
 star=list(csv.DictReader(open(P.parent/'stage29/images/lines_scored.tsv'),delimiter='\t'))
 ids=np.where(split==2)[0];rows=[]
 with zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip') as z:
  meta={}
  for pg in np.unique(pages[ids]):
   f=json.loads(z.read('data/v1/folio/'+pg+'.json'))
   for l in f['lines']:meta[l[0]]=int(l[0]==next(a[0] for a in f['lines'] if a[2]==l[2]))
 for l in ids:
  vals=[]
  for method in ['row','nearest']:
   d=next((r for r in star if r['book']=='ZL' and r['map']==method and r['loc']==names[l]),None)
   vals.extend([-1,-1] if d is None else [int(d['star']),int(d['fill']) if d['star']=='1' else -1])
  rows.append([l,names[l],pages[l],int(names[l].split('.')[1]),lens[l],meta[names[l]],*vals])
 save('meta','id line page number length first star fill near nearFill',rows)
 k=split[qpos[:,0]]==2;ii,jj=qpos[k].T
 ref=np.load(S/'predictions.npz')['hybrid']
 assert np.all(signs[X[ii,jj]]==abc[Y[k]])
 np.savez_compressed(P/'input.npz',q=mix,i=i,j=j,t=t,labels=signs[2:],h_q=norm(ref.astype(float)),h_i=ii,h_j=jj,h_t=Y[k],h_labels=abc)
if __name__=='__main__':main()
