"""Initial feature screening confined to f88–89. Not part of the S tests."""
from pathlib import Path
import sys, re
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import iv
from collections import defaultdict
def loadO(book):
 groups=[]
 for r in iv.read(book,join=True):
  if r.q!='O' or r.kind not in ('Lc','Lf'):continue
  if r.kind=='Lc' and r.marker!='+':groups.append([])
  groups[-1].append(r)
 return groups
def getw(r):
 return r.words[0]
def feats(r):
 w=getw(r)
 if not w:return {}
 return {'n':len(w),'nw':sum(map(len,r.words)), 'g':int(any(l in w for l in 'ktpf')), 'g0':int(bool(re.match('^[oy]?[ktpf]',w))), 'g1':int(bool(re.match('^o[ktpf]',w))), 'o':int(w.startswith('o')), 'p':int('p' in w or 'f' in w),'aiin':int('in' in w),'y':int(w[-1]=='y'),'m':int(w[-1]=='m'), 'mg':int(w[-1] in 'mg'),'d':int(w[0]=='d'),'ch':int('ch'in w or 'sh'in w),'d0':int('d'in w),'ar':int('ar'in w),'or':int('or'in w),'k':int('k' in w),'t':int('t' in w),'l':int('l' in w),'r':int('r' in w),'e':int('e' in w),'a':int('a' in w)}
def mean(l):return sum(l)/len(l) if l else float('nan')
def compare(book):
 groups=loadO(book)
 cells=defaultdict(list)
 for g in groups:
  fs=[r for r in g if r.kind=='Lf']
  for r in g:
   if r.kind=='Lc':cells['C'].append(r)
   elif r==fs[0]:cells['F1'].append(r)
   elif r==fs[-1]:cells['Fn'].append(r)
   else:cells['Fi'].append(r)
  cells['F']+=fs
 print(book)
 print(' '.join(str(k).rjust(6) for k in ['feat',*cells,'F1-Fn','p','n']))
 for k in feats(groups[0][0]):
  vals={name:[feats(r)[k] for r in rs if k in feats(r)] for name,rs in cells.items()}
  pairs=[feats(a)[k]-feats(b)[k] for a,b in zip(cells['F1'],cells['Fn']) if k in feats(a) and k in feats(b)]
  print('%6s'%k,''.join('%7.3f'%mean(z) for z in vals.values()),'%7.3f %6d %6d'%(mean(pairs),sum(p>0 for p in pairs),sum(p<0 for p in pairs)))
if __name__=='__main__':
 for b in ['ZL','IT']:compare(b)
