"""Locate and count candidate series, without assigning a meaning. Python 3."""
import re,sys,argparse
def rows(lines):
 for i,line in enumerate(lines,1):
  for j,w in enumerate(line.split(),1):
   if w in ('?','|'):continue
   if not re.fullmatch('[oeaydiklrtnqshcpfmg]+',w):
    raise ValueError(f'line {i}, token {j}: expected basic EVA or ? or |')
   m=re.fullmatch(r'(.*?)(i*)n',w)
   if not m:continue
   stem,v=m.groups()
   yield (i,j,w,stem,len(v),len(v)+1)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--file')
 p.add_argument('--text')
 p.add_argument('--only-da',action='store_true')
 a=p.parse_args()
 if a.file and a.text:p.error('use one source')
 if a.file:
  with open(a.file,encoding='utf-8-sig')as f:lines=f.readlines()
 elif a.text:lines=a.text.splitlines()
 else:lines=sys.stdin
 print('line\tposition\tEVA\tprefix\tk\twith_final')
 for r in rows(lines):
  if not a.only_da or r[3]=='da':print(*r,sep='\t')
