from pathlib import Path
import math,sys,random
from collections import Counter,defaultdict
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from core import read,write,B
def rows(s):return read('find/'+s+'.tsv')
def table(s,*args):return write('find/'+s+'.tsv',*args)
def sort(group):
    return sorted(group,key=lambda r:(-float(r['score']),int(r['page']),int(r['cut']),float(r['x']),float(r['y'])))
def blind():
    data=rows('pairs')
    refs=rows('singles')
    outside=lambda r:r['page'] not in ('187','192')
    tests={};report=[];selected=[];pilot=[]
    for group,mode,tags,floor,nmax in [('primary','ctx',('pR','pD'),.891344,10**9),
                    ('any','ctx',('R','D'),.891344,60),('plain','core',('R','D'),.920433,60),
                    ('Y','ctx',('pY',),.884362,20),('Q','core',('Q',),.849014,20)]:
        for mirror in (0,1):
            rank=sort(r for r in (data if len(tags)==2 else refs) if r['tag'] in tags and r['mode']==mode and r['mirror']==str(mirror))
            g=[r for r in rank if outside(r)]
            n=sum(float(r['score'])>=floor for r in g)
            # Include both versions and reflected controls in the shuffled review.
            choice=g[:min(max(20,n),nmax)]
            report.append([group,mirror,floor,len(g),round(float(g[0]['score']),6),n,len(choice),max(0,n-len(choice))])
            for i,r in enumerate(choice,1):selected.append([group,i,r,0])
            if not mirror and group=='primary':
                for page,tag,x,y in [(187,'pR',2461,1995),(187,'pR',894,1080),(187,'pR',2252,717),(192,'pD',337,1801)]:
                    a=[(i,r) for i,r in enumerate(rank,1) if int(r['page'])==page and r['tag']==tag and math.hypot(float(r['x'])-x,float(r['y'])-y)<10]
                    if a:
                        i,r=a[0];selected.append([group,i,r,1])
            if not mirror and group in ('Y','Q'):
                cases=[(192,347,1872),(187,1138,1875),(187,1184,2193),(187,2327,783)] if group=='Y' else [(187,2096,580),(187,2581,1839),(187,816,1218),(187,2291,1369)]
                for page,x,y in cases:
                    a=[(i,r) for i,r in enumerate(rank,1) if int(r['page'])==page and math.hypot(float(r['x'])-x,float(r['y'])-y)<13]
                    if a:
                        i,r=a[0];selected.append([group,i,r,1])
    table('scope','group mirror threshold stored top ge review unreviewed_above',report)
    for r in report:print(*r)
    random.Random(27462).shuffle(selected)
    cards=[];membership=[]
    for group,rank,r,flag in selected:
        page=int(r['page']);mir=int(r['mirror'])
        kind=r['tag'].replace('p','')
        x,y=float(r['x']),float(r['y'])
        u,v=(float(r['u']),float(r['v'])) if kind in ('R','D') else (x,y)
        d=math.hypot(u-x,v-y)
        t=(90 if kind=='D' else 180 if mir else 0)-float(r['angle']) if d else float(r['t'])
        span=max(148,d+118) if d else max(95,float(r['rad'])*(7 if kind=='Q' else 8))
        i=next((k for k,z in enumerate(cards,1) if z[1:4]==[page,mir,kind] and math.hypot(z[7]-x,z[8]-y)<8 and math.hypot(z[9]-u,z[10]-v)<8 and abs((z[6]-t+180)%360-180)<14),None)
        if i is None:
            i=len(cards)+1
            cards.append([i,page,mir,kind,(x+u)/2,(y+v)/2,t,x,y,u,v,span,flag])
        membership.append([i,group,mir,rank,r['score'],flag,r['cut'],r['tag'],page])
    table('slots','id page mirror kind cx cy clockwise x y u v span pilot',cards)
    table('review','id group mirror rank score pilot cut tag page',membership)
    print(len(cards),'cards',len(membership),'areas',Counter(r[3] for r in cards))
if __name__=='__main__':blind()
