from measure import *
import numpy as np
from math import hypot
def lines(i,t):
    inst=np.asarray(Image.open(f'iiif/T{i:02}.jpg'),dtype=float)
    y1,y2,x1,x2,dy=t
    for y in [y1,y2]:
        score=[]
        for x in range(x1,x2,2):
            z=y+round((x-x1)*dy/(x2-x1))
            p=inst[z-10:z+10,x-3:x+3,:].mean(axis=(0,1))
            score.append(p[0]-p[2]-0.45*p[1])
        peaks=[(round(v),x1+2*j) for j,v in enumerate(score) if j>=9 and j<len(score)-9 and v==max(score[j-9:j+10])]
        print('T',i,y,sorted(peaks,key=lambda p:p[1]))
if __name__=='__main__':
    for i,coords in {
      1:(245,298,124,740,-11),5:(565,633,235,945,-43),7:(585,656,250,940,-50),9:(450,511,250,875,9),
      12:(192,232,40,770,4),15:(465,539,260,800,-22),19:(535,621,296,943,45),21:(473,540,218,864,-10),
      23:(279,362,202,729,0),34:(508,582,330,845,21),39:(530,607,328,899,0),42:(529,604,281,915,-1),44:(414,478,173,861,-8)
    }.items(): lines(i,coords)
