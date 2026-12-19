"""Structural checks on the delivered datasets, including both initially mislabelled tables."""
from source import *
from hashlib import sha256
import numpy as np
from field import S
for f in load(S/'manifest.tsv'):
 path=B/('raw' if f['name'].endswith('tif') else 'ms')/f['name']
 if path.is_file():assert sha256(path.read_bytes()).hexdigest()==f['sha256']
 else:assert f['name'].endswith('.tif')
for f in load(S/'extract.tsv'):
 name=f['file'].split('+')[0][8:]+'_'+f['file'].split('_')[-2]+'.npz'
 with np.load(S/name) as v:
  a=v[f['part']]
  assert a.shape==(int(f['h']),int(f['w']))
  assert sha256(a.astype('<u2').tobytes()).hexdigest()==f['array_sha256']
print('TIFF subsets verified')
assert all(int(r['ok']) for r in load(B/'pilot/align.tsv') if r['box'] in ['A','B','a1','o2'])
assert all(int(r['pass']) for r in load(B/'optical/test.tsv') if r['a']=='R1')
assert len(load(B/'tip/IT/protocol.tsv'))==116
assert len(load(B/'tip/held.tsv'))==120
assert len(load(B/'end/checks.tsv'))==88
for e in load(B/'audit/exact.tsv'):
 for k in range(14,18):
  m=[int(r['sites']) for r in load(B/'link/bridgestats.tsv') if r['ed']==e['ed'] and r['join']==e['join'] and r['section']=='T' and r['rule']=='prefix' and int(r['total'])==k]
  assert m==[int(e['n'+str(k)])]
print('Bridge counts agree')
