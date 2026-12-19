from common import *
m=np.load(P/'memory.npz');R=dict(np.load(P/'spacing.npz'))
A=list(csv.DictReader(open(P/'starts.tsv'),delimiter='\t'))
z={(r['line'],sum(len(w) for w in words[np.where(names==r['line'])[0][0]][:int(r['ordinal'])-1])):i for i,r in enumerate(A)}
test=split[qpos[:,0]]==2;t=Y[test];l,j=qpos[test].T;loc=[];ix=[]
for k,(line,pos) in enumerate(zip(l,j)):
 if (names[line],pos) in z:
  i=z[names[line],pos];assert A[i]['actual']==abc[t[k]]
  loc.append(k);ix.append(i)
print('overlap',len(ix))
comp=[]
for b in ['text','hybrid']:
 for name in ['end2','word2','memory2']:
  q=m[name][ix][:,cols];q/=q.sum(1,keepdims=True)
  v=b+'+'+name;R[v]=R[b].copy();R[v][loc]=.9*R[b][loc]+.1*q;comp.append((b,v))
save('combined',head,records(R,t,l))
save('combinedChanges',ch,changes(R,t,l,comp))
