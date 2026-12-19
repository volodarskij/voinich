from measure import *
windows={
 'north': (3110,252,720,228,0,2),
 'east': (4650,1190,255,620,270,2),
 'southeast': (4610,1720,280,400,270,3),
 'south': (3680,2500,530,250,180,3),
 'west': (2470,1030,210,1010,90,1),
 'southwest': (2520,1900,380,445,180,2),
 'northeast': (4210,390,630,678,0,2),
 'northwest': (2550,420,622,560,0,2),
}
def get_window(k):
    x,y,w,h,rot,z=windows[k]
    path=pathlib.Path(f'iiif/{k}.jpg')
    url=base+f'{x},{y},{w},{h}/{w*z},/{rot}/default.jpg'
    if not path.exists():
        subprocess.run(['curl','-fsSL',url,'-o',str(path)],check=True)
    print(path,url,flush=True)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as threads:
        list(threads.map(get_window,windows))
