import test as t
from scribe import test_scribe as s
from PIL import Image
import csv
from iv import B,read
for row in csv.DictReader((B/'frames/manual.tsv').open(),delimiter='\t'):
 k=row['locus'];g=t.g[k]
 with Image.open(B/'photos'/(g.scan+'.jpg')) as im:
  sx=int(g.width)/im.width; sy=int(g.height)/im.height
 yc=float(row['yc'])*sy;h=int(g.y1)-int(g.y0)
 box=(round(float(row['x0'])*sx),round(yc-h/2),round(float(row['x1'])*sx),round(yc+h/2))
 s.G[k]=box
 g.x0,g.y0,g.x1,g.y1=map(str,box)
for book in ['ZL','IT']:
 t.trial('corrected '+book,book=book)
 for q in ['O','S']:
  z=s.pairs(s.panels(read(book,True),q))
  print('density',book,q,s.summarize(z)['D'])
  for v in z:
   if v['B']=='f99v.31':print('doldam',v)
