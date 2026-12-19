from more import *
def canon(gram):
 d={' ':0}
 return bytes(d.setdefault(x,len(d))for x in ' '.join(gram))
def grams(r,m,j):
 v=normalize(r)
 return Counter(canon(t[k:k+m]) for i in j for t in v[i] for k in range(7-m))
if __name__=='__main__':
 keys={b:classify(r) for b,r in books.items()}
 for x in [2,3,4]:
  gs={b:grams(r,x,[0,1,2]) for b,r in books.items()}
  for b,v in sorted(gs.items(),key=lambda item:keys[item[0]]):
   if keys[b]not in 'go':continue
   sums={k:sum(len(set(v)&set(u)) for c,u in gs.items()if b!=c and keys[c]in k)for k in ('go','r','p')}
   print(x,b,*sums.values())
