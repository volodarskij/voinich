from check import *
sys.path.insert(0,str(D.parent/'physical'))
from measure_top import level,maximum,Image
def ratings(folder,j):
 with open(folder/f'J{j}.tsv') as f:
  ratings={k:(cat,int(c)) for k,cat,c in csv.reader(f,delimiter='\t')}
 return ratings
def main():
 a,b=[ratings(D,j) for j in [1,2]]
 raw=load(D/'lookup.tsv')
 assert set(a)==set(b)=={r['card'] for r in raw}
 dec={};neg=[];table=Counter();audit=[]
 for r in raw:
  k=r['card'];ident=r['site'];i=indexes[ident]
  x,u=a[k];y,v=b[k];g=i['gap']
  table[g,x,y]+=1
  now=x if x==y and min(u,v)>=2 else '?'
  dec[ident]=now
  audit.append(dict(site=ident,card=k,gap=g,role=now,word=i['right'],c1=x+str(u),c2=y+str(v)))
  if now=='B' and i['q']!='A':
   with Image.open(D/'cards'/(k+'.jpg')) as im:
    w,h=im.size
    neg.append((k,maximum(level(im),.2*w,.30*h,.8*w,.55*h)))
 write(D/'audit.tsv',audit)
 print('agreement',sum(n for (g,x,y),n in table.items() if x==y),len(a))
 print('table',sorted(table.items()))
 print('exceptions',[(r['card'],r['site'],r['role']) for r in audit if r['role']!=('D' if r['gap'] else 'B')])
 print('negative blank',len(neg),sum(s>=1 for k,s in neg),[(k,s) for k,s in neg if s>=1])
 for tag in ['same','broad']:
  pairs=[(t['gap'],t['dot']) for t in load(D/'matches.tsv') if t['series']==tag]
  print(tag,Counter((dec[x],dec[y]) for x,y in pairs))
  test([(x,y) for x,y in pairs if dec[x]=='D' and dec[y]=='B'],tag+'-D-B')
if __name__=='__main__':main()
