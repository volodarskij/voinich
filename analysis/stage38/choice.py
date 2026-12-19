from variants import *
def main():
 rng=np.random.default_rng(388619)
 N=20000;y=labels('heads',0);t=Trial(y,'sheet',2)
 good=t.goal[0]!=0
 i,j=t.i[good],t.j[good];w=t.goal[0,good]*t.w[good]
 opts=[(u,v,d)for u,v in combinations(range(6),2)for d in range(6)if d not in (u,v)]
 assert len(opts)==60 and opts[0]==(0,1,2)
 out=[];ranked=[]
 for book,ed,join in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  data=read(ed,join)
  for nxt in [0,1]:
   pool=defaultdict(list);slots=[];idx=defaultdict(list)
   for r in data:
    if not r.kind.startswith('P') or r.p not in ids:continue
    p=ids.index(r.p)
    if y[p]<0:continue
    cuts=['L']+r.cuts+['R']
    for k,s in enumerate(r.words):
     if s not in SIX:continue
     a,b=cuts[k:k+2]
     fix=(a in ('L','<->','<~>'),b in ('R','<->','<~>'),','in(a,b))
     if nxt:fix+=(b=='.'and k+1<len(r.words)and r.words[k+1].startswith('a'),)
     pool[sheets[p],fix].append(len(slots))
     idx[p].append(len(slots));slots.append(SIX.index(s))
   W=np.tile(np.array(slots,dtype=np.int8),(N,1))
   for v in pool.values():
    if len(set(W[0,v]))>1:W[1:,v]=rng.permuted(W[1:,v],axis=1)
   z=np.zeros((6,n,N),dtype=np.int8)
   for p,v in idx.items():
    for k in range(6):z[k,p]=np.any(W[:,v]==k,axis=1)
   delta=z[:,i]-z[:,j]
   results=np.stack([.5+.5*w@np.sign(delta[u]+delta[v]-delta[d])for u,v,d in opts])
   null=results.max(axis=0)
   for a,(u,v,d) in enumerate(opts):
    r=results[a]
    row=dict(book=book,next_a=nxt,plus=SIX[u]+' '+SIX[v],minus=SIX[d],observed=round(r[0],6),p_fixed=round(np.mean(r>=r[0]-1.e-10),6),p_max=round(np.mean(null>=r[0]-1.e-10),6),mean_best=round(np.mean(null[1:]),6),N=N)
    ranked.append(row)
    if a==0 or a==np.argmax(results[:,0]):out.append(row)
 write(T/'choice.tsv',out);write(T/'ranked.tsv',ranked)
if __name__=='__main__':main()
