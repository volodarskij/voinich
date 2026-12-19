from edge import *
from PIL import Image
# Transects from ruler/scan.py. Recenter with the largest contrast in ±12 pixels
# (4 native pixels) on the preselected upper and lower bands, in registered IIIF views.
zones={5:(565,633,235,945,-43),9:(450,511,250,875,9),15:(465,539,260,800,-22),19:(535,621,296,943,45),21:(473,540,218,864,-10),39:(530,607,328,899,0),44:(414,478,173,861,-8)}
def centre(im,zone,which,g):
 y0,y1,x0,x1,dy=zone
 def locate(x):
  y=[y0,y1][which]+round((x-x0)*dy/(x1-x0))
  rgb=im[y-10:y+10,x-15:x+16].mean(axis=0)
  vals=np.convolve(rgb[:,0]-rgb[:,2]-.45*rgb[:,1],np.ones(7)/7,mode='valid')
  return x-12+vals.argmax()
 return np.array(list(map(locate,g)))
def series(a,detrend):
 a=np.diff(a).astype(float)
 x=np.arange(len(a));x=x-x.mean();a-=a.mean()
 if detrend:a-=x*float(np.dot(x,a)/np.dot(x,x))
 return a/np.linalg.norm(a) if np.linalg.norm(a)>1e-8 else a*0
def main():
 stats=[];parts=[]
 for pix in [0,1]:
  for trend in [0,1]:
   for subset in ['AB','A']:
    null=np.array([0.]);n=0;plus=0
    for r in load(B/'ruler/picks.tsv'):
     if r['type']!='ticks' or r['quality']not in subset:continue
     i=int(r['id']);a,b=[np.array(list(map(int,r[w+'_x'].split(','))))for w in ('outer','inner')]
     if len(a)!=len(b):continue
     if pix:
      img=np.asarray(Image.open(B/'ruler/iiif'/f'T{i:02}.jpg'),dtype=float)
      a,b=centre(img,zones[i],0,a),centre(img,zones[i],1,b)
     n+=1
     u=series(a,trend);v=series(b,trend)
     vals=np.array([np.dot(u,np.roll(v,k))for k in range(len(u))])
     null=(null[:,None]+vals).ravel()
     plus+=int(vals[0]>0)
     if subset=='AB':
      parts.append(dict(pixel=pix,trend_removed=trend,id=i,a=','.join(map(str,np.diff(a))),b=','.join(map(str,np.diff(b))),corr=round(float(vals[0]),5)))
    stats.append(dict(pixel=pix,trend_removed=trend,subset=subset,n=n,positive=plus,mean=round(float(null[0]/n),5),total=len(null),atleast=int(sum(null>=null[0]-1e-10)),p=round(float(np.mean(null>=null[0]-1e-10)),6)))
 write(out/'spacing.tsv',stats);write(out/'intervals.tsv',parts)
if __name__=='__main__':main()
