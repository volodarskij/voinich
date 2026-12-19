"""Look for exact transfers of proposed readings, excluding all three annotations."""
import re
from collections import Counter
from pathlib import Path
here=Path(__file__).resolve().parent
forms='oteeeon oiil oteeeol arorsheey ororsheey aim otaiol oim oror aror sheey otcheo daiin chty ykees cheg otcheodaiin ykeescheg ykchscheg'.split()
pairs=['oteeeon oiil','oteeeol aim','otaiol oim','oror sheey','aror sheey','otcheo daiin','otcheodaiin chty','chty ykees','ykees cheg','otcheo chty','chty ykchscheg']
for path in [here/'../../../data/ZL3b-n.txt',here/'../../stage27/IT2a-n.txt']:
 print(path.name)
 for sep in (True,False):
  C=Counter();L=[]
  for line in path.read_text().splitlines():
   m=re.match('^<(f[^.>]+[.]\\d+),([^>]+)>\\s+(.+)$',line)
   if not m or m[1] in {'f116v.1','f66r.82','f17r.13'}: continue
   s=re.sub('<![^>]*>|<%>|<[$]>','',m[3]).replace('<->','.')
   tokens=s.replace(',','.' if sep else '').split('.')
   C.update(tokens);B=[' '.join(b) for b in zip(tokens,tokens[1:])];C.update(B)
   if set(B)&set(pairs):L.append(m[1])
  print('comma split',sep,'words',[(x,C[x]) for x in forms]);print('pairs',[(x,C[x]) for x in pairs],'locations',L)
