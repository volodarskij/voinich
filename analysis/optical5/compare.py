from scan import *
from collections import Counter,defaultdict
import zipfile,json,csv,math
data=np.load(P/'optical.npz');R=data['R']
def save(name,head,rows):
 with open(P/(name+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(head.split());w.writerows(rows)
def align():
 z=zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip')
 match={};rev=defaultdict(list)
 for p in pages:
  f=json.loads(z.read('data/v1/folio/'+p+'.json'))
  boxes=[]
  for j,(wi,c,b,t,*_) in enumerate(f['glyphs']):
   if not b or t!='T1' or not c.isalpha():continue
   x,y,u,v=b;boxes.append((j,(x+u)/2,v-13,x,u,c,f['words'][wi][0]))
  B=np.array([b[:5] for b in boxes])
  for i in np.where(R[:,0]==p)[0]:
   y,x,w=map(int,R[i,2:])
   idx=np.where((abs(B[:,2]-y)<20)&(B[:,1]>=x-2)&(B[:,1]<x+w+2))[0]
   if len(idx)!=1:continue
   j,_,_,l,r,c,word=boxes[idx[0]]
   if (min(x+w,r)-max(x,l))<.45*max(w,r-l):continue
   match[i]=(j,c,word);rev[p,j].append(i)
 return {i:m for i,m in match.items() if len(rev[R[i,0],m[0]])==1}
old=np.load(P.parent/'optical114/optical.npz')
M=align()
def triples():
 for i in range(1,len(R)-1):
  if not np.all(R[i-1,:3]==R[i+1,:3]):continue
  yield i
T=list(triples())
def ok(i):
 if not all(j in M for j in (i-1,i,i+1)):return False
 return all(M[j][0]==M[j-1][0]+1 and M[j][2].split('.w')[0]==M[i][2].split('.w')[0] for j in (i,i+1))
paired=[i for i in T if ok(i)]
print(len(M),len(T),len(paired))
A=data['atlas24']
save('fragments','id page strip y x width atlas24 glyph word',([i,*r,1+A[i],*M.get(i,('',None,None))[1:]] for i,r in enumerate(R)))
newR,newM=R,M
R=old['R'];M=align()
oldIDs={(R[i,0],M[i][0]):i for i in triples() if ok(i)}
R,M=newR,newM
mapping={i:oldIDs[R[i,0],M[i][0]] for i in paired if (R[i,0],M[i][0]) in oldIDs}
print('Common',len(mapping))
save('geometry','id holes holeArea junctions crossPoints endpoints horizontal downRight vertical downLeft baselineOffset height depth leftJoin rightJoin centralBridge compound',([i,*f] for i,f in enumerate(data['F'])))
save('shared','page explorer_index new_id old_id',([R[i,0],M[i][0],i,j] for i,j in mapping.items()))
scores=[];cases=[]
def evaluate(k,p,subset,ids,target,ctx):
 V=data[p+str(k)];E={i:m[1] for i,m in M.items()}
 if ctx=='plain':W=data[p+'plain']
 elif ctx=='old':
  W={i+d:old[p+str(k)][j+d] for i,j in mapping.items() for d in (-1,0,1)}
 else:W=V
 def label(i):return V[i] if target=='shape' else E[i]
 def keys(i):
  a,b=(W[i-1],W[i+1]) if ctx in ('shape','freq','plain','old') else (E[i-1],E[i+1])
  return [(),('l',a),('r',b),('b',a,b)]
 freq=defaultdict(Counter)
 for i in ids:
  if R[i,0]!=p:
   for key in keys(i):freq[key][label(i)]+=1
   if ctx=='hybrid':
    for key in [('vl',V[i-1]),('vr',V[i+1]),('vb',V[i-1],V[i+1])]:freq[key][label(i)]+=1
 abc=sorted(freq[()]);d=len(abc)
 def counts(c):return np.array([c[v] for v in abc])
 base=counts(freq[()])+.5;base=base/base.sum()
 for i in ids:
  if R[i,0]!=p:continue
  q=base
  if ctx!='freq':
   l,r,b=[counts(freq[t]) for t in keys(i)[1:]]
   q=(l+r+12*base)/(l.sum()+r.sum()+12)
   q=(b+8*q)/(b.sum()+8)
   if ctx=='hybrid':
    # Visual context as a secondary predictor
    a1,a2=V[i-1],V[i+1]
    L,B,H=[counts(freq[t]) for t in [('vl',a1),('vr',a2),('vb',a1,a2)]]
    z=(L+B+12*base)/(L.sum()+B.sum()+12)
    z=(H+8*z)/(H.sum()+8)
    q=.8*q+.2*z
  y=label(i);pred=abc[q.argmax()]
  loss=-math.log2(q[abc.index(y)] if y in abc else .5/(sum(freq[()].values())+d))
  cases.append([k,p,subset,target,ctx,i,y,pred,int(pred==y),loss])
for k in (12,24,48):
 for p in pages:
  for ctx in ('freq','shape','EVA','hybrid'):
   if ctx in ('freq','shape'):evaluate(k,p,'all',T,'shape',ctx)
   for target in ('EVA','shape'):evaluate(k,p,'paired',paired,target,ctx)
for p in pages:
 for target in ('EVA','shape'):
  for ctx in ('freq','old','plain','shape','EVA','hybrid'):
   evaluate(24,p,'common',list(mapping),target,ctx)
  evaluate(24,p,'paired',paired,target,'plain')
save('predictions','k page subset target context id actual predicted hit bits',cases)
g=defaultdict(list)
for k,p,s,t,c,i,y,v,h,b in cases:
 for a in ('all',p):g[k,a,s,t,c].append((h,b))
for key,vals in g.items():
 scores.append([*key,len(vals),*np.mean(vals,0).round(5)])
 if key[1]=='all':print(scores[-1])
save('scores','k page subset target context n accuracy bits',scores)
