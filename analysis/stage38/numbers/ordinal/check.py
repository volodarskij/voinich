"""Independent geometry and alternative implementation of the scoring."""
from cards import rings,fol,D,write
from ordinal import np,data,trial,load
groups=data()
ok={}
coords=[]
for ring,rows in rings().items():
    loc={x[0]:x[3] for x in fol(rows[0][0])['lines']}
    xy=np.array([np.array(loc[row]).reshape(2,2).mean(0) for p,row,c in rows if loc.get(row)])
    v=xy-xy.mean(0)
    angle=np.degrees(np.arctan2(v[:,1],v[:,0]))
    delta=(np.roll(angle,-1)-angle)%360
    turns=round(np.sum(delta)/360)
    if turns==1:ok[ring]=groups[ring]
    coords.append(dict(ring=ring,boxes=len(xy),turns=turns,angles=' '.join(map(str,np.round((angle+90)%360).astype(int)))))
write(D/'angles.tsv',coords)
_,summary,_=trial(ok,'geometry')
write(D/'geometry.tsv',[summary])
for r in load(D/'by_ring.tsv'):
    if r['mode']=='ideal':continue
    values=[x['count'] if r['mode']=='main' or not x['uncertain'] else -1 for x in groups[r['ring']]]
    n=len(values)
    for k,b in [('cycle',3),('direct',n)]:
        scores=[]
        for seq in values,values[::-1]:
            for i in range(n):
                scores.append(sum((0 if j%b==0 else j%b+1)==x for j,x in enumerate(seq[i:]+seq[:i])))
        assert max(scores)==int(r[k])
print('All ring scores checked')
