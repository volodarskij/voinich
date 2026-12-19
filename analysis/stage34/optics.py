from align import *
from itertools import combinations
areas={
'17r':{'E1':(1330,1055,1490,1170),'E2':(1490,1045,1630,1170),'E3':(1635,1070,1820,1170),'E4':(1858,1040,2035,1175),'E5':(2050,1040,2200,1170),'E6':(2230,1020,2410,1140),'E7':(2410,1040,2650,1140),
'A':target['17r']['A'],'B':target['17r']['B'],'C1':(820,1645,1030,1785),'C2':(1060,1645,1220,1780),'C3':(1220,1645,1400,1780),'C4':(1530,1650,1710,1760),'C5':(1740,1630,2000,1780),'C6':(2020,1540,2240,1750),'C7':target['17r']['m']},
'116v':{'R1':(2650,1232,2706,1293),'R2':(2710,1220,2781,1281),
'A':target['116v']['A'],'B':target['116v']['B'],'E1':(3050,1290,3160,1380),'E2':(3160,1232,3320,1380),'E3':(3330,1230,3480,1375),'E4':(3480,1280,3600,1405),'E5':(3670,1255,3810,1380),'E6':(3810,1270,3955,1375),'E7':(3960,1270,4090,1405),'E8':(4130,1275,4260,1370),'E9':(4260,1250,4375,1400),
'C1':(3070,915,3210,1070),'C2':(3210,920,3340,1060),'C3':(3340,955,3480,1060),'C4':(3780,905,3990,1050),'C5':(2590,1140,2710,1235),'C6':(2900,1120,3160,1225),'C7':(3250,1100,3600,1230)}}
def pixels(p,k,box,deltas,r):
 vv=[]
 for b in bands:
    x,y,X,Y=box;u,v=deltas[p,b]
    F=band(p,b,(x+u,y+v,X+u,Y+v),r)
    base=low(F,r)
    vv.append((1-F/base)[r:-r,r:-r].ravel())
 return np.array(vv).T
def angle(x,y):
 return float(np.degrees(np.arccos(np.clip(x@y/(np.linalg.norm(x)*np.linalg.norm(y)),-1,1))))
def test(allv,ng,t,n):
 V={k:v[:n] for k,v in allv.items() if k in ng+t}
 U={k:v for k,v in V.items() if k in ng}
 c=np.median(list(U.values()),axis=0)
 near=angle(V[t[0]],V[t[1]])
 other=min(angle(V[k],w) for k in t for w in U.values())
 within=max(angle(w,c) for w in U.values())
 outside=min(angle(V[k],c) for k in t)
 return near,other,within,outside,int(near<other and outside>within)
def run():
 deltas={(a['p'],int(a['b'])):(int(a['dx']),int(a['dy'])) for a in load(B/'pilot/align.tsv')}
 rows=[];metric=[]
 for p,R in areas.items():
  for rad in [24,14]:
   P={k:pixels(p,k,box,deltas,rad) for k,box in R.items()}
   D={k:V[:,:3].mean(axis=1) for k,V in P.items()}
   mid=min(np.quantile(D[k],.98) for k in R if k[0] in 'EAB')
   for mode in ['dark05','dark10','level']:
    V={}
    for k,W in P.items():
     d=D[k]
     mask=((d>=.8*mid)&(d<=mid)) if mode=='level' else d>=np.quantile(d,1-.01*int(mode[-2:]))
     val=np.median(W[mask],axis=0) if mask.any() else np.full(5,np.nan)
     V[k]=val
     rows.append(dict(p=p,r=rad,mode=mode,k=k,box=','.join(map(str,R[k])),n=int(mask.sum()),**{'b%d'%b:round(float(c),6) for b,c in zip(bands,val)}))
    E=[k for k in R if k.startswith('E')]
    for n in [4,5]:
     for t in ([['R1','R2']] if p=='116v' else [])+[['C1','C2'],['C3','C4'],['C5','C6'],['A','B']]:
      obs=test(V,E,t,n)
      z=E+t
      trials=[test(V,[k for k in z if k not in pair],list(pair),n) for pair in combinations(z,2)]
      nd=min(int(a['n']) for a in rows if a['p']==p and a['r']==rad and a['mode']==mode and a['k'] in z)
      metric.append(dict(p=p,r=rad,mode=mode,bands=n,a=t[0],b=t[1],minpts=nd,**dict(zip(['pair','other','max_in','min_out','pass'],[round(q,3) for q in obs])),passing=sum(x[-1] for x in trials),total=len(trials)))
 write(B/'optical/vectors.tsv',rows);write(B/'optical/test.tsv',metric)
if __name__=='__main__':run()
