"""Post hoc diagnostic. B fixed, S+W+mixed pairs constrained to be undirected."""
import measure as m
from functools import lru_cache
import csv,ctypes,sys
import numpy as np
from math import sqrt
edge=m.edge
@lru_cache(60000)
def symmetric(x,y):
    out=[]
    for k,f,v in edge(x,y):
        if k==0: out.append((k,f,v))
        else:
            i,j,u,w=f
            a,b=sorted(((i,u),(j,w)))
            out.append((k,(a,b),v if a==b else v/sqrt(2)))
    return out
if __name__=='__main__':
    m.edge=symmetric
    for db in sys.argv[1:]:
        M=m.matrix(db)
        logits=m.predict([0,1,2,3],M,ctypes.CDLL(str(m.root/'solver.so')))
        with open(m.root/f'{db}_sym.tsv','w') as f:
            writer=csv.writer(f,delimiter='\t')
            writer.writerow(['q','L','id','words','i','j','edge','equal','sym'])
            writer.writerows(r+[s] for r,s in zip(M[0],logits))
