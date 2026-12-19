"""Larger context for checking selected examples after grading."""
from get import *
ids=['f26r.4','f81v.12','f39v.1','f39v.2','f39v.9','f39v.12','f28v.7','f40r.8','f31r.13','f106v.41','f108r.9','f107v.32','f58r.6','f58r.38','f58r.24','f58r.31']
dest=D/'rows';dest.mkdir(exist_ok=True)
with (D/'lines.tsv').open('w') as f:
 print('locus','url',sep='\t',file=f)
 for adr in ids:
  d=fol(adr.split('.')[0])
  x,y,u,v=next(r[3] for r in d['lines'] if r[0]==adr)
  url=d['service']+f'/{x-15},{y-12},{u-x+30},{v-y+24}/full/0/default.jpg'
  print(adr,url,sep='\t',file=f)
  dst=dest/(adr+'.jpg')
  if not dst.exists():subprocess.run(['curl','-fsSL','--retry','3',url,'-o',str(dst)],check=True)
