exec(open('run.py').read().split("names=['position'")[0])
def sample(r):
 return [(v,q,a) for m,v,i,q,a in engine(R,[r])]
r=T[0];key=next(iter(r));i=next(i for i,w in enumerate(r[key]) if '?' not in w)
def change(offset):
 t={k:l.copy() for k,l in r.items()};t[key][i+offset]='zzzzzz';return t
A,B,H=sample(r),sample(change(0)),sample(change(1))
assert A[0][0]==B[0][0] and np.allclose(A[0][1],B[0][1]) and np.allclose(A[0][2],B[0][2])
def copy(s):return {w:q for w,q in zip(s[0][0],s[0][1][4]) if q}
a,h=copy(A),copy(H);print(len(a.keys()^h.keys()),max(abs(a[w]-h.get(w,0)) for w in a));assert a.keys()==h.keys() and all(abs(a[w]-h[w])<1e-14 for w in a)
print('target and future mask passed')
