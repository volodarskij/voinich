from read_gap import *
import hashlib,gzip,os
def verify():
 for x in load(B/'history/sources.tsv'):
  val=gzip.decompress((B/'history/raw'/(x['id']+'.xml.gz')).read_bytes())
  assert hashlib.sha256(val).hexdigest()==x['sha256']
 assert (B/'cross/stats.tsv').read_bytes()==(B/'gapcheck/stage35_stats.tsv').read_bytes()
 for book in FILES:
  k={r['role']:r for r in load(B/'cross/stats.tsv')if r['shift']=='0' and r['book']==book}
  for name in ['wrap','in']:
   z=[a for a in load(B/'cross'/(book+'-pages.tsv')) if a['role']==name and a['shift']=='0']
   n=sum(int(a['n'])for a in z)
   assert int(k[name]['n'])==n
   assert abs(float(k[name]['bits'])-sum(float(a['actual'])-float(a['expected'])for a in z)/n)<1.e-6
  assert abs(float(k['wrap']['bits'])/float(k['in']['bits'])-float(next(r['ratio'] for r in load(B/'histwrap/ratio.tsv') if r['corpus']==book)))<5.e-6
 assert len(load(B/'views/labels.tsv'))==22
 assert len(load(B/'control/reader/guesses.tsv'))==145
 assert len(load(B/'control/packet/test.tsv'))==145*45
 assert len(load(B/'copy/contacts-a.tsv'))==43
 assert len(load(B/'control/strict.tsv'))==1000
 for a,b,target in [('chol','cthy',1.0899),('chal','cthy',-2.63129)]:
  assert abs(guess('ZL','A1',a,b,'dar')-target)<1.e-5
 for x in load(B/'control/graded.tsv'):
  if x['mode']=='real':assert x['correct']==''and x['batch']=='B021'
 print('Cross checks passed')
if __name__=='__main__':verify()
