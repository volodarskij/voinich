"""All coordinates read at native magnification or fixed microscope settings.
Pixel coordinates measured in the original, straightened browser viewport.
"""
from pathlib import Path
import sys
N=Path(__file__).resolve().parent
sys.path.insert(0,str(N.parent/'rim'))
from geometry import *
from core import data,flat,units
import json,math,itertools
C1=np.array([1304.,1850.])
A1=(-15,16,41,69,96,127,160,192,220,253,282,313)
M1=[
  '178 174 100 211 166 221 129 251 164 289 120 317 170 342 158 397 164 453',
  '189 128 168 191 135 243 183 243 154 304 158 364 160 421',
  '175 88 141 134 182 170 122 195 176 241 128 250 160 296 167 370 164 439',
  '199 118 155 146 201 187 110 189 157 225 111 252 185 281 136 306 163 352 133 391 165 435 170 490',
  '228 110 192 143 175 192 211 230 173 270 210 317 180 363 195 429',
  '203 117 161 157 201 191 113 200 155 222 120 252 180 266 142 309 178 340 174 400 180 460',
  '225 129 193 161 225 199 148 207 127 255 188 253 154 305 206 306 171 370 190 431 190 499',
  '202 158 176 200 143 228 196 238 159 276 193 316 177 363 178 425',
  '222 119 179 154 144 194 211 192 167 244 136 289 192 295 164 355 166 412',
  '162 86 128 117 156 153 97 164 126 218 132 290 139 370 130 434',
  '175 107 123 146 183 160 89 183 146 210 93 273 146 277 136 345 129 419 142 482',
  '206 113 164 151 109 180 189 190 153 238 118 284 191 281 160 326 128 367 182 399 144 437 163 505']
# Outer left serrated angle, point, join with red and blue at the base.
# Upper right may lie outside the given viewport. Approximate vertices.
V1=[
  (46,207,251,40,178,567),(98,191,218,37,167,571),(79,166,215,0,185,564),
  (42,194,241,21,181,567),(114,175,290,21,198,556),(74,178,267,23,190,554),
  (65,189,289,35,201,573),(119,191,260,39,188,560),(86,183,286,3,179,563),
  (50,154,228,-41,147,543),(31,152,254,-3,154,570),(54,159,253,2,166,562)]
def outside(c,a,r):
    u=np.deg2rad(a)
    return np.rint(c+r*np.array([np.sin(u),-np.cos(u)])).astype(int)
def physical(frame,u,v):
    im,x,y,angle,zoom,w,h=frame
    a=np.deg2rad(angle)
    p=(u-w*.5)/zoom;q=(v-h*.5)/zoom
    return x+p*np.cos(a)+q*np.sin(a),y+q*np.cos(a)-p*np.sin(a)
def stars():
    for i,a in enumerate(A1):
        x,y=outside(C1,a,424)
        frame=(194,int(x),int(y),-a,1.15,335,600)
        pts=np.array(list(map(int,M1[i].split()))).reshape(-1,2)
        v=np.array(V1[i]).reshape(3,2)
        area=abs(np.linalg.det((v[1:]-v[0])/1.15))*.5
        yield i+1,frame,pts,v,area
def tbl(name,header,r):
    write('near/'+name+'.tsv',header,([f6(v) for v in z] for z in r))
def rr(name):return read('near/'+name+'.tsv')
def main():
    out=[];p=[];corners=[]
    for i,v,pts,f,area in stars():
        q='f67r1.'+str(i+7)
        for j,(u,w) in enumerate(pts,1):
            x,y=physical(v,u,w)
            theta=np.rad2deg(np.arctan2(x-C1[0],C1[1]-y))%360
            radius=math.hypot(x-C1[0],y-C1[1])
            p.append([i,j,u,w,x,y,theta,radius,int((i,j)==(5,3))])
        for j,(u,w) in enumerate(f,1):
            x,y=physical(v,u,w)
            corners.append([i,j,x,y])
        out.append([i,*v,len(pts),area,q,*[data(ed)[q][1] for ed in ('ZL','IT')]])
    print(sum(x[8] for x in out),[x[8] for x in out],np.round(np.array([x[9] for x in out])*.001,1))
    tbl('wedges','id image x y angle zoom width height count area locus ZL IT',out)
    tbl('little','wedge n u v x y theta radius note',p)
    tbl('corners','wedge vertex x y',corners)
if __name__=='__main__':main()

