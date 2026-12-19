from check import *
def verify():
 it={r.name:r for r in read('IT')}
 def same(id):
  a=indexes[id];r=it.get(id.split('.w')[0]);w=a['cutIT']
  if not r or not w or w[0]!=a['right'][0]:return False
  j=[i for i,v in enumerate(r.words) if v==w]
  return bool(j) and all(i and r.cuts[i-1]==('<->' if a['gap'] else '.') for i in j)
 for s in ('same','broad'):
  p=[(t['gap'],t['dot']) for t in load(D/'matches.tsv') if t['series']==s]
  test([(a,b) for a,b in p if same(a) and same(b)],s+' matched IT cut')
 for split in [False,True]:
  z={(r.name,sum(x=='<->' for x in r.cuts[:i])):(r.name,w) for r in read('ZL',split) if r.kind=='P0' for i,w in enumerate(r.words) if i and r.cuts[i-1]=='<->' and re.match('^[oy][kt]',w)}
  print('join',split,len(z))
  if not split:orig=z
  else:print('lost',sorted(set(orig)-set(z)),'gained',sorted(set(z)-set(orig)))
 p=[r for r in load(D.parent/'physical/verified.tsv') if r['gap']=='1']
 sel={(r['id'].rsplit('.w',1)[0],r['word'][:2]) for r in p}
 for v in [orig,z]:
  print('outside',sorted(sel-{(n,w[:2]) for n,w in v.values()}))
 raw={(r.name,i+1) for r in read('ZL') if r.kind=='P0' for i,w in enumerate(r.raw.split('<->')[1:]) if re.match('^[oy][kt]',w)}
 print('raw',len(raw),'raw only',sorted(raw-set(orig)),'read only',sorted(set(orig)-raw))
 for typ in ['ZL','IT']:
  print(typ,'rays',[(r.line,r.words[-1]) for r in read(typ) if r.p=='f67v1' and r.kind=='Ro'])
if __name__=='__main__':verify()
