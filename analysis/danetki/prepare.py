"""Condensed, display-only measurements of the four profiles per R1 quartet."""
from puzzle import *
import base64,zlib
def compact(v,cap):
    # Repeated values of the same horizontal edge are encoded by (run,value).
    x=np.where(v>=0,np.rint(v*254/cap),255).astype('uint8')
    codes=[]
    for val,group in groupby(x):
        size=len(list(group))
        while size>255:
            codes.extend((255,val));size-=255
        codes.extend((size,val))
    return base64.b64encode(bytes(codes)).decode()
def main():
    known={r['start']:r for r in read(B/'puzzle_rows.tsv')}
    order={r['start']:r for r in read(B/'order_rows.tsv')if r['mode']=='R1'}
    records=[]; outline=[]; examples=[]
    for d in pages():
        P=lineprofiles(d)
        for group in chunks(d):
            if not all(j in P for j in group):continue
            i,j,k,l=group; name=d['lines'][i][0]
            if name not in known:continue
            mask=np.logical_and.reduce([P[j][0]for j in group])
            sel=np.flatnonzero(mask); a=sel[0];b=sel[-1]+1
            r=known[name];o=order[name]
            aid=[d['lines'][u][0].split('.')[1] for u in group]
            values=[P[i][1],P[j][2],P[k][1],P[l][2]]
            rows=[np.where(mask,v,-1)[a:b]for v in values]
            # Exact, pre-rounding sign from the primary analysis.
            codes=[compact(v,cap) for v,cap in zip(rows,[2.5,4.5,2.5,4.5])]
            qv=[np.where(v==-1,-1,np.round(v*254/cap)*cap/254) for v,cap in zip(rows,[2.5,4.5,2.5,4.5])]
            y=(qv[0]-qv[2])[mask[a:b]];z=(qv[3]-qv[1])[mask[a:b]]
            real=float(r['C'])
            test=(y-y.mean())@(z-z.mean())/len(y)
            assert abs(real-pairs(P,group,0)[0])<1e-10
            records.append([d['folio'],aid,round(real,8),o['decided'],int(float(o['rank'])),codes])
            examples.append((real,name,round(test,6),int(np.sign(test)!=np.sign(real)),len(y),b-a,o['decided']))
            lines=[d['lines'][ix]for ix in group]
            x0=max(0,min(z[3][0]for z in lines)-32);x1=min(d['width'],max(z[3][2]for z in lines)+32)
            y0=max(0,min(z[3][1]for z in lines)-32);y1=min(d['height'],max(z[3][3]for z in lines)+32)
            outline.append(dict(start=name,z1=aid[0],z2=aid[1],z3=aid[2],z4=aid[3],
                    x0=int(a)*5,x1=int(b-1)*5,N=len(sel),stat=real,
                    image=f"{d['service']}/{x0},{y0},{x1-x0},{y1-y0}/full/0/default.jpg"))
    assert len(records)==428
    save(B/'originals.tsv',outline)
    z=json.dumps(records,separators=(',',':'),ensure_ascii=False)
    (B/'silhouettes.json').write_text(z+'\n')
    print('bytes',len(z),'compressed',len(zlib.compress(z.encode(),9)))
    print('positive',sum(r[0]>0 for r in examples),'changed by discretization',sum(r[3] for r in examples))
    print('maxima',sorted(examples,reverse=True)[:6])
    print('minima',sorted(examples)[:6])
    print('strong enough, long, no cuts',[(ix,r)for ix,r in enumerate(examples)if r[5]>270 and r[4]==r[5] and r[0]>.09 and r[6]=='ABCD'][:10])
if __name__=='__main__':main()
