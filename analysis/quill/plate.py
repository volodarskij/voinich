"""Diagnostic contact sheets of original sensor windows for inspecting measurements.
The original images are never modified. Labels and lines are outside source pixels.
"""
from lib import *
from PIL import Image,ImageDraw,ImageFont
@lru_cache(maxsize=20)
def font(n,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold'if bold else '')+'.ttf',n)
def plate(path,items,ncol=4,zoom=1,fs=13,threshold=None):
    """[(page,(x,y,x2,y2),label,markx)] where markx is optional."""
    w=max(r[1][2]-r[1][0]for r in items);h=max(r[1][3]-r[1][1] for r in items)
    ww=w*zoom+10;hh=h*zoom+fs+25
    out=Image.new('RGB',(ww*ncol,hh*math.ceil(len(items)/ncol)),'#f5f2ea')
    dr=ImageDraw.Draw(out)
    byp=defaultdict(list)
    for i,r in enumerate(items):byp[r[0]].append((i,r))
    for p,li in byp.items():
        with Image.open(photo(p)) as photoim:
            for i,r in li:
                x=ww*(i%ncol)+5;y=hh*(i//ncol)+fs+18
                left,top,right,bottom=r[1]
                box=photoim.crop((left,top,right,bottom))
                if zoom!=1:box=box.resize((box.width*zoom,box.height*zoom),Image.Resampling.NEAREST)
                out.paste(box,(x,y))
                dr.text((x,y-fs-16),r[2],font=font(fs),fill='#192d2c')
                if len(r)>3:
                    for m,clr in r[3]:
                        a=x+int((m-left)*zoom)
                        dr.polygon([(a-4,y-8),(a+4,y-8),(a,y-1)],fill=clr)
    out.save(B/path)
if __name__=='__main__':
    items=[]
    for r in read('geometry/close.tsv')[:24]:
        p=r['page'];x=int(r['x0']);y=int(float(r['base']))
        items.append((p,(x-50,y-105,x+254,y+44),r['id']+'   '+r['word']+'  '+r['next'],[(x,'#24756b'),(int(r['x1'])+int(r['fwd']),'#af452a')]))
    plate('geometry/nearest.png',items)
    plate('geometry/firsttwo.png',[(p,(x,y,x+420,y+215),s) for p,x,y,s in [
        ('f103r',1260,370,'f103r.5 · sheeky okalor'),('f8r',525,1785,'f8r.9 · sho pcheey')]],1,3,18)
