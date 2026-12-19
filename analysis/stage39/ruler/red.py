from measure import *
windows={
 'red_top': (2700,170,1750,670,180),
 'red_left': (2510,480,500,1860,270),
 'red_bottom': (2690,2060,2000,626,0),
 'red_right': (4330,450,536,1900,90),
}
def get_window(k):
    x,y,w,h,rot=windows[k]
    path=pathlib.Path(f'iiif/{k}.jpg')
    url=base+f'{x},{y},{w},{h}/full/{rot}/default.jpg'
    if not path.exists():
        subprocess.run(['curl','-fsSL',url,'-o',str(path)],check=True)
    print(path,url,flush=True)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as threads:
        list(threads.map(get_window,windows))
