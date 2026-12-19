from geometry import source,load_page
from iv import B,read
import math
def center(box):
    x,y,u,v=box
    return ((x+u)/2,(y+v)/2)
def dist(a,b):
    return abs((a-b+180)%360-180)
def main():
    d=load_page(source(),'f68r3')
    # Hand estimate of centre of seven small stars on raw Yale region 4810,961,852,618
    stars=(4810+455,961+382)
    given={a[0]:a for a in d['words']}
    word=given['f68r3.1.w23']
    label=given['f68r3.11.w1']
    assert word[3]=='okeodly' and label[3]=='doaro'
    for name in ['f68r3.1','f68r3.22']:
        x,y=center(next(item[3] for item in d['lines'] if item[0]==name))
        def ang(u,v):return math.degrees(math.atan2(u-x,y-v))%360
        a,b,c=ang(*stars),ang(*center(word[2])),ang(*center(label[2]))
        print(name,'xy',x,y,'stars, word, label',*(round(t,2) for t in (a,b,c)),'distance word/cluster',round(dist(a,b),2),'in sector',270<=b<=315)
    for ed in ('ZL','IT'):
        rows=read(ed)
        labels=[r for r in rows if r.name in ('f68r3.10','f68r3.11')]
        taurus=[r for r in rows if r.p in ('f71v','f72r1')]
        for lab in labels:
            t=''.join(lab.words)
            allmatches=[r.name for r in taurus if t and any(t==''.join(r.words[i:j]) for i in range(len(r.words)) for j in range(i+1,min(i+2,len(r.words))+1))]
            print(ed,lab.name,lab.raw,t,'Taurus',allmatches)
if __name__=='__main__':main()
