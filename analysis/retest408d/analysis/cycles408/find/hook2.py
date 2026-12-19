from hook import *
from bases import points
import itertools
def controls():
    files={int(r['image'])-1006000:B/r['path'] for r in read('images.tsv')}
    last=None
    for r,(u,v) in zip(rows('control_refs'),points):
        p=int(r['page'])
        if p!=last:
            with Image.open(files[p]) as im:img=np.asarray(im.getchannel('G'))
            last=p
        x=float(r['cx'])+(u-90)/3;y=float(r['cy'])+(v-39)/3
        x0,y0=round(x)-120,round(y)-120
        a=img[y0:y0+240,x0:x0+240].astype(float)
        assert a.shape==(240,240)
        b=np.pad(a,1,mode='edge')
        a=sum(b[q:q+240,s:s+240] for q,s in product(range(3),range(3)))/9
        yield int(r['id'])+20,r['word'],p,x,y,0,1,0,x0,y0,a
def measure2(row):
    i,name,p,x,y,t,co,si,x0,y0,im=row
    result=[]
    for dx,dy in product((0,-3,3),repeat=2):
        def val(delta):
            u=cx[:,None]+dx+(w[:,None]+delta)*k
            v=dy-cy[:,None]+(h[:,None]+delta)*l
            return sample(im,(x-.5-x0)+co*u+si*v,(y-.5-y0)+co*v-si*u)
        d=((val(6)+val(-6))*.5-val(0)).reshape(-1,5,5).mean(-1)
        for tag,keep in [('full',np.ones(len(d),bool)),('short',cy+h<=40)]:
            s=np.sort(d,axis=1)
            for func,score in [('min',s[:,0]),('second',s[:,1]),('avg4',s[:,:4].mean(1))]:
                j=np.where(keep,score,-1e6).argmax()
                result.append([i,name,tag,func,dx,dy,p,x,y,t,score[j],*params[j],*d[j]])
    return result
def run():
    data=[];out=[]
    for z in itertools.chain(fields(),controls()):
        v=measure2(z);data.extend(v)
        rec=[*v[0][:2]]
        for k in ['full','short']:
            for method in ('min','second','avg4'):
                s=[r[10] for r in v if r[2]==k and r[3]==method]
                rec+=[s[0],min(s),np.median(s),max(s)]
        out.append(rec)
        if z[0]<=20:print(*rec[:2],*[float(round(rec[u],1)) for u in (2,6,10,14,18,22)])
    def f(rows):return [[round(float(v),6) if isinstance(v,(np.floating,float)) else v for v in r] for r in rows]
    table('hook2','id name family method dx dy page x y angle score u h rx ry d1 d2 d3 d4 d5',f(data))
    header='id name '+' '.join(a+'_'+b+'_'+s for a,b,s in product(['full','short'],['min','second','avg4'],['center','low','med','high']))
    table('hook2_summary',header,f(out))
    for j in (2,6,10,14,18,22):
        vals=np.array([r[j] for r in out[20:]])
        print(header.split()[j],len(vals),int(sum(vals>out[13][j])),list(np.quantile(vals,[0,.1,.5,.9,1]).round(1).tolist()))
if __name__=='__main__':
    run()
