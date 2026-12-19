from pathlib import Path
import sys
sys.path.insert(0,'..')
from source import *
def select():
 for p in dict.fromkeys(r.p for r in read()):
  f=fol(p)
  if not f or f['width']>5100 or f['grade'] not in ('A','B'): continue
  W=[w[3] for w in f['words'] if w[3]==w[4] and w[8] and f['lines'][w[1]][1]=='P']
  if all(sum(w.endswith(s) for w in W)>=n for s,n in [('dam',3),('dar',1),('am',4),('ar',4),(('ain','aiin'),4)]):yield p
if __name__=='__main__':
 Path('scans').mkdir(exist_ok=True)
 files=[]
 for p in select():
  f=fol(p)
  print(p,flush=True)
  Path('scans',p+'.json').write_text(json.dumps({k:f[k] for k in ('release','folio','hand','grade','width','height','fields','lines','glyphs','words','service')},ensure_ascii=False,separators=(',',':')))
  files.append(('trace/scans/'+p,url(p)))
 fetch(files,'trace/scans.tsv')
