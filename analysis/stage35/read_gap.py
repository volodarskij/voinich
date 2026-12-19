"""Оценка двух пар левых соседей, одна с daiin, другая с известным конкурирующим словом."""
from pairs import *
import argparse
def guess(book,excluded,a,b,other):
 tokens=[x for x in corpus(book) if x.base=='da' and not x.end and x.target in T]
 model=Fit(tokens,'L','group')
 def partial(w):
  x=Token('?',excluded,'-',(),'?','da',1,w,'')
  v=model.score(x,T)
  return v[0]-v[T.index(other[2:])]
 return partial(a)-partial(b)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('first');p.add_argument('second')
 p.add_argument('rival',choices=['dar','dal','dain'])
 p.add_argument('--exclude',required=True,help='Код бифолия Explorer или new для неопубликованного материала.')
 p.add_argument('--book',choices=['ZL','IT'],default='ZL')
 z=p.parse_args()
 if not all(re.fullmatch('[oeaydiklrtnqshcpfmg]+',s)for s in (z.first,z.second)):p.error('Нужны два полных левых соседа в EVA')
 if z.exclude!='new' and z.exclude not in {x.group for x in corpus(z.book)}:p.error('Неизвестный код бифолия')
 v=guess(z.book,z.exclude,z.first,z.second,z.rival)
 print(f'Разность оценок двух порядков {v:+.4f} бита')
 print('Ничья' if abs(v)<1.e-10 else 'Предпочтительно daiin после '+(z.first if v>0 else z.second))
 print('Условие опыта — достоверно известно, что в паре встречаются daiin и '+z.rival+'.')
 print('Этот расчёт не решает, означает ли m какой-либо из этих вариантов.')
