from feet import *
from plate import plate
def audit(tag='pilot',mode='main',seed='audit0',n=30,zoom=2):
    rows=[r for r in read('geometry/feet_'+tag+'.tsv') if r['mode']==mode]
    rows.sort(key=lambda r:hashgroup(seed+r['id']))
    out=[]
    for i,r in enumerate(rows[:n]):
        x=int(r['x']);y=round(float(r['y']))
        box=(x-16,y-37,x+113,y+19)
        lab=str(i+1)+' '+r['id']+' '+r['word']+'  '+r['foot']+' '+r['after']
        marks=[(int(r[u]),'#224d43'if u!='c0'else '#ae5337')for u in ('a0','b0','c0')if r[u]]
        out.append((r['p'],box,lab,marks))
    plate('geometry/audit_'+tag+'_'+mode+'.png',out,5,zoom,12)
if __name__=='__main__':audit(*sys.argv[1:])
