from pathlib import Path
import sys,concurrent.futures,subprocess
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent))
from material import data
files={'R':'f89r2','A':'f93r','B':'f11v','C':'f87r','D':'f53r','E':'f18v','F':'f24r'}
def get(t):
 key,p=t
 d=data(p)
 u=d['service']+('/5320,1650,1470,945/full' if key=='R' else '/full/!800,900')+'/0/default.jpg'
 f=D/'trial'/(key+'.jpg')
 if not f.exists():subprocess.run(['curl','-fsSL','--retry','3','--max-time','60',u,'-o',str(f)],check=True)
 return key,p,u
with concurrent.futures.ThreadPoolExecutor(4) as pool:output=list(pool.map(get,files.items()))
with (D/'urls.tsv').open('w') as f:
 for item in output:print(*item,sep='\t',file=f)
