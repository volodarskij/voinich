from slices import *
target={'17r':dict(A=(2690,1015,2950,1160),B=(2950,1030,3100,1165),m=(3990,2150,4180,2290)),
'116v':dict(A=(2530,1300,2720,1405),B=(2750,1255,3020,1400),a1=(2532,1332,2585,1397),o2=(2621,1319,2674,1380))}
def low(V,r=20):
 n=2*r+1
 z=np.pad(V,((r+1,r),(r+1,r)),mode='reflect').astype(float).cumsum(0).cumsum(1)
 return (z[n:,n:]+z[:-n,:-n]-z[:-n,n:]-z[n:,:-n])/(n*n)
def hp(V,r=20):return V-low(V,r)
def band(p,b,box,pad=0):
 x,y,X,Y=box
 for k,(u,v,U,V) in rect[p].items():
    if u<=x-pad and v<=y-pad and U>=X+pad and V>=Y+pad:
     return clip(local(p,b,k),(x-u,y-v,X-u,Y-v),pad)
 raise ValueError(box)
def check():
 out=[]
 for p in rect:
  a=jpeg(p)
  for b in bands:
   row=[]
   for name,box in [*enumerate(fields(p)),*target[p].items()]:
    pad=45 if isinstance(name,int) else 12
    W=local(p,b,'w%d%d'%(turn_for(p),name))[5:-5,5:-5] if isinstance(name,int) else band(p,b,box,pad+20)
    V=clip(a,box,20)
    dx,dy,c,c2=peak(hp(W)[20:-20,20:-20],hp(V)[20:-20,20:-20],pad)
    row.append(dict(p=p,b=b,box=name,x=dx,y=dy,cc=c,runner=c2,delta=round(c-c2,4)))
   med=np.median([(o['x'],o['y']) for o in row[:3]],axis=0).astype(int)
   for o in row:o.update(dx=med[0],dy=med[1],ok=int(o['delta']>=.07 and max(abs(med-[o['x'],o['y']]))<=3))
   out.extend(row)
 write(B/'pilot/align.tsv',out)
if __name__=='__main__':check()
