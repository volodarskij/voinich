import math, pathlib, subprocess, concurrent.futures
from math import sin,cos,radians
base='https://collections.library.yale.edu/iiif/2/1006194/'
def spec(angle):
    a=radians(angle)
    cx=1163+1156*sin(a)
    cy=1390-1177*cos(a)
    dx=round(401*abs(cos(a))+122*abs(sin(a)))
    dy=round(401*abs(sin(a))+122*abs(cos(a)))
    x,y=round(2500+cx)-dx, round(100+cy)-dy
    if angle in (75,105): return (4460, y, 470, 838, 270)
    w,h=2*dx,2*dy
    return (x,y,w,h,(-angle)%360)
def get(angle):
    x,y,w,h,r=spec(angle)
    path=pathlib.Path(f'iiif/{angle:03}.jpg')
    url=base+f'{x},{y},{w},{h}/full/{r}/default.jpg'
    print(path,url,flush=True)
    if not path.exists():
        subprocess.run(['curl','-fsSL','--retry','0',url,'-o',str(path)],check=True)
if __name__=='__main__':
    pathlib.Path('iiif').mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(4) as threads:
        list(threads.map(get,range(15,360,30)))
