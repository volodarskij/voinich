"""Add reviewed photo coordinates as a layer above the source concordance."""
from pathlib import Path
import math,sys,json
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from core import read,write
PISCES={1:(1115,1514,76,290),2:(1176,1293,56,139),
        3:(1235,1205,56,80),4:(1294,1117,48,125),
        5:(1392,988,40,130),30:(1128,2062,108,159)}
def pointers():
    table=json.loads((H.parent/'concordance.json').read_text())
    source={r[0]:r[5] for r in table['rows']}
    def frame(name,index,photo,x,y,a,w,h):
        w,h=w+6,h+6
        s=abs(math.sin(math.radians(a)));c=abs(math.cos(math.radians(a)))
        d,e=(w*c+h*s)/2,(w*s+h*c)/2
        tag,_,prior=source[name][index-1]
        assert int(table['pages'][name.split('.')[0]])==photo+1006000
        return [name,index,tag,photo,round(x),round(y),round(a,4),round(w),round(h),
                math.floor(x-d),math.floor(y-e),math.ceil(x+d),math.ceil(y+e),int(bool(prior))]
    aligned={r['name']:r for r in read('anchors/frames.tsv')}
    for r in read('anchors/boxes57.tsv'):
        i=int(r['number']);addr='f57v.3.'+str(i)
        if addr in aligned:
            f=aligned[addr]
            x,y,a,w,h=[float(f[k]) for k in ('x','y','angle','width','height')]
        else:
            x,y,a=float(r['x']),float(r['y']),float(r['clockwise'])
            off=((int(r['right'])+int(r['left']))-165)/2/1.08
            rise={13:13,30:14,47:14,64:12,14:-23,31:-9,48:-17,65:-13}.get(i,8)
            x+=math.cos(math.radians(a))*off+math.sin(math.radians(a))*rise
            y+=-math.sin(math.radians(a))*off+math.cos(math.radians(a))*rise
            w=(int(r['right'])-int(r['left']))/1.08
            h=117 if i%17==14 else 68 if i%17 in (12,15,3) else 55
        yield frame('f57v.3',i,187,x,y,a,w,h)
    for k,r in aligned.items():
        name,i=k.rsplit('.',1)
        if name=='f57v.3':continue
        yield frame(name,int(i),187,*[float(r[p]) for p in ('x','y','angle','width','height')])
    column={int(r['locus']):r for r in read(H.parents[1]/'stage32/column/key.tsv') if r['kind']=='C'}
    for i,r in sorted(column.items()):
        x,y=int(r['x']),int(r['y'])
        w,h=(75,78) if i in (23,30,31,36,40,45,48) else (56,56)
        if i==26:x+=8;w=88;h=65
        yield frame('f66r.'+str(i),1,192,x,y,0,w,h)
    for i,(x,y,a,w) in PISCES.items():
        yield frame('f70v2.21',i,200,x,y,a,w,65)
def main():
    rows=list(pointers())
    assert len(rows)==len(set(tuple(r[:2]) for r in rows))==117
    write('anchors/pointers.tsv','locus group normalized image x y angle width height x0 y0 x1 y1 prior',rows)
if __name__=='__main__':main()
