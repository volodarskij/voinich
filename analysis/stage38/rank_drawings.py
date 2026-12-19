"""Frozen, unconfirmed ranking of two herbal pages by the number of terminal groups."""
import argparse,csv,math,re
from pathlib import Path
from collections import defaultdict
T=Path(__file__).resolve().parent/'theme'
def rows(filename):
 with open(T/filename)as f:return list(csv.DictReader(f,delimiter='\t'))
def weights(ed):
 return {r['token']:float(r['weight'])for r in rows('weights.tsv')if r['book']==ed and r['f']=='heads'}
def readwords(text):
 words=set(re.split(r'\s+',text.strip()))-{'?',''}
 if not words or not all(re.fullmatch('[oeaydiklrtnqshcpfmg]+',s)for s in words):raise ValueError('Нужны разделённые пробелом группы EVA. Нечитаемая группа обозначается знаком ?')
 return words
def rank(words,w):
 four=len(words&{'dain','dal'})-len(words&{'s','dam'})
 return math.fsum(w.get(k,0)for k in sorted(words))/math.sqrt(len(words)),four
def check():
 from iv import read
 for tag,ed,j in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  w=weights(tag)
  words=defaultdict(list)
  for t in read(ed,j):
   if t.kind.startswith('P'):words[t.p]+=t.words
  a=[s for s in rows('reveal.tsv')if s['book']==tag and s['f']=='heads']
  assert len(a)==19
  for s in a:
   z=readwords(' '.join(t or '?'for t in words[s['p']]))
   score,four=rank(z,w)
   assert abs(score-float(s['score']))<1e-8 and four==int(s['four'])
 print('All 57 forecasts recovered within rounding tolerance')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--check',action='store_true')
 p.add_argument('--edition',choices=['ZL','join','IT'],default='ZL')
 p.add_argument('files',nargs='*',type=Path)
 a=p.parse_args()
 if a.check:check()
 else:
  if len(a.files)<2:p.error('Нужны два или более текстовых файла с одного бифолия')
  print('Гипотеза не подтверждена. Выше в списке ожидается больше конечных групп.')
  w=weights(a.edition)
  result=[(*rank(readwords(path.read_text(encoding="utf-8-sig")),w),path)for path in a.files]
  for score,four,path in sorted(result,key=lambda t:-t[0]):print(f'{path}\t{score:.8f}\t{four:+d}')
