from test import *

def grouped(rows,offset,match):
    groups=defaultdict(lambda:[[],[],[]])
    for r in rows:
        if r.kind!='P0':continue
        for j,w in enumerate(r.words):
            if not w:continue
            n=len(r.words)
            left=next((m+1 for m in range(j-1,-1,-1) if r.cuts[m]!='.'),0)
            right=next((m for m in range(j,n-1) if r.cuts[m]!='.'),n-1)
            if offset<0:
                edge=right-j+1
                depth=j-left
                typ='para' if right==n-1 and r.end else 'line' if right==n-1 else 'cut'
            else:
                edge=j-left+1
                depth=right-j
                typ='para' if left==0 and r.start else 'line' if left==0 else 'cut'
            if edge<abs(offset) or depth<1 or edge==abs(offset) and typ=='para':continue
            item=0 if edge>abs(offset) else 1 if typ=='line' else 2
            score=np.array([len(w),features(w)[1]*np.sign(offset),int(w[-1]=='m'),int(w[-1] in 'nr'),int(w[0] in 'sd' and not w.startswith('sh')),int(w.startswith('q'))])
            key={'depth':(r.p,min(depth,4)),'page':(r.p,), 'row':(r.name,), 'exact':(r.p,depth)}[match]
            groups[key][item].append((r,score))
    return groups
def estimate(groups,i,j):
    leaves=defaultdict(list)
    for row in groups.values():
        if not row[i] or not row[j]:continue
        a,b=[np.mean([v for r,v in row[k]],0) for k in (i,j)]
        leaf=re.match('f[0-9]+',row[i][0][0].p).group()
        leaves[leaf].append(np.r_[len(row[i]),(a-b)*len(row[i])])
    if not leaves:return
    d=np.stack([sum(g) for g in leaves.values()])
    est=d[:,1:].sum(0)/d[:,0].sum(0)
    sd=np.sqrt(((d[:,1:]-d[:,0:1]*est)**2).sum(0))/d[:,0].sum(0)
    return (int(d[:,0].sum()),np.round(est,3),np.round(est/(sd+.0001),2),d)
if __name__=='__main__':
 for book,join in [('ZL',True),('IT',True),('ZL',False)]:
  rows=iv.read(book,join=join)
  for offset in [-2,-3,2,3]:
   for match in ['depth','page','row']:
    groups=grouped(rows,offset,match)
    for i,j in [(2,0),(1,0),(2,1)]:
     x=estimate(groups,i,j)
     if x:print(book,join,offset,match,i,j,*x[:3])
