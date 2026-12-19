from measure import *
from collections import Counter
import itertools
def audit():
  c=0;size=0
  for f in ('previews','zones','extra','download'):
   data=read(f)
   for t in data:
    assert t['status']=='OK',t
    assert hashlib.sha256((images/(t['id']+'.jpg')).read_bytes()).hexdigest()==t['sha256']
    c+=1;size+=int(t['bytes'])
  print('IIIF',c,size)
  score=read('scores');targets=read('targets')
  print('measured',Counter(r['group'] for r in score))
  assert len([r for r in score if r['group']=='word'])==sum(int(r['selected'])for r in targets)
  print('folio count',len(set(r['id'].split('.')[0] for r in score if r['group']in ('word','single'))))
  print('group, words total, words with box, raw @ codes in selected words')
  for group in ('rare','uncertain_single','uncertain','c','r','RF_single'):
   data=[r for r in targets if group in r['group'].split(',')]
   print(group,len(data),sum(int(r['selected'])for r in data),sum(r['ZL'].count('@') for r in data if r['selected']=='1'))
  print('without box, @ words',[(r['id'],r['ZL'])for r in targets if 'rare' in r['group'] and not r['selected']=='1'])
  print('code counts across complete sources')
  for src,path in sources.items():
   lines=read_ivtff(path);n=Counter()
   for i,(l,k,ws) in enumerate(lines):
    if not outside(l):continue
    for j,w in enumerate(ws):
     if w in ['c','r','?']:n[w]+=1
     if re.fullmatch('@[0-9]+;',w):n['@_alone']+=1
     if w=='c' and j+1<len(ws):n['c then '+ws[j+1]]+=1
     if w=='c' and j==len(ws)-1 and i+1<len(lines) and lines[i+1][0].split('.')[0]==l.split('.')[0]:n['c at end']+=1
   print(src,n)
  gc=root/'../../../data/voyn_101.txt'
  print('GC',hashlib.sha256(gc.read_bytes()).hexdigest())
  for ch in [0xca,0xcb,0xc8]:
   print(hex(ch),[(l.partition(b'>')[0].decode('ascii'),[n+1 for n,w in enumerate(l.partition(b'>')[2].strip(b'=-').split(b'.')) if bytes([ch])in w])for l in gc.read_bytes().splitlines() if bytes([ch]) in l.partition(b'>')[2]])
  print('closest external hits')
  limit=max(float(t['dist38'])for t in score if t['group']=='positive')
  print(limit,[(t['id'],t['dist38'])for t in score if t['group'] in ('word','single') and float(t['dist38'])<=limit])
  print('top C37', [(t['id'],t['dist37'])for t in sorted(score,key=lambda t:float(t['dist37'])) if t['group'] in ('word','single')][:8])
if __name__=='__main__':audit()
