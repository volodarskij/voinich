"""Exploratory sensitivity to matching and choice of interior indices."""
from run import books,evaluate,csv
from statistics import median
with open('robustness.tsv','w') as f:
 out=csv.writer(f,delimiter='\t')
 out.writerow('book first_index medianScore minScore maxScore medianPairs'.split())
 for label in ('ZL','IT','feedback0','feedback1','feedback2'):
  for start in (1,2):
   obs=[next(evaluate(books[label],None,2042+j,start,(1,))) for j in range(32)]
   scores=[.5+.5*sum(t for p,s,t in v)/len(v) for v in obs]
   out.writerow([label,start,*[round(x,6) for x in (median(scores),min(scores),max(scores))],median(list(map(len,obs)))])
