"""Post-pilot additional comparisons, all restricted to test pages."""
from compare import *
def data(name):
 return list(csv.DictReader(open(name+'.tsv'),delimiter='\t'))
D=data('distances')
def predicts(k):return np.array([d[k] for d in D])
L={r['line']:r for r in data('loci') if r['book']=='ZL'}
def context(s):
 locus,number=s['id'].split('.w')
 i=int(number)-1
 row=L.get(locus)
 if not row or row['words'].split('|')[i:i+1]!=[s['word']]:return 'unknown'
 marks=row['cuts'].split('|') if row['cuts'] else []
 return 'weak' if ',' in marks[max(0,i-1):i+1] else 'solid'
solid=np.array([context(r)=='solid' for r in rr])
W=field('word')
def metrics(t,q):
 return dict(group=t,n=int(q.sum()),high=int((high&q).sum()),loop=int((loops[1]&q).sum()),rn_r=int(((predicts('sm_rn')=='r')&q).sum()),rm_r=int(((predicts('sm_rm')=='r')&q).sum()),lg_m=int(((predicts('lg_rm')=='m')&q).sum()),lg_r=int(((predicts('lg_rm')=='r')&q).sum()))
def averages():
 S=[]
 for p in pages:
  for e in ('m','r','n'):
   Q=(pa==p)&(term==e)
   M=V[Q].mean(axis=0)
   S.append(dict(page=p,terminal=e,N=int(Q.sum()),top=M[1:3,1:4].mean(),bridge=M[6,2],right=M[6:10,4].mean(),foot=M[8,3],high=high[Q].mean(),loop=loops[1][Q].mean(),class_r=(predicts('sm_rn')[Q]=='r').mean()))
 write('local.tsv',S)
 for t in ('top','bridge','foot','right','loop','high','class_r'):
  feat=np.array([r[t] for r in S]).reshape(-1,3)
  print(t,feat.mean(axis=0).round(4),'m>r',sum(feat[:,0]>feat[:,1]),'m>n',sum(feat[:,0]>feat[:,2]))
def paired():
 alt=dict()
 for suf in ('r','in','iin','l'):
  alt[suf]=[(i,np.flatnonzero(test&(pa==pa[i])&(W==W[i][:-1]+suf))) for i in np.flatnonzero(test&(seq=='m'))]
 links=[]
 for k,items in alt.items():
  for i,js in items:
   if not len(js):continue
   for j in js:
    links.append(dict(suffix=k,main=rr[i]['id'],word=W[i],control=rr[j]['id'],pair=W[j],position=int(last[i]==last[j]),both_last=int(last[i] and last[j]),both_solid=int(solid[i] and solid[j]),d_right=abs(int(rr[i]['right'])-int(rr[j]['right'])),main_high=int(high[i]),pair_high=int(high[j]),main_loop=int(loops[1][i]),pair_loop=int(loops[1][j])))
 write('pairs.tsv',links)
 for t,proj in [('short',V[:,6:10,:3]),('long',V[:,:10,:]),('a',A[:,:,:10])]:
  for k in ('in','iin'):
   result=[]
   for (i,rs),(idx,js) in zip(alt['r'],alt[k]):
    assert i==idx
    if not len(rs) or not len(js):continue
    score=lambda ii:np.sqrt(((proj[ii].mean(axis=0)-proj[i])**2).mean())
    result.append((W[i],score(rs)<score(js)))
   print(t,k,'n',len(result),'r closer',sum(z for w,z in result),'dam',sum(w=='dam' for w,z in result),'r closer if dam',sum(w=='dam' and z for w,z in result))
 S=[]
 for e in ('m','r','in','iin'):
  q=test&(seq==e)
  for name,sub in [('exact',W=='da'+e),('exact_solid',(W=='da'+e)&solid),('solid',solid),('last',last),('inner',~last),('da',da),('other',~da)]:
   S.append(metrics(name+'_'+e,q&sub))
 for k,items in alt.items():
  ip=np.zeros(N,dtype=bool)
  jp=np.zeros(N,dtype=bool)
  for i,js in items:
   if len(js):ip[i]=True;jp[js]=True
  for name,sub in [('all',test),('exact',W=='da'+k),('other',~da)]:
   S.append(metrics('control_'+k+'_'+name,jp&sub))
   S.append(metrics('matched_m_'+k+'_'+name,ip&(exact if name=='exact' else sub)))
 write('matched.tsv',S)
if __name__=='__main__':
 averages();paired()
