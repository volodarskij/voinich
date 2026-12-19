from common import *
Tset={r['page'] for r in csv.DictReader(open(P.parent/'vectors/sources.tsv'),delimiter='\t') if r['quire']=='T'}
S=[[tuple(w) if min(w)>1 else () for w in ws] for ws in words]
def full(i):
 for j,w in enumerate(S[i]):
  if w:yield w,S[i][j-1] if j else (),S[i][j+1] if j+1<len(S[i]) else (),i,j
def data(stage,region=False):
 train=[];test=[]
 for i in range(len(S)):
  if region and pages[i] not in Tset:continue
  if split[i]<stage:train.extend(full(i))
  if split[i]==stage:test.extend(t for t in full(i) if t[1] and t[2])
 return train,test
def show(w):return '.'.join(signs[list(w)]) if w else '∅'
