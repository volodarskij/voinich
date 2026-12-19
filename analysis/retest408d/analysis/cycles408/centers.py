"""Centres chosen on the five 782 x 242 CSS views, before model fitting."""
from math import cos,sin,radians
from core import *
panels=[
(5,1345,1406,-28,426,124,-25,24),
(14,2360,1370,-145,483,108,-144,24),
(18,2410,1850,166,402,170,166,25),
(27,1537,2215,50,426,148,53,26),
(29,1294,1999,21,374,96,23,24)]
def centers():
    for n,x,y,theta,xr,yr,angle,size in panels:
        a=radians(-theta);u=(xr-391)/3;v=(yr-121)/3
        yield 'f69v.'+str(n),x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),angle,size
if __name__=='__main__':write('centers.tsv','locus x y angle size',centers())
