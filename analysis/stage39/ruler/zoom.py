from measure import *
def zoom(i):
    data=list(parse())
    *_,x1,y1,d1=data[i-1]
    *_,x2,y2,d2=data[i%len(data)]
    X,Y=(x1+x2)/2,(y1+y2)/2
    a=angle(X,Y)
    dx,dy=round(abs(cos(radians(a)))*133+abs(sin(radians(a)))*68),round(abs(sin(radians(a)))*133+abs(cos(radians(a)))*68)
    rot=round(-a)%360
    x,y=round(X)-dx, round(Y)-dy
    path=pathlib.Path(f'iiif/T{i:02}.jpg')
    url=base+f'{x},{y},{dx*2},{dy*2}/{dx*6},/{rot}/default.jpg'
    if not path.exists():
        p=subprocess.run(['curl','-fsSL',url,'-o',str(path)])
        if p.returncode:
            rot=round(-a/90)*90%360
            url=base+f'{x},{y},{dx*2},{dy*2}/{dx*6},/{rot}/default.jpg'
            subprocess.run(['curl','-fsSL',url,'-o',str(path)],check=True)
    print(path,url,flush=True)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as threads:
        list(threads.map(zoom,[1,5,7,9,12,15,19,21,23,34,39,42,44]))
