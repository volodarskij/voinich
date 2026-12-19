from line_seed import *
from source import fol,load
from PIL import Image
cache=D.parents[1]/'stage38/cache'
def path(p):
    for sub in ['stage38/cache','stage35/trace/scans','stage34/room/scans']:
        file=D.parents[1]/sub/(p+'.jpg')
        if file.exists():return file

def measure(p,names,skips):
    file=path(p)
    f=fol(p)
    if not file or not f:
        skips['missing']+=len(names);return []
    im=Image.open(file)
    if im.size!=(f['width'],f['height']):
        skips['size']+=len(names);return []
    gray=np.asarray(im.convert('L'))
    words=defaultdict(list);glyphs=defaultdict(list)
    for i,w in enumerate(f['words']):words[w[1]].append((i,w))
    for g in f['glyphs']:glyphs[g[0]].append(g)
    out=[]
    for j,(loc,kind,container,box,base) in enumerate(f['lines']):
        if loc not in names:continue
        if not base or not base[4] or base[-1] or not words[j]:
            skips['baseline']+=1;continue
        h=base[4]
        i,w=words[j][0]
        if not glyphs[i] or w[0]!=loc+'.w1':
            skips['first']+=1;continue
        _,char,b,tier,conf,trust=glyphs[i][0]
        if not b or tier!='T1' or not w[3] or not w[3].startswith(char):
            skips['glyph']+=1;continue
        x,y,u,v=b
        if min(x,y)<0 or u>im.width or v>im.height or min(v-y,u-x)<4:continue
        patch=gray[y:v,x:u]
        lo,hi=np.percentile(patch,[5,90])
        if hi-lo<18:continue
        threshold=lo+.55*(hi-lo)
        ink=np.flatnonzero((patch<threshold).sum(1)>=2)
        if len(ink)<4:continue
        height=(ink[-1]-ink[0]+1)/h
        gaps=[];free=[]
        for (_,l),(_,r) in zip(words[j],words[j][1:]):
            if not l[8] or not r[8]:continue
            gap=r[8][0]-l[8][2]
            if not 0<=gap<=5*h:continue
            gaps.append(gap/h)
            mid=(r[8][0]+l[8][2])/2
            yy=base[0]+mid*base[1]
            if base[5]:
                z=(mid-base[6])/base[7]
                yy=base[8]+base[9]*z+base[10]*z*z
            top=int(yy-2*h)
            if top<5*h or mid<h or mid>im.width-h:continue
            region=gray[top-int(5*h):top,int(mid-.35*h):int(mid+.35*h)][::-1]
            if not region.size:continue
            local=np.percentile(region,85)-max(22,.4*(hi-lo))
            dark=(region<local).mean(1)>=.15
            hit=np.flatnonzero(dark[1:]&dark[:-1])
            free.append(hit[0]/h if len(hit) else 5.)
        if len(free)<2:
            skips['gaps']+=1;continue
        out.append(dict(line=loc,page=p,glyph=char,x=x,y=y,right=u,bottom=v,xh=h,box_h=(v-y)/h,height=height,
            large=int(height>=3),gap=np.median(gaps),space=np.median(free),samples=len(free),
            source=file.parent.parent.name,trust=','.join(trust or []),grade=f['grade']))
    return out

if __name__=='__main__':
    pages=defaultdict(set)
    for r in read('ZL'):
        if r.kind=='P0':pages[r.p].add(r.name)
    skips=Counter();out=[]
    for p,names in pages.items():out.extend(measure(p,names,skips))
    print(len(out),len(set(r['page'] for r in out)),skips)
    write(D/'layout-scan.tsv',out)
