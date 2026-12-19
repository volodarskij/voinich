"""Approximate position of every ZL group within each of the 299 reviewed labels.
A triplet x0,x1,y is in the rotated review view 300 x 118. No scan is modified.
"""
from windows import *
# Visual estimates of which part(s) of the inscription correspond to each ZL group.
# In particular the first two labels are stacked vertically. For damaged readings
# an approximate interval does not establish a glyph identity.
BREAKS={
'f70v2.6':[(125,181,48),(117,167,84)],
'f70v2.7':[(119,176,46),(126,178,81)],
'f70v2.16':[(41,153,56),(168,260,60)],
'f70v2.22':[(38,161,56),(172,264,59)],
'f70v2.23':[(53,160,52),(160,240,54)],
'f70v1.2':[(39,139,60),(139,203,49),(203,240,64),(240,285,73)],
'f70v1.3':[(49,175,55),(188,251,68)],
'f70v1.11':[(38,119,53),(119,258,47)],
'f70v1.15':[(37,98,57),(98,180,51),(180,256,57)],
'f70v1.16':[(10,113,68),(116,175,42),(177,287,61)],
'f70v1.17':[(28,137,54),(153,270,66)],
'f71r.2':[(44,155,53),(162,256,59)],
'f71r.10':[(37,147,44),(150,254,64)],
'f71v.2':[(35,140,51),(151,249,50)],
'f71v.9':[(48,141,52),(142,191,56),(191,242,65)],
'f71v.10':[(45,144,55),(144,189,63),(189,257,61)],
'f71v.11':[(38,184,55),(189,269,64)],
'f71v.16':[(44,142,55),(146,249,61)],
'f72r1.4':[(40,142,56),(142,185,51),(185,262,57)],
'f72r1.7':[(51,146,58),(153,250,57)],
'f72r1.9':[(28,147,50),(168,275,54)],
'f72r1.10':[(35,142,49),(142,169,54),(174,263,58)],
'f72r1.11':[(36,131,55),(131,277,49)],
'f72r1.16':[(48,164,58),(164,248,61)],
'f72r2.12':[(39,165,61),(165,254,65)],
'f72r2.14':[(59,180,59),(183,243,63)],
'f72r3.7':[(27,173,53),(174,211,57),(211,277,68)],
'f72r3.8':[(51,145,48),(145,251,61)],
'f72r3.9':[(32,144,51),(145,263,61)],
'f72r3.12':[(36,142,51),(148,270,56)],
'f72r3.19':[(48,140,60),(141,244,56)],
'f72r3.20':[(41,129,56),(130,157,58),(157,257,60)],
'f72r3.21':[(27,157,55),(181,269,62)],
'f72r3.24':[(42,146,53),(146,261,64)],
'f72r3.30':[(52,149,55),(154,254,61)],
'f72v3.12':[(37,147,52),(158,251,54)],
'f72v3.13':[(57,146,67),(146,246,61)],
'f72v3.14':[(46,142,51),(143,255,54)],
'f72v3.32':[(28,150,55),(150,243,58)],
'f72v2.5':[(55,147,62),(148,248,57)],
'f73v.15':[(57,213,50),(215,255,76)]}
def read_views():
    return {r['id']:tuple(map(int,list(r.values())[1:])) for r in read('zodiac_windows.tsv')}
def frame(x,y,theta,span,height):
    c=abs(cos(radians(theta)));s=abs(sin(radians(theta)))
    w=c*span+s*height;h=s*span+c*height
    return (round(x-w/2),round(y-h/2),round(x+w/2),round(y+h/2))
def bounding(v):
    _,x,y,t,w,_=v
    return frame(x,y,t,w,w*0.41)
def locate():
    _,a=source()
    v=read_views()
    assert set(BREAKS)=={addr for addr,*_,words in a if len(words)>1}
    rows=[]
    for addr,t,z,it,orig,words in a:
        assert len(words)>0
        img,x,y,theta,span,_=v[addr]
        for j,(word,it,box) in enumerate(words):
            if len(words)>1:
                assert len(BREAKS[addr])==len(words)
                u,targ,h=BREAKS[addr][j]
                xx,yy,tt,ww=move((addr,*v[addr]),(u+targ)/2-150,h-59,0,(targ-u)/300)
                ht=round(min(.36*span,.6*ww+11))
                if addr in ['f70v2.6','f70v2.7']:ht=round(.135*span)
                if addr=='f73v.15' and j==1:ht=round(.18*span)
            else:
                xx,yy,tt,ww=x,y,theta,round(.81*span);ht=round(span*.38)
            rect=frame(xx,yy,tt,ww,ht)
            distance=''
            if box:
                x0,y0,x1,y1=box
                distance=round(math.hypot((x0+x1)/2-xx,(y0+y1)/2-yy),2)
            rows.append((addr,j+1,word,img,xx,yy,tt,ww,ht,*rect,int(box is not None),distance))
    return rows
if __name__=='__main__':
    rows=locate()
    table('zodiac_groups.tsv','id group EVA file x y angle width height x0 y0 x1 y1 old distance',rows)
    print(len(rows),sum(r[-1]=='' for r in rows),sum(r[-1]!='' and r[-1]>100 for r in rows))
    for r in sorted(rows,key=lambda a:a[-1] or 0,reverse=True)[:11]:print(*r[:4],r[-1])
