from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from plate import *
def overview(tag='pilot',mode='main',count=40):
    rows=read('geometry/base_'+tag+'.tsv')
    hits={r['id']:r for r in rows if r['mode']==mode}
    cases=[r for r in read('geometry/windows.tsv')if mixdev(r['q'])==tag and r['H'] and r['matched']=='1' and r['initial']=='1' and r['word'][2:] and r['picture']=='1']
    cases.sort(key=lambda r:hashgroup('lower'+r['id']))
    out=[]
    for group in [1,0]:
        n=0
        for z in cases:
            if bool(z['id']in hits)!=group:continue
            n+=1
            r=hits.get(z['id']); x=int(z['x0']);y=round(float(z['base']))
            box=(x-20,y-61,x+104,y+25)
            lab=z['id']+' '+z['word']
            if r is not None:
                marks=[(float(r['origin'])+.5*(float(r[a])+float(r[b])),'#306655')for a,b in ['ab','cd']]
                lab+='  '+r['dist']
            else:marks=[(x,'#ae5337')]
            out.append((z['page'],box,lab,marks))
            if n==count:break
    plate('geometry/points_'+tag+'.png',out,5,2,12)
if __name__=='__main__':overview(*sys.argv[1:])
