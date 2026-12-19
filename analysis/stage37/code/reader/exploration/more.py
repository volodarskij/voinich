from explore import *
def classify(r):
 f=np.array([max([fet(q,a),fet(q,c)],key=lambda v:v[0]+v[2]) for q,a,c in r]).mean(axis=0)
 return 's' if len(set(''.join(x for row in r for w in row for x in w[1:])))<21 else 'u' if len(set(q[0][0] for q,a,c in r))>1 else 'o' if f[0]>.58 and f[1]>.628 else 'g' if f[0]>.58 else 'p' if f[6]>.56 else 'r'
def normalize(r):
 vs=[[] for _ in range(3)]
 for q,a,c in r:
  if len(a[0])>len(c[0]):a,c=c,a
  for v,z in zip(vs,[q,a,c]):v.append([z[0][int(v is not vs[1]):]]+z[1:])
 return vs
def overlaps(v):
 k=sum(v,[]);t=Counter(tuple(w)for w in v)
 n=len(k)-len(set(k));m=len(v)-len(t)
 def c(i):return sum(1 for j,u in enumerate(t)for w in list(t)[j+1:]if any(u[k:]==w[:-k] or w[k:]==u[:-k] for k in range(1,7-i)))
 return [n,m,c(3)]
if __name__=='__main__':
 for b,r in sorted(books.items(),key=lambda x:classify(x[1])):
  v=normalize(r)
  print(classify(r),b,*[' '.join('%2d'%x for x in overlaps(w))+' ' for w in v+[v[1]+v[2]]],len(set(' '.join(x) for x,y,z in r)), [sum(i==j for w in u for t in w for i,j in zip(t,t[1:]))for u in v])
