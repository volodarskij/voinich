from fit import *
import query
c,r=corpus(2);q=np.load(P/'outputs.npz')['compact']
assert set(signs)==set(query.M[()])
for i,(w,z,*_) in enumerate(r):
 s='.'.join('_' if k==z else signs[x] for k,x in enumerate(w))
 scores={x:v for v,x in query.predict(s)}
 assert set(scores)==set(abc) and np.allclose([scores[ch] for ch in abc],q[i],atol=1e-12,rtol=1e-12)
print(len(r),'OK')
