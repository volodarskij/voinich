from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from plate import *
def overview():
    out=[]
    rows=read('geometry/windows.tsv')
    for q in 'AM':
        for gl in ['ch','sh']:
            xs=[r for r in rows if r['q']==q and r['matched']=='1' and r['g']==gl and r['base']!='']
            xs.sort(key=lambda r:hashgroup('pilot'+r['id']+'-'+r['pos']))
            for r in xs[:18]:
                x=round((int(r['x0'])+int(r['x1']))/2)
                y=round(float(r['base']))
                box=x-52,y-88,x+52,y+25
                out.append((r['page'],box,r['id']+'  '+gl,[(int(r['x0']),'#226655'),(int(r['x1']),'#943122')]))
    plate('geometry/pilot.png',out,9,1,10)
if __name__=='__main__':overview()
