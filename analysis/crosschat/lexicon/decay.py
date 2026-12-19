from memory import *
from scipy.sparse import hstack
out,A,cols=build()
Q=np.array([r['q']for r in out]);y=np.array([r['k']for r in out])
Z=[]
for i,r in enumerate(out):
    z=np.zeros(6)
    for lag in range(2,min(i,80)+1):
        a=out[i-lag]
        if a['page']!=r['page']:break
        j=0 if lag==2 else 1 if lag==3 else 2 if lag<=7 else 3 if lag<=15 else 4 if lag<=31 else 5
        z[j]+=(2*y[i-lag]-1)/[1,1,4,8,16,48][j]
    Z.append(z)
Z=np.array(Z)
base=A[:,[i for k,i in cols.items() if not k.startswith('!')]]
R=A[:,[cols['!1row']]];B=A[:,[cols['!1break']]]
def loss(name,*args):
    v=fit(hstack([base,*args],format='csr'),Q,y)
    for r,s in zip(out,v):r[name]=round(expit(s),7)
    return np.logaddexp(0,(1-2*y)*v)/np.log(2)
old=loss('history',Z);allpast=loss('allpast',Z,R,B);one=loss('one',R,B)
two=loss('two',R,B,Z[:,0:1]);mid=loss('mid',R,B,Z[:,0:2])
for g in ['row','break']:
    sel=np.array([r['g1']==g for r in out])
    for key,v in [('last',old-allpast),('history',one-allpast),('2',one-two),('3',two-mid),('4+',mid-allpast)]:
        report(g+' '+key,v,sel,Q)
    print(g,'accuracy',[(k,round(np.mean([(r[k]>=.5)==r['k'] for r in out if r['g1']==g]),4))for k in ('history','allpast')])
write(D/'decay.tsv',out)
