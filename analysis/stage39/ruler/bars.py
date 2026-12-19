from measure import *
def bar(i):
    data=list(parse())
    *_,X,Y,a=data[i-1]
    dx,dy=round(abs(cos(radians(a)))*67+abs(sin(radians(a)))*43),round(abs(sin(radians(a)))*67+abs(cos(radians(a)))*43)
    rot=round(-a)%360
    x,y=round(X)-dx, round(Y)-dy
    path=pathlib.Path(f'iiif/B{i:02}.jpg')
    url=base+f'{x},{y},{dx*2},{dy*2}/{dx*6},/{rot}/default.jpg'
    if not path.exists():
        subprocess.run(['curl','-fsSL',url,'-o',str(path)],check=True)
    print(path,url,flush=True)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as threads:
        list(threads.map(bar,range(1,47)))
