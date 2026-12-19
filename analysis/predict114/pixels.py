from audit import *
import numpy as np
from PIL import Image
items=[];X=[]
for page in ('f113r','f113v','f114r','f114v'):
 im=np.asarray(Image.open(P.parent/'stage38/cache'/(page+'.jpg')))[:,:,1]
 for key,i,s,b,c,a,it,rf,pred,*_ in rows:
  if not key.startswith(page) or a not in 'kt' or not (s==b==c):continue
  if len(boxes.get(key,[]))!=1 or s.count('k')+s.count('t')!=1:continue
  label,box=boxes[key][0]
  if not box or label!=a:continue
  x,y,u,v=box;x=(x+u)//2;y=(y+v)//2
  patch=im[y-60:y+60,x-60:x+60]
  if patch.shape!=(120,120):continue
  X.append((patch<145).reshape(15,8,15,8).mean((1,3)).flatten())
  items.append((page,key,s,a,pred,x,y))
X=np.array(X);Y=np.array([r[3]=='t' for r in items]);pages=np.array([r[0] for r in items])
result=[]
for page in sorted(set(pages)):
 train=pages!=page
 A=np.column_stack([X,np.ones(len(X))])
 beta=np.linalg.solve(A[train].T@A[train]+2*np.eye(A.shape[1]),A[train].T@(Y[train].astype(float)*2-1))
 for j in np.where(~train)[0]:
  score=A[j]@beta
  result.append([*items[j],'t' if score>0 else 'k',round(score,4)])
with open(P/'pixels.tsv','w') as f:
 out=csv.writer(f,delimiter='\t');out.writerow('page id word ZL context x y visual score'.split());out.writerows(result)
print(Counter((r[3],r[7]) for r in result));print(Counter(r[7] for r in result if r[3]=='t' and r[4]=='k'))
print([r for r in rows if r[5]!=r[8] and r[6]==r[7]==r[8]][:4])
