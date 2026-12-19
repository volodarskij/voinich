 print('gain star, other',*[np.mean([v for _,s,v,i,k in first if s==t]) for t in (True,False)])
 length=np.log([len(r['seq']) for r in R])
 ii,jj=np.triu_indices(56,1)
 mask=np.array([ids[i][:5]==ids[j][:5] for i,j in zip(ii,jj)])
 i,j=ii[mask],jj[mask]
 H=np.column_stack([length[i]+length[j],abs(length[i]-length[j]),length[i]*length[j],*[np.isin(i,g) for g in G]])
 T=np.zeros_like(S);T[i,j]=S[i,j]-H@np.linalg.lstsq(H,S[i,j],rcond=None)[0];T+=T.T
 v=np.zeros(N+1)
 for g in G:
  o=np.vstack([g,g[rng.random((N,len(g))).argsort(1)]])
  v+=T[o[:,:-1],o[:,1:]].sum(1)
 print('length adjusted',v[0]/52,test(v[0],v[1:]))
