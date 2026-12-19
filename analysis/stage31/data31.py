from iv import *
from collections import Counter, defaultdict
from functools import lru_cache
import csv,json
def tsv(f):
 with f.open() as h:return list(csv.DictReader(h,delimiter='\t'))
links=tsv(B.parent/'stage30/variant/links.tsv')
strong=[i for i,l in enumerate(links) if int(l['id']) in [54,212,213,225,240]]
@lru_cache(None)
def ms(book='ZL',join=True,two=False):
 bypage=defaultdict(list);hand={};rw={}
 for r in read(book,join=join):
  if r.kind=='P0':
   bypage[r.p].extend([w for w in r.words if w])
   if two:bypage[r.p].extend(a+b for a,t,b in zip(r.words,r.cuts,r.words[1:]) if t in ['.',','] and a and b)
   hand[r.p]=r.hand
  if r.kind=='Lf':rw[r.name]=r
 L=[];A=[];H=[]
 for r in links:
  words=rw[r['label_position']].words
  assert [r['word']]==words,(book,r,words)
  L.append(words[0]);A.append(bypage[r['picture']]);H.append(hand[r['picture']])
 return L,A,H
def words(t):
 return re.findall(r'[^\W\d_]+',t.casefold(),re.U)
def english(t):return words(re.sub("[-’']",'',t))
def corpus(name):
 a=json.loads((B/({'en':'english','de':'german','nat':'german','la':'historical'}[name]+'/articles.json')).read_text())
 if name=='en':
  for r in tsv(B/'english/links.tsv'):
   if r['ref'].isdigit() and r['single']:
    rec=a[int(r['ref'])-1];assert english(r['primary'])==[r['single']]
    yield r['plate'],r['single'],english(rec['text'])
 else:
  for r in a:
   if name!='la' and (name=='nat')!=r['id'].startswith('megenberg'):continue
   nameparts=words(r['label'])
   if len(nameparts)==1:yield r['id'],nameparts[0],words(r['text'])
def stem(w,v):
 n=max(4,len(w)-2,len(v)-2)
 return len(v)>=n and len(w)>=n and w[:n]==v[:n]
if __name__=='__main__':
 for b in FILES:
  for j in (True,False):print(b,j,list(map(len,ms(b,j)[1])))
 for n in ('la','en','de','nat'):print(n,len(list(corpus(n))))
