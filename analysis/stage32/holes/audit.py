from grab import *
from check import test
def geom(a):
 d=fol(a['page']);left=a['id'].rsplit('w',1)[0]+'w'+str(a['pos']-1)
 b={w[0]:w for w in d['words']}
 w0=b[left];w1=b[a['id']];h=a['h']
 l=d['lines'][w0[1]][4]
 offsets=[]
 for w in [w0,w1]:
  x,y,t,u=w[2]
  baseline=base(l,(x+t)/2)
  offsets.append(round((u-baseline)/h,3))
 return offsets
if __name__=='__main__':
 flags={a['site']:a['role'] for a in load(S.parent/'width/audit.tsv')}
 wide=[];off={}
 for a in rows:
  if a['id'] not in flags and (a['gap'] or not a['both'] or a['width']<4):continue
  t=geom(a)
  off[a['id']]=max(map(abs,t))
  wide.append(dict(id=a['id'],gap=a['gap'],width=a['width'],left=a['left'],right=a['right'],lheight=t[0],rheight=t[1],role=flags.get(a['id'],'')))
 write(S/'geometry.tsv',wide)
 print('wide',[(r['id'],r['width'],r['left'],r['right'],r['lheight'],r['rheight']) for r in wide if r['width']>=4 and not r['gap']])
 print('offset >2h',sorted((k,v) for k,v in off.items() if v>2))
 for key in ['same','broad']:
  p=[(t['gap'],t['dot']) for t in load(S.parent/'width/matches.tsv') if t['series']==key]
  for lim in [2,1.5]:
   filtered=[(a,b) for a,b in p if max(off[a],off[b])<=lim]
   test(filtered,key+' alignment '+str(lim))
   test([(a,b) for a,b in filtered if flags[a]=='D' and flags[b]=='B'],key+' alignment DB '+str(lim))
 holes=['f89r2.13.w5','f89v1.5.w8','f99r.15.w3','f99v.10.w7','f99v.11.w6','f99v.12.w7','f107r.32.w10','f107r.33.w11','f107v.32.w2']
 for id in holes:
  a=indexes[id]
  print(id,a['left'],'<->' if a['gap'] else '.',a['right'],a['width'],a['cutIT'])
