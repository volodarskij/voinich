from consensus import *
from math import comb
out=[]
for row in load(D.parent/'state_ZL.tsv'):
    p=row['leaf']
    if row['side']!='r' or p=='f8' or row['q'] in 'MT':continue
    a,f=cols(p+'r',4);b,g=cols(p+'v',4)
    if min(len(a),len(b))<40:continue
    o=np.arange(200)
    if g(o)[0]==g(o)[1] or f(o)[0]==f(o)[1]:continue
    S=np.int32(3*(a[:,None]==b))
    z=np.array([score(np.ascontiguousarray(S[j]),g(o))[:,0]for j in f(o)])
    out.append(dict(leaf=p,sheet=fol(p+'r')['bifolio'],standard=z[0,0],chosen=z[0,1],best=z.max()))
write(D/'transfer.tsv',out)
print(len(out),sum(t['chosen']>t['standard'] for t in out),sum(t['chosen']<t['standard'] for t in out),sum(t['chosen']==t['best']for t in out))
