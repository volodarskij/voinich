from patterns import *
from itertools import combinations
def hmap(r):
 v=normalize(r)
 cnt=Counter(tuple(sorted((a,b)))for col in zip(*v)for cs in zip(*(x[0]for x in col))for a,b in combinations(cs,2)if a!=b)
 mp={}
 for (a,b),n in cnt.most_common():
  if a not in mp and b not in mp:
   mp[a]=mp[b]=a
 return mp
def hd(r):
 mp=hmap(r)
 return [[[x.translate(str.maketrans(mp))for x in w]for w in row] for row in r]
if __name__=='__main__':
 keys={b:classify(r) for b,r in books.items()}
 rs={b:hd(r)if keys[b]=='u' else r for b,r in books.items()}
 gs={b:grams(r,3,[0,1,2]) for b,r in rs.items()}
 for b,r in rs.items():
  if keys[b]=='u':
   print(b,len(hmap(books[b])),sum(len(set(gs[b])&set(u))for c,u in gs.items()if b!=c and keys[c]!='u'),np.round(np.array([max([fet(q,a),fet(q,c)],key=lambda v:v[0]+v[2])for q,a,c in r]).mean(axis=0),3))
