from pathlib import Path
import numpy as np
from PIL import Image
import csv
D=Path(__file__).resolve().parent
S=D.parents[1]
def read_tsv(name):
 with open(D/name) as f: return list(csv.DictReader(f,delimiter='\t'))
def save(name,rows):
 with open(D/name,'w') as f:
  w=csv.DictWriter(f, fieldnames=rows[0],delimiter='\t',lineterminator='\n')
  w.writeheader();w.writerows(rows)

def scan(green,x0,x1,y):
    # Three rows at their original coordinates, with no interpolation.
    p=np.median(green[y-1:y+2,x0:x1], axis=0)
    lo,hi=np.percentile(p,[10,90])
    flag=p<(lo+hi)/2
    edges=np.flatnonzero(np.diff(np.r_[False,flag,False]))+x0
    return [(int(a),int(b-1)) for a,b in edges.reshape(-1,2) if b-a>=4]
def analyze(proof=False):
    current=None
    rows=[]
    for r in read_tsv('transects.tsv'):
        p=r['id'].split('.')[0]
        if current!=p:
            green=np.asarray(Image.open(S/'cache'/f'{p}.jpg'))[:,:,1].copy()
            current=p
        x0,x1,y=map(int,(r['x0'],r['x1'],r['y']))
        bands=[scan(green,x0,x1,y+d) for d in range(-2,3)]
        if proof:
            print(r['id'],[len(b) for b in bands],bands[2])
            for yy in (y-2,y,y+2):
                profile=np.median(green[yy-1:yy+2,x0-10:x1+10],axis=0)
                lo,hi=np.percentile(profile,[10,90]); sym='@X.o- '
                char=''.join(sym[np.clip(int((v-lo)/(hi-lo)*5),0,5)] for v in profile)
                print(yy,char[:10]+'|'+char[10:-10]+'|'+char[-10:])
        rows.append(dict(**r,runs=' '.join(f'{a}-{b}' for a,b in bands[2]), n0=len(bands[2]),counts=' '.join(str(len(b)) for b in bands)))
    return rows
if __name__=='__main__':save('crossings.tsv',analyze(True))
