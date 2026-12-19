"""Supplementary direct inspection of first matching endings."""
from acquire import *
def controls_iiif():
 rows=load(base/'measures.tsv')
 for p in ['f41v','f48r','f66v','f58r','f108r','f66r','f114v','f104r']:
  g='n' if p!='f104r' else 'sh'
  a=[r for r in rows if r['mode']=='standard' and r['ch']==g and r['page']==p]
  if g=='n':a=[r for r in a if r['eva'].endswith('iin')]
  else:a=[r for r in a if r['eva'].startswith('she')]
  for i,r in enumerate(a[:2]):
   x0,y0,x1,y1=map(int,r['box'].split(','))
   q=','.join(map(str,[x0-85,y0-20,x1-x0+135,y1-y0+40]))
   yield r['word'],url(p,q)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(4) as pool:
  write(base/'audit.tsv',list(pool.map(acquire,list(controls_iiif()))))
