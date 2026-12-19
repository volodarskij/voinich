from window import *
import sensitivity as implanted
def inputs(n=32):
    pages=defaultdict(list)
    for r in from_first('sensitivity'):
        if r['mode']=='full':pages[int(r['page'])].append(r)
    implanted.source=field(192).astype('float32')
    for pg,k in zip(list(pages)[:n//4],range(n//4)):
        orig=field(pg)
        for r in pages[pg]:
            x,y=int(r['x']),int(r['y'])
            base=orig[y-128:y+128,x-128:x+128]
            im,truth=implanted.synthetic(base,float(r['angle']),r['kind'],'full')
            yield pg,int(r['id']),r['background'],float(r['located']),r['kind']=='pD',im,truth
def detect(net,page):
    a=field(page)
    g,one,n=net.find(a,top=1000,limit=.45)
    o=[]
    for i,(x,y,u,b) in enumerate(TARGETS[page],1):
        for j,s in enumerate(g):
            rank,sc=locate(s,(x,y),(u,b),page==192)
            o.append([page,i,j,n[j],s[0,0],rank,sc])
    return g,o
def analyze(tag,net,tests):
    now=time.monotonic();near=[];summary=[];pool=[];key=[]
    for page in [187,192]:
        g,o=detect(net,page)
        near.extend([tag,page,j,i,*r] for j,s in enumerate(g) for i,r in enumerate(s[:100],1))
        key.extend([tag,*r] for r in o)
        if page==192:limit=o[0][-1]
    print(tag,'scores',[(r[1],r[2],r[6],round(float(r[7]),3)) for r in key if r[3]==0],flush=True)
    for pg,c,lvl,baseline,d,im,truth in tests:
        g,v,count=net.find(im,top=1000,limit=.42)
        rank,score=locate(g[0],*truth,d,12)
        pool.append([tag,pg,c,lvl,baseline,int(d),*sum((list(z) for z in truth),[]),rank,score,g[0][0,0] if len(g[0]) else 0,g[1][0,0] if len(g[1]) else 0])
    for select in ['all','light','dense']:
        a=[r for r in pool if r[3]==select or select=='all']
        t=np.array(a,dtype=object)
        res=[tag,select,len(a),sum(t[:,4]>=.891344),limit,np.median(list(t[:,11])),int(sum(t[:,11]>=limit)),int(sum(t[:,11]>=limit-.05)),sum(t[:,13]>=limit),sum(t[:,10]==1),sum(t[:,10]>0)]
        summary.append(res)
    print(tag,'pilot',summary[0][2:],round(time.monotonic()-now,1),'sec',flush=True)
    return near,key,pool,summary
def main():
    tests=list(inputs())
    config=[('base',{}),('small',dict(radius=24)),('large',dict(radius=34)),('narrow',dict(radius=30,step=4)),('clip',dict(mode='clip'))]
    vals=[analyze(tag,Detector(**params),tests) for tag,params in config]
    for j,(nm,head) in enumerate([('pilot_near','page mirror rank '+PCOLS),('pilot_place','page instance mirror candidates best rank score'),
              ('pilot_insert','page id background previous down x y u v place score best reflected'),
              ('pilot_power','background n old limit median pass loose mirror top found')]):
        table(nm,'mode '+head,[r for v in vals for r in v[j]])
if __name__=='__main__':main()
