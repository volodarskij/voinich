"""Offline by default. --images verifies cached or redownloaded original JPEGs."""
from acquire import *
import sys
import runpy
if __name__=='__main__':
 steps=['score','context']
 if '--images' in sys.argv:
  (base/'cache').mkdir(exist_ok=True)
  imgs=sum((load(base/f) for f in ('originals.tsv','inspection.tsv','audit.tsv')),[])
  jobs=[(Path(r['file']).stem,r['url']) for r in imgs]
  with concurrent.futures.ThreadPoolExecutor(4) as pool:
   for item,expected in zip(pool.map(acquire,jobs),imgs):
    if item!=expected:raise ValueError('Different source JPEG: '+item['file'])
  steps=['measure']+steps+['recheck']
 for name in steps:
  runpy.run_module(name,run_name='__main__')
 print((base/'exact.tsv').read_text())
