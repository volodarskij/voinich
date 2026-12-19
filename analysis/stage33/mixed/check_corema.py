"""Reproduce the corpus audit. Requires Python 3, requests. Does not read or write images."""
import re,requests,unicodedata as ud,hashlib,concurrent.futures,collections,csv,sys
from pathlib import Path
out=Path(__file__).parent
manifest='''a1 b1 b2 b3 b4 b5 b6 br1 bs1 bs2 db1 ds1 er1 er2 gr1 h1 h2 h3 h4 ha1 hi1 k1 ka1 ka2 ka3 ko1 m1 m2 m5 m6 m7 m8 m9 m10 m11 mi1 n1 n2 pa1 pr1 sb1 sb2 sb3 so1 st1 ste1 w1 w2 w4 wo1 wo2 wo3 wo4 wo7 wo8 wo9 wo10 wo11 wol1'''.split()
patterns={'so_nim':r'\bso nim\b','milch':r'\b[a-z]*milch\b','mich':r'\b[a-z]*mich\b','goat_milk':r'\bg[ae][iye]?[sz]{1,3}(?:en|in|e)? ?mi[l]?ch\b','goat_liver':r'\b[bp][oau][ckxgh]{1,4}(?:s|es|z|ez)? ?lebe?r[a-z]*\b','gas':r'\bgas ?mich\b','pox':r'\b[pb]ox ?leber\b','cond_milk':r'\bso nim (?:[a-z]+ ){0,2}[a-z]*milch\b','cond_mich':r'\bso nim (?:[a-z]+ ){0,2}[a-z]*mich\b'}
def get(doc):
 u='https://gams.uni-graz.at/o:corema.'+doc+'/TEI_SOURCE'
 try:
  r=requests.get(u,timeout=22);r.raise_for_status()
  sha=hashlib.sha256(r.content).hexdigest();t=r.content.decode()
  t=re.split('<body[^>]*>',t,maxsplit=1)[1].split('</body>')[0]
  t=re.sub(r'<(am|del|note|gap)\b[^>]*>.*?</\1>','',t,flags=re.S)
  t=re.sub(r'<lb\b[^>]*?n="([^"]*)"[^>]*>',r' §\1§ ',t)
  t=re.sub(r'<pb\b[^>]*?n="([^"]*)"[^>]*>',r' ¶\1¶ ',t)
  t=re.sub(r'<[^>]+>','',t).replace('ſ','s')
  t=''.join(c for c in ud.normalize('NFD',t) if not ud.combining(c))
  p=l='?';loc=[];a=[]
  for tok in t.split():
   if tok.startswith('§') and tok.endswith('§'): l=tok[1:-1]
   elif tok.startswith('¶') and tok.endswith('¶'):p=tok[1:-1]
   else:
    a.append(tok.lower());loc.extend([(p,l)]*(len(tok.lower())+1))
  t=' '.join(a)
  hits=[];counts={}
  for k,pat in patterns.items():
   it=list(re.finditer(pat,t)); counts[k]=len(it)
   if k in ['goat_milk','mich','goat_liver','cond_mich','cond_milk']:
    for m in it:
     hits.append((doc,k,*loc[m.start()],m[0]))
  return [doc,u,sha,len(a),*(counts[k] for k in patterns)],hits
 except Exception as e:
  print(doc,str(e),file=sys.stderr)
  return [doc,u,'ERROR'],[]
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(5) as pool:
  rows=list(pool.map(get,manifest))
 for name,head,vals in [('corema.tsv',['id','url','sha256','ntok',*patterns],[r for r,h in rows]),('locations.tsv',['id','type','page','line','match'],[e for r,h in rows for e in h])]:
  with (out/name).open('w',encoding='utf-8') as f:
   w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(head);w.writerows(vals)
 print(dict(zip(['ntok',*patterns],map(sum,zip(*(r[3:] for r,h in rows if len(r)>3))))))
