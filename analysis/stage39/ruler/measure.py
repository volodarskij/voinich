from get import *
from PIL import Image
from math import degrees, atan2
def xy(k,x,y):
    with Image.open(f'iiif/{k:03}.jpg') as im: W,H=im.size
    X,Y,w,h,d=spec(k)
    a=radians(-d)
    return X+w/2+(x-W/2)*cos(a)-(y-H/2)*sin(a), Y+h/2+(x-W/2)*sin(a)+(y-H/2)*cos(a)
def angle(X,Y): return degrees(atan2((X-3663)/1156,(1490-Y)/1177))%360
def parse():
    for k in open('ends.txt'):
        if not k.strip():continue
        tile,*pts=map(int,k.split())
        for A,B,H,n in zip(*[iter(pts)]*4):
            X,Y=xy(tile,(A+B)/2,H)
            yield tile,A,B,H,n,X,Y,angle(X,Y)
if __name__=='__main__':
    data=list(parse())
    for i,(k,A,B,H,n,X,Y,d) in enumerate(data):
        nex=data[(i+1)%len(data)]
        print(f'{i+1:2} {k} {A:3} {B:3} {n} x{X:.0f} y{Y:.0f} {d:.1f} delta {((nex[-1]-d)%360):.1f}')
