from align import *
# Relax target uniqueness separately in each undetermined row.
def certify(a,c):
    opt=loss(a,c,I);nodes=0
    def branch(f,u,v):
        nonlocal nodes,opt
        nodes+=1
        if nodes>50000:raise TimeoutError
        i,j=zip(*f)
        known=(a[np.ix_(i,i)]*c[np.ix_(j,j)]).sum()
        if not len(u):
            opt=min(opt,known)
            return
        mat=a[np.ix_(u,i)]@c[np.ix_(v,j)].T+a[np.ix_(i,u)].T@c[np.ix_(j,v)]
        mat+=np.sort(a[np.ix_(u,u)],axis=1)[:,::-1]@np.sort(c[np.ix_(v,v)],axis=1).T
        bound=known+mat.min(1).sum()
        if bound>=opt-1e-8:return
        m=np.argmax(a[u].sum(1)+a[:,u].sum(0))
        for l in mat[m].argsort():
            if bound+mat[m,l]-mat[m].min()<opt-1e-8:
                branch(f+[(u[m],v[l])],np.delete(u,m),np.delete(v,l))
    try:branch([(32,32)],np.arange(2,21),np.arange(2,21))
    except TimeoutError:return nodes,'timeout'
    return nodes,loss(a,c,I)-opt
proof=table('proof.tsv','hand fold nodes improvement_bits')
controls=table('recovery.tsv','hand fold type exact weighted_accuracy')
for h in hands:
    for j in range(3):
        a,ref=[sum(v for (k,f,s),v in zl.items() if (h==k)==own and fold[f]!=j) for own in [True,False]]
        c=cost(ref)
        nodes,val=certify(a,c)
        print(h,j,nodes,val)
        proof.writerow([h,j,nodes,val])
        for name in ['xor','gf','perm']:
            if name=='xor':p=X[rng.integers(1,32)]
            if name=='gf':p=G[rng.integers(1,len(G))]
            if name=='perm':
                p=I.copy();rng.shuffle(p[2:21])
            changed=a[np.ix_(p.argsort(),p.argsort())]
            if name=='xor':q=best(changed,c,X)
            elif name=='gf':q=best(changed,c,G)
            else:q=fit(changed,c)['perm']
            ok=q[p]==I
            controls.writerow([h,j,name,int(ok[2:21].all()),np.average(ok[2:21],weights=a[2:21].sum(1))])
