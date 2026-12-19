"""Positions of comparable local samples from f69v. No data from their labels enter the predictors."""
from centers import *
import json,math
X=1860;Y=1710
def panels2():
    q=json.loads((B/'concordance.json').read_text())
    for a,kind,z,t,box,_ in q['rows']:
        if a.startswith('f69v.') and kind=='@Ri' and int(a.split('.')[1]) not in (5,7,14,17,18,27,29):
            x,y,r,b=box;cx=int((x+r)/2);cy=int((y+b)/2)
            angle=round(-math.degrees(math.atan2(Y-cy,X-cx)))
            yield int(a.split('.')[1]),cx,cy,angle,z,t
if __name__=='__main__':write('panels2.tsv','num x y angle ZL IT',panels2())
# Centre length unit based on the 1.52x display, not the Explorer boxes.
# Row, selected sign at that place, horizontal and vertical coordinate
# in the contact-sheet viewport, diameter, correction in degrees.
samples=[
 (4,'o',91,141,29,10),(4,'a',337,90,35,10),
 (6,'o',685,106,42,0),(8,'?',1172,97,35,4),
 (9,'o',165,274,35,3),(10,'o',665,291,35,11),(11,'o',1181,272,36,9),
 (12,'o',250,436,35,7),(13,'o',639,450,35,9),(13,'?',747,432,36,9),
 (15,'o',987,476,35,9),
 (16,'o',282,618,34,4),(19,'a',606,635,35,-2),(20,'a',1140,614,36,-1),
 (21,'o',169,797,38,1),(21,'a',268,808,35,0),
 (22,'o',677,781,35,-1),(23,'a',1027,806,34,1),
 (24,'o',139,983,35,2),(25,'o',581,968,31,0),(26,'o',1084,978,34,0),
 (28,'o',157,1120,39,-10),(30,'o',531,1137,32,-4),(31,'o',961,1158,34,5),(31,'a',1008,1147,35,5)]
def local():
    d={k:(j,x,y,angle) for j,(k,x,y,angle,_,_) in enumerate(panels2())}
    for k,c,xx,yy,size,fix in samples:
        j,x,y,a=d[k]
        ix,iy=xx-470*(j%3),yy-174*(j//3)
        assert 0<ix<470 and 0<iy<174
        u,v=(ix-235)/1.52,(iy-87)/1.52
        cs=cos(radians(a));sn=sin(radians(a))
        yield 'f69v.'+str(k),c,x+u*cs+v*sn,y-u*sn+v*cs,a+fix,size/1.52
if __name__=='__main__':write('local_points.tsv','locus label x y angle diameter',local())
