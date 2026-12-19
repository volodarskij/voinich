from iv import B,read
import csv,hashlib,math,json,re
from pathlib import Path
from PIL import Image
def read_table(n):
 with (B/n).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def isfile(n):assert (B/n).is_file(),n
def content(n):return (B/n).read_text()
for folder in ['photos','excerpts','pigment/scans','recognition/trial','edge/trial','follow']:
 for path in (B/folder).rglob('*.jpg'):
  with Image.open(path) as img: img.verify()
for n in ['recognition','edge']:
 for id in ['J1','J2']:
  x=content(n+'/'+id+'.txt').splitlines()
  assert len(x)==11
  for line in x:
   assert sorted(line.split()[1:])==[f'B{i:02d}' for i in range(1,11)]
assert len(read_table('geometry.tsv'))==234
assert len(read_table('annot_a.tsv'))==len(read_table('annot_b.tsv'))==200
assert len(read_table('choices.tsv'))==465
assert len(read_table('frames/comparison.tsv'))==40
assert len(read_table('repeats.tsv'))==16
assert len(read_table('variant/links.tsv'))==17
assert [tuple(r.values()) for r in read_table('variant/links.tsv')]==[tuple(r.values())[:7] for r in read_table('../stage27/anchors/matches.tsv')]
for name,keys in {
'result.txt':['train 52 test 91','text total 0.42183','train 54 test 93','text total 0.41675'],
'corrected.txt':['geom total 0.47151',"'widthB': 164"],
'echo.txt':["['f80r.26'] expected 0.4554 p 0.39732"],
'lexical.txt':['hits=249 sim=242.99','hits=241 sim=233.67'],
'recognition/results.txt':['528 / 720','control both top2 4 of 4','0 of 6'],
'edge/results.txt':['38347 of 40320','both first 0'],
'variant/results.txt':['0.4966','0.2874'],
'synthetic/evaluation.txt':['865.064','0.23955'],
'synthetic/loose.txt':['false positives 156'],
'synthetic/transfer.txt':['no candidates 84','no candidates 90'],
}.items():
 for k in keys:assert k in content(name),(name,k)
print('Verification passed. Scans, observations, links, exposed trials, and conclusions agree.')
