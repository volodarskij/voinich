"""Manual windows on the chart. All positions are in the original Yale photos."""
from borders import *
# Vertical extents for the browser review at 1.08 px per photosite.
YBOUNDS={7:(15,96),8:(44,112),9:(15,96),11:(41,97),
         24:(24,90),25:(49,118),26:(17,97),28:(33,96),
         41:(19,101),42:(39,111),43:(28,94),45:(23,95),
         58:(22,116),59:(53,131),60:(45,131),62:(44,122)}
# Five other samples for k/m/f/t and three crosswalks, with windows
# measured in the separate 323 x 193 review at scale 1.25.
EXTRA=[
('5.5','m',1460,991,30,89,217,43,122),
('5.14','k',2147,1070,-47,128,191,63,150),
('2.51','k',633,1145,74,126,194,61,159),
('4.17','k',2321,1899,-127,129,192,64,151),
('5.10','f',1895,913,-17,119,208,60,143),
('5.23','t',2215,1761,-122,111,211,74,144),
('5.8','@170;',1757,900,-3,122,181,91,129),
('5.18','@171;',2270,1350,-79,107,246,21,121),
('4.26','@172;',1110,1846,122,85,145,85,135)]
def make(label,glyph,x,y,angle,left,right,top,bottom,zoom=1.08,w=165,h=139):
    c=np.deg2rad(angle)
    i,j=(left+right-w)/2/zoom,(top+bottom-h)/2/zoom
    u=x+i*np.cos(c)+j*np.sin(c)-.5
    v=y-i*np.sin(c)+j*np.cos(c)-.5
    return ['f57v.'+label,glyph,u,v,((right-left)+(bottom-top))/2/zoom,(angle+180)%360-180,(right-left)/zoom,(bottom-top)/zoom]
def vals():
    rows=[]
    with (H/'boxes57.tsv').open() as f:
        for i,z in enumerate(csv.DictReader(f,delimiter='\t'),1):
            if i not in YBOUNDS:continue
            rows.append(make('3.'+str(i),z['code'],int(z['x']),int(z['y']),float(z['clockwise']),*BORDERS[i-1],*YBOUNDS[i]))
    for args in EXTRA:rows.append(make(*args,zoom=1.25,w=323,h=193))
    return rows
if __name__=='__main__':table('frames','name symbol x y size angle width height',vals())
