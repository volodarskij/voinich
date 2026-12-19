"""Independent point list on 1006197. Coordinates refer to the unrotated original at Yale.
Window coordinates in the two source CSVs refer to two preview scales of the whole photo.
"""
from sides import *
from math import hypot,degrees,atan2
from core import B
import numpy as np
from PIL import Image
T=(6855.,1700.)
S=(6865.,1670.)
C=np.array([6854,1704])
def tophoto(x,y):
    return T[0]+(x-568)/.996,T[1]+(y-550)/.996
def tobig(x,y):
    return S[0]+(x-499)/.433,S[1]+(y-481.5)/.433
def where(s):
    return (np.degrees(np.arctan2(s[...,0],-s[...,1]))+360)%360
def load(id):
    r=next(q for q in read('images.tsv') if int(q['image'])==1006000+id)
    with Image.open(B/r['path']) as im:a=np.asarray(im)
    assert a.shape==(int(r['height']),int(r['width']),3)
    return a
def anchors():
    for source,fn in [('small',tophoto),('large',tobig)]:
        n=0
        for line in (HERE/(source+'.csv')).read_text().splitlines()[1:]:
            b,p=line.split(',')
            for pos,parts in enumerate(p.split(),1):
                u,v,*l=parts.split(':')
                n+=1
                x,y=fn(int(u),int(v));z=np.array([x,y])-C
                yield (source[0].upper()+str(n),source,int(b),pos,x,y,'-'.join(l) or 'clear',hypot(*z),where(z))
def run():
    aa=list(anchors())
    table('objects','id series sector pos x y status radius angle',aa)
    for name in ['small','large']:
        c=Counter(key for id,src,b,p,x,y,key,r,t in aa if src==name)
        print(name,c)
    supplied=[4,4,4,3,4,4,5,6,6,6,7,7,6,5,5,5]
    big=[8,7,7,8,9,9,8,7]
    summary=[]
    for src,ref in [('small',supplied),('large',big)]:
        for i,k in enumerate(ref,1):
            sel=[a for a in aa if a[1]==src and a[2]==i]
            c=Counter(a[6] for a in sel)
            summary.append([src,i,k,c['clear'],c['j'],c['s'],c['b'],' '.join(a[0] for a in sel)])
    table('star_count','series sector published_row separate tip small_spot dark_spot ids',summary)
if __name__=='__main__':run()
