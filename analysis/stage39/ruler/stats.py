from measure import *
from math import hypot
from statistics import mean,linear_regression,correlation
import csv
from collections import Counter
import itertools
def read(n):return {int(p['id']):p for p in csv.DictReader(open(n+'.tsv'),delimiter='\t')}
def xybar(i):
    row=long[i]
    path=f'iiif/B{i:02}.jpg'
    x,y,w,h=map(int,urls[path].split('/')[-4].split(','))
    a=radians(-int(urls[path].split('/')[-2]))
    with Image.open(path) as im: W,H=im.size
    def point(u):
        return x+w/2+(u-W/2)*cos(a)/3,y+h/2+(u-W/2)*sin(a)/3
    lines=list(map(int,row['x'].split(',')))
    return point(lines[0]),point(lines[-1]),point(mean(lines)),len(lines)
def rs(s):
    v=list(map(int,s.split('-')))
    return range(min(v),1+max(v))
def prediction(train,test):
    fit=linear_regression([x[0] for x in train],[x[1] for x in train])
    return [(abs(fit.slope*r+fit.intercept-n),abs(mean(x[1] for x in train)-n)) for r,n,*_ in test]
def display(err):
    return [round(mean(v),3) for v in zip(*err)]
long=read('long'); picks=read('picks')
urls=dict(s.split() for s in open('bars.txt'))
bars={i:xybar(i) for i in long}
detailed=[]; ticks=[]; groups=[]
for i,(l,r,c,n) in bars.items():
    l2,r2,c2,n2=bars[i%46+1]; gap=hypot(l2[0]-r[0],l2[1]-r[1]); dist=hypot(c2[0]-c[0],c2[1]-c[1])
    half='U' if c[1]<1490 else 'D'
    groups.append((n,half,dist,i))
    x=[i,round(c[0]),round(c[1]),round(angle(*c),1),half,n,long[i]['range'],long[i]['next'],round(gap,1) if i!=36 else '',round(dist,1) if i!=36 else '']
    if i in picks:
        row=picks[i];a,b=[len(row[k+'_x'].split(',')) for k in ('outer','inner')]
        x.extend([a,b,row['quality']])
        ticks.append((gap,(a+b)/2,half,i,a,b,row['quality'],row['type']))
    else:x.extend(['','',''])
    detailed.append(x)
with open('positions.tsv','w') as f:
    out=csv.writer(f,delimiter='\t',lineterminator='\n');out.writerow('id X Y angle half long range next gap_to_next centre_distance outer inner quality'.split());out.writerows(detailed)
print('Long',Counter((h,n) for n,h,*_ in groups))
print('Next',Counter(long[i]['next'] for i in long))
print('Digits',[(i,round(gap,1),n,h) for gap,n,h,i,*_ in ticks])
for dataset in [[r for r in ticks if r[-1]=='ticks' and r[-2]!='C'],[r for r in ticks if r[-1]=='ticks'],[r for r in ticks if r[-1]=='loops'],ticks]:
    print('ids',[r[3] for r in dataset])
    print('paired',sum(r[4]==r[5] for r in dataset),sum(abs(r[4]-r[5])<=1 for r in dataset))
    for cutoff in [0,1]:
        possibilities=[[int(abs(a-b)<=cutoff) for a,b in itertools.product(rs(picks[i]['outer_range']),rs(picks[i]['inner_range']))] for *_,i,a,b,quality,typ in dataset]
        print('threshold',cutoff,sum(map(min,possibilities)),sum(map(max,possibilities)))
    if len(dataset)<4:continue
    print('rho',round(correlation([r[0] for r in dataset],[r[1] for r in dataset],method='ranked'),3),'LOO',display([prediction([q for q in dataset if q!=r],[r])[0] for r in dataset]))
    for h in 'UD':
        train=[r for r in dataset if r[2]==h];test=[r for r in dataset if r[2]!=h]
        print('train',h,'rho',round(correlation([r[0] for r in train],[r[1] for r in train],method='ranked'),3),'transfer',display(prediction(train,test)))
print('bar count vs span')
for h in 'UD':
    print('half',h,'unambiguous',Counter(n for n,hh,dist,i in groups if hh==h and '-' not in long[i]['range']))
for n in [2,3,4,5]:
    spans=[dist for k,h,dist,i in groups if k==n and i!=36]
    print(n,len(spans),mean(spans))
