"""Endpoints measured in the 165 by 139 browser review. Zoom 1.08.
Numbers count from the first o of ZL f57v.3. X,Y are selected without fitting
a dial. Initial estimates supplied by the D=9 grouping in stage32/radial.
"""
from circles57 import *
BORDERS=[
  (69, 96),
  (66, 99),
  (65, 100),
  (65, 100),
  (62, 103),
  (56, 109),
  (55, 110),
  (50, 123),
  (46, 136),
  (38, 126),
  (46, 118),
  (58, 108),
  (56, 110),
  (18, 138),
  (62, 102),
  (52, 112),
  (56, 109), # end of row
  (66, 100),
  (64, 99),
  (65, 100),
  (65, 104),
  (62, 103),
  (62, 107),
  (59, 105),
  (43, 124),
  (37, 132),
  (46, 118),
  (51, 119),
  (58, 108),
  (35, 126),
  (20, 142),
  (64, 100),
  (61, 106),
  (55, 111), # end of row
  (63, 100),
  (52, 114),
  (67, 97),
  (63, 103),
  (60, 105),
  (53, 111),
  (56, 111),
  (34, 135),
  (39, 127),
  (41, 122),
  (45, 120),
  (63, 108),
  (50, 108),
  (24, 139),
  (68, 100),
  (72, 118),
  (56, 111), # end of row
  (66, 98),
  (61, 105),
  (62, 106),
  (57, 107),
  (61, 103),
  (55, 111),
  (51, 112),
  (38, 106),
  (31, 138),
  (41, 123),
  (40, 124),
  (55, 109),
  (54, 112),
  (23, 139),
  (65, 100),
  (62, 109),
  (63, 103), # end of row
]
def at_points(p,ctr=C0,m=np.eye(2)):
    d=(np.asarray(p)-ctr)@m.T
    return np.rad2deg(np.arctan2(d[...,0],-d[...,1]))%360
def start():
    with (H.parents[1]/'stage32/radial/split.csv').open() as f:z=list(csv.DictReader(f))
    z=z[55:]+z[:55]
    a=np.array([float(r['midpoint_deg']) for r in z]);w=np.array([float(r['width_deg']) for r in z])
    assert len(a)==68 and 309<=a[0]<=310
    return a,w
def endpoints():
    a,w=start()
    rad=np.deg2rad(a)
    cx=np.round((846+452*np.sin(rad))*3028/1486)
    cy=np.round((715-452*np.cos(rad))*3769/1850)
    d=(np.array(BORDERS)-82.5)/1.08
    xx=cx[:,None]+np.cos(rad[:,None])*d-.5
    yy=cy[:,None]+np.sin(rad[:,None])*d-.5
    return np.stack((xx,yy),2),cx,cy,a
def run():
    p,cx,cy,a=endpoints()
    _,c,m=next(models())
    left,right=at_points(p,c,m).T
    width=(right-left)%360
    ctr=(left+width/2)%360
    positions=[]
    with (H/'symbols.tsv').open() as f:z=[r for r in csv.DictReader(f,delimiter='\t') if r['source']=='ZL']
    for i,r in enumerate(z):
        positions.append((i+1,1+i//17,1+i%17,r['symbol'],int(cx[i]),int(cy[i]),-a[i],*BORDERS[i],left[i],right[i],width[i],ctr[i],(ctr[(i+1)%68]-ctr[i])%360))
    assert len(positions)==68
    table('boxes57','number row column code x y clockwise left right start end deg_span mid next',positions)
if __name__=='__main__':run()
