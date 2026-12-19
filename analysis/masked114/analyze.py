from data import *
D=dict(np.load(P/'masked.npz'));t=y[test];p=pages[test]
L=np.array([v.split('.w')[0] for v in a['words'][test]])
lines=np.unique(L);rng=np.random.default_rng(116)
groups=[np.where(np.char.startswith(lines,page+'.'))[0] for page in np.unique(p)]
draw=np.hstack([rng.choice(g,(5000,len(g))) for g in groups])
R={'eva':np.load(V/'all.npz')['evaJoint'],'original':np.load(V/'all.npz')['separate']}
for file in sorted(P.glob('*.npy')):R[file.stem]=np.load(file)
for name in ['eva','r2','r4','rpara','rlong']:
 if name in R:
  for i in range(3):R[name+'+opt'+str(i)]=.8*R[name]+.2*R['opt'+str(i)]
score=[];cases=[];m={};out=[]
for name,q in R.items():
 assert np.allclose(q.sum(1),1)
 pred=q.argmax(1);hit=(pred==t).astype(float);b=-np.log2(q[np.arange(len(t)),t]);m[name]=(hit,b)
 for page in ['all',*np.unique(p)]:
  w=(p==page) if page!='all' else np.ones(len(t),bool)
  score.append([name,page,w.sum(),int(hit[w].sum()),hit[w].mean(),(np.argsort(-q[w])[:,:3]==t[w,None]).any(1).mean(),b[w].mean()])
  if page=='all':print(name,*np.round(score[-1][3:],5))
 for j,i in enumerate(np.flatnonzero(test)):
  cases.append([name,p[j],a['words'][i],D['loc'][i,0],abc[t[j]],abc[pred[j]],q[j,pred[j]],b[j]])
for u,v in [('eva','opt0'),('eva','opt1'),('eva','opt2'),('eva','eva+opt1'),('eva','eva+opt2'),('r2','r32'),('rpara','rlong'),('rlong','rlong+opt1'),('r1','r2'),('r2','r4'),('r4','r8'),('r8','r16'),('r16','r32'),('r2','rword'),('rword','rline'),('rline','rpara'),('r2','rstate'),('r2','r2+opt1'),('rpara','rpara+opt1')]:
 if v not in m or u not in m:continue
 gain=m[v][0]-m[u][0];bits=m[u][1]-m[v][1]
 sums=np.array([[sum(L==l),gain[L==l].sum(),bits[L==l].sum()] for l in lines])
 N,A,B=sums[draw].sum(1).T
 out.append([u,v,sum(gain>0),sum(gain<0),gain.mean(),*np.percentile(A/N,[2.5,97.5]),bits.mean(),*np.percentile(B/N,[2.5,97.5])])
save('scores','model page n hits accuracy top3 bits',score)
save('changes','base candidate gains losses delta lo hi savedBits loBits hiBits',out)
save('cases','model page word glyphIndex actual predicted confidence bits',cases)
