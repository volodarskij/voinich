import re,collections
from pathlib import Path
lines=[tuple(line.split()) for line in Path('../packet/book.tsv').read_text().splitlines()[1:]]
queries=[tuple(line.split()) for line in Path('../packet/query.tsv').read_text().splitlines()[1:]]
def source():
 for c,line in lines:
  for part in line.split('#'):
   words=re.split('[.,]',part)
   for i,w in enumerate(words):
    yield c,w,words[i+1:]
counts=collections.Counter(w for c,w,t in source())
pairs=collections.defaultdict(list)
for c,w,t in source():
 for j,z in enumerate(t):
  pairs[(w,z)].append((c,j+1))
if __name__=='__main__':
 for q,w,z in queries:
  print(q,w,z,counts[w],counts[z],counts[w+z],len(pairs[w,z]),len(pairs[z,w]),[k for c,k in pairs[w,z]][:10],sum((w+z in s.replace(',','').replace('.','')) for c,s in lines))
