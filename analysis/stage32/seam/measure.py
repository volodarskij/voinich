from pathlib import Path
import math,sys,statistics as st,csv,collections
S=Path(__file__).absolute().parent
sys.path.insert(0,str(S.parent))
from iv import *
def ang(x,y):return math.degrees(math.atan2(x,-y))%360
def delta(a,b):return abs((a-b+180)%360-180)
def run(j):
 l=[list(map(float,x.split())) for x in (S/f'points{j}.tsv').read_text().splitlines() if x.strip()]
 assert len(l)>17 and all(len(r)==4 for r in l[:17]);cx,cy=610,710
 gaps=[ang(x-cx,y-cy) for x,y in l[17:]]
 print('reader',j,'external dividers',len(gaps),[round(x,2) for x in gaps])
 for w in [.5,0,1,2]:
  aa=[ang(x*(1-w)+a*w-cx,y*(1-w)+b*w-cy) if w!=2 else ang(a-x,b-y) for x,y,a,b in l[:17]]
  steps=[(b-a)%360 for a,b in zip(aa,aa[1:]+aa[:1])]
  med=st.median(steps);u=steps.index(max(steps));near=[min(delta(x,y) for y in gaps) for x in aa]
  print(w,'axis of .27',round(aa[14],3),'median',round(med,2),'max',round(max(steps),2),'ratio',round(max(steps)/med,2),'edges',[u+13,(u+1)%17+13],'distance .27',round(near[14],2),'compatible',[i+13 for i,k in enumerate(near) if k<=med/2])
  if w==.5:
   with open(S/f'axis{j}.tsv','w') as f:
    f.write('ray\tangle\tstep\tnearest\n')
    for i,(a,b,c) in enumerate(zip(aa,steps,near),13):print(i,round(a,3),round(b,3),round(c,3),sep='\t',file=f)
def find(key):
 c=collections.Counter()
 for r in read(key):
  for i,w in enumerate(r.words):
   for j in range(i,min(i+2,len(r.words))):
    if not all(r.words[i:j+1]) or not all(k in '.,' for k in r.cuts[i:j]):continue
    u=''.join(r.words[i:j+1])
    if u in ['dairal','dairol']:
     k=w if j==i else w+r.cuts[i]+r.words[j]
     print(r.name,r.kind,i+1,k,r.words[j+1:j+3], 'first' if not i else 'inside')
     c[r.kind,k]+=1
 print(sorted(c.items()))
if __name__=='__main__':
 for j in [1,2]:run(j)
 for k in ['ZL','IT']:print(k);find(k)
 for file in ['main','split']:
  with open(S.parent/'radial'/(file+'.csv')) as f:r=list(csv.DictReader(f))
  for k in ['next_step_deg','next_distance_samples']:
   print(file,k,[(z['center_deg'],z[k]) for z in sorted(r,key=lambda z:-float(z[k]))[:4]])
