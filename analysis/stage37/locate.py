"""Guess the matching half by text alone. Accepts separate EVA files or folio ids."""
import argparse, re
from collections import defaultdict
from pathlib import Path
from math import sqrt
def split_line(s):
 for seg in re.split(r'<->|<~>|[^oeaydiklrtnqshcpfmg., ]+',s):
  t=seg.replace('.','').replace(',','').replace(' ','')
  if t:yield t
def keys(lines,n=3):
 return {w[i:i+n]for s in lines for w in split_line(s)for i in range(len(w)-n+1)}
def resemblance(a,b):
 if not a or not b:raise ValueError('Недостаточно читаемых знаков')
 return len(a&b)/sqrt(len(a)*len(b))
def rank(query,candidates,n=3):
 a=keys(query,n)
 return sorted(((resemblance(a,keys(b,n)),k)for k,b in candidates.items()),reverse=True)
def pages(ed='ZL'):
 from iv import read
 pages=defaultdict(list)
 for r in read(ed):
  if not r.kind.startswith('P'):continue
  label=re.match(r'f\d+[rv]',r.p)[0]
  s=r.words[0]or '?'
  for w,c in zip(r.words[1:],r.cuts):s+=('.'if c in ('.',',')else '?')+(w or '?')
  pages[label].append(s)
 return pages
def main():
 parser=argparse.ArgumentParser(description='Сравнение половин двойного листа без сведений о тетради')
 parser.add_argument('query');parser.add_argument('candidates',nargs='+')
 parser.add_argument('-n',type=int,default=3,choices=[3,6,10,13])
 parser.add_argument('--edition',default='ZL',choices=['ZL','IT'])
 args=parser.parse_args()
 data=None
 def lines(q):
  nonlocal data
  if Path(q).is_file():return Path(q).read_text().splitlines()
  if data is None:data=pages(args.edition)
  if re.fullmatch(r'f\d+',q):return data[q+'r']+data[q+'v']
  if q in data:return data[q]
  raise ValueError(q)
 for score,label in rank(lines(args.query),{k:lines(k)for k in args.candidates},args.n):print(f'{score:.6f}',label)
if __name__=='__main__':main()
