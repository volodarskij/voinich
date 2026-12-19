"""Second pass over a few short groups after additional before-l review.
Use only these rectangles in the reader, leaving all older measurements fixed.
"""
from sample import *
from math import sin,cos,radians
# 300 x 118, x start/stop and midline y. Preserve the angle of the full inscription.
review={'f72r3.7':[(26,171,56),(170,210,74),(209,279,75)],
        'f70v2.23':[(53,165,57),(166,232,69)],
        'f71v.9':[(48,141,52),(142,187,57),(186,250,67)]}
def run():
    windows={r['id']:r for r in read('study/zodiac_windows.tsv')}
    out=[]
    for r in read('study/zodiac_groups.tsv'):
        addr=r['id'];j=int(r['group']);old=[int(r[k]) for k in ('x0','y0','x1','y1')]
        updated=old
        if addr in review:
            a,b,c=review[addr][j-1];d=windows[addr]
            x,y,t,w=[int(d[k]) for k in ('x','y','angle','width')]
            dx=(a+b)/2-150;dy=c-59;k=w/300;cs=cos(radians(t));sn=sin(radians(t))
            u=x+(dx*cs+dy*sn)*k;v=y+(-dx*sn+dy*cs)*k
            width=(b-a)*k;height=min(.36*w,max(.60*width+11,37*k))
            rx=(abs(cs)*width+abs(sn)*height)/2
            ry=(abs(sn)*width+abs(cs)*height)/2
            updated=[round(u-rx),round(v-ry),round(u+rx),round(v+ry)]
        out.append([addr,j,int(old!=updated),*old,*updated])
    tbl('review','id group revised old0 old1 old2 old3 x0 y0 x1 y1',out)
    z={(r[0],r[1]):r for r in out}
    results=[]
    for r,s in zip(get('oval_index'),get('oval_frames')[::81]):
        assert s['n']==r['number']
        x,y,d=[float(s[k]) for k in ('x','y','size')]
        u=z[r['locus'],int(r['group'])]
        def space(t):
            a,b,c,e=t
            return min(x-a,c-x,y-b,e-y)/d
        old,now=space(u[3:7]),space(u[7:])
        results.append([r['number'],r['locus'],r['group'],x,y,d,old,now])
    assert len(results)==150
    tbl('oval_gap','number locus group x y diameter before after',results)
    print(sum(r[2] for r in out),'changed, minimum margin',min(r[-2] for r in results),'to',min(r[-1] for r in results))
if __name__=='__main__':run()
