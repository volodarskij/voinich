"""Rebuild inputs using local stage30 material, from this working directory."""
from pathlib import Path
import csv
root=Path('../../stage30')
def tab(s):
 with (root/(s+'.tsv')).open() as f:
  return {r['locus']:r for r in csv.DictReader(f,delimiter='\t')}
a,b,g,m=map(tab,('annot_a','annot_b','geometry','frames/manual'))
with open('data.tsv','w') as f:
 o=csv.writer(f,delimiter='\t');o.writerow('book panel row locus role order text'.split())
 for book in ('ZL','IT'):
  c=tab('coverage_'+book)
  for loc,ra in a.items():
   rb=b[loc];panel=loc.split('.')[0];frame=m.get(loc,g[loc])
   x=(int(frame['x0'])+int(frame['x1']))/2
   if ra['row']!=rb['row'] or ra['row']=='?':continue
   role={'J':'Lc','R':'Lf','L':'Lf','M':'Lf'}.get(ra['kind'],'?') if ra['kind']==rb['kind'] else '?'
   d=c.get(loc,{})
   w=d.get('string','') if role in ('Lc','Lf') and d.get('kind')==role else ''
   o.writerow((book,panel,ra['row'],loc,role,x,w))
