"""Coordinates from independent edition and Yale IIIF. Does not read the EVA text in selecting angles."""
import sys,math,re,itertools
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
B=Path(__file__).resolve().parent
A=B.parent
sys.path.insert(0,str(A/'stage35'))
from source import fol,write,load,read,FILES
D=A/'stage38/numbers/ordinal'
def coord():
    return load(D/'key.tsv')
def seconds(clock):
    h,m=map(int,clock.split(':'))
    return (h*60+m)%720
def groups(items,attr):
    g=defaultdict(list)
    for t in items:g[t[attr]].append(t)
    return g
def geometry():
    for panel,rings in itertools.groupby(coord(),lambda t:t['ring'].split('.')[0]):
        z=fol(panel);oid=z['service'].split('/')[-1]
        loc={r[0]:r[3] for r in z['lines']}
        q=groups(list(rings),'ring')
        # Shared centre, one radius per band. Remove extreme layout errors.
        data=[]
        for j,(k,g) in enumerate(q.items()):
            for r in g:
                if loc.get(r['row']):
                    x,y=np.array(loc[r['row']]).reshape(2,2).mean(0)
                    data.append([x,y,j])
        x,y,k=np.asarray(data).T
        X=np.column_stack([2*x,2*y,np.eye(len(q))[k.astype(int)]])
        keep=np.ones(len(x),bool)
        for t in range(4):
            beta=np.linalg.lstsq(X[keep],(x*x+y*y)[keep],rcond=None)[0]
            cx,cy=beta[:2]
            rr=np.sqrt(np.abs(beta[2:]+cx**2+cy**2))
            keep=np.abs(np.hypot(x-cx,y-cy)-rr[k.astype(int)])<145
        yield panel,oid,(round(cx),round(cy)),np.rint(rr).astype(int).tolist()
if __name__=='__main__':
    for g in geometry():print(g)
