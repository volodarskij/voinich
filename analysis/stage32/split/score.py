from study import *
import csv
key={x['card']:x['src'] for x in load(S/'key.tsv')};key['-']='-'
for j in [1,2]:
 print('reader',j)
 with open(S/f'reader{j}.tsv') as f:raw=list(csv.reader(f,delimiter='\t'))
 assert {r[0] for r in raw}=={k for k in key if k[0]=='B'}
 marks={}
 for b,u,v,w in raw:
  q=key[b][:-1];l,r=key[u],key[v]
  a,t={'AV':(['24'],['v'+str(j) for j in range(4)]),'CB':(['37'],['38']),'X':(['25','39','47'],['-']),'T':(['40','45'],['-'])}[q]
  marks.setdefault(q,[]).append((int(l in a),int(r in t),int(l in a and r in t)))
  print(b,key[b],l,r,'conf',w,(l in a and r in t))
 for k,vals in sorted(marks.items()):print(k,'first,second,both',*[sum(u) for u in zip(*vals)])
print('9->11 normalized for local 8th/12th centers calculated from wide native crops')
around={8:[(1492,571),(2624,1299),(1884,2373),(835,1774)],12:[(1898,553),(2636,1627),(1558,2366),(810,1411)]}
for j in range(4):
 t=[angle(*({**slots,**around})[i][j]) for i in [8,9,10,10.5,11,12]]
 steps=[(b-a)%360 for a,b in zip(t,t[1:])]
 print('quarter',j+1,'8-9,9-10,10-10b,10b-11,11-12',*[round(u,2) for u in steps], 'relative span for 9-11',round(sum(steps[1:4])/((steps[0]+steps[-1])/2),3))
