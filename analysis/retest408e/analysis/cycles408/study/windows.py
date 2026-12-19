"""Coordinates for 299 MS 408 captions, marked in pixels of the Yale scans.
A simulated rotation here only describes an orientation for viewing the intact photograph.
"""
from corpus import *
import json,math
from math import sin,cos,radians,degrees,atan2
def source():
    d=json.loads((HERE.parent/'concordance.json').read_text())
    return d,[r for r in d['rows'] if r[1].endswith('Lz')]
def initial():
    ref={r['page']:tuple(int(r[c]) for c in ['image','center_x','center_y']) for r in core.read('calendar_readings.tsv')}
    d,items=source()
    out=[]
    for a,t,z,i,box,w in items:
        img,cx,cy=ref[pg(a)]
        if box:
            x,y,r,b=box;px,py=(x+r)/2,(y+b)/2
            theta=atan2(cx-px,cy-py)
            span=(r-x)*abs(cos(theta))+(b-y)*abs(sin(theta))
            span=max(148,span*1.3,span+62)
            angle=round(degrees(theta))
        else:
            px,py,span,angle=cx,cy,650,0
        out.append((a,img,round(px),round(py),angle,round(span),int(bool(box))))
    return out
def move(row,dx,dy,da,ratio):
    _,_,x,y,theta,span,*_=row
    cs=cos(radians(theta));sn=sin(radians(theta))
    unit=span/300
    return (round(x+(cs*dx+sn*dy)*unit),round(y+(-sn*dx+cs*dy)*unit),round((theta+da+180)%360-180),round(span*ratio))
def adjust(stages):
    rows={r[0]:r for r in initial()}
    for stage in stages:
        for a,v in stage.items():
            r=rows[a]
            if v[0]=='@':coords=tuple(v[1:])
            else:coords=move(r,*v)
            rows[a]=(*r[:2],*coords,r[-1])
    return list(rows.values())
def run():
    from corrections import moves
    table('zodiac_windows.tsv','id image x y angle width original_box',adjust(moves))
if __name__=='__main__':run()
