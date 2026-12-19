from align import *
import cv2 as cv
T=B/'tip'
def score(raw,frac):
 n=len(raw);m=n//2
 dark,bg=np.quantile(raw[n//5:n-n//5,n//5:n-n//5],[.06,.88])
 md=raw<(bg-(bg-dark)*frac)
 n0,M,stats,C=cv.connectedComponentsWithStats(md.astype(np.uint8))
 ys,xs=np.where(M>0)
 weights=np.bincount(M[ys,xs],np.exp(-.5*((ys-m)**2+(xs-m)**2)/(.15*n)**2),minlength=n0)
 if n0<2:return 0.
 code=int(np.argmax(weights))
 x,y,w,h,area=stats[code]
 # Only the outline in the central area is attributed to the same letter.
 L=max(x,round(.16*n));R=min(x+w,round(.84*n))
 if R-L<7 or h<5:return 0.
 V=M[0:round(n*.84),L:R]==code
 e=np.max(V*np.arange(len(V))[:,None],axis=0).astype(float)
 e=np.convolve(np.pad(e,1,mode='edge'),[.25,.5,.25],mode='valid')
 left=np.maximum.accumulate(e);right=np.maximum.accumulate(e[::-1])[::-1]
 gap=np.minimum(left,right)-e
 return float(np.max(gap[round((R-L)*.35):round((R-L)*.86)]))/min(n*.68,h)
def scores(raw):
 v=[round(score(raw,r),5) for r in [.35,.45,.55,.65,.75]]
 return [round(float(np.median(v)),6)]+v
def examples(test=False):
 folder=T if test else B.parent/'stage33/glyph'
 for r in load(folder/('test.tsv' if test else 'key.tsv')):
  path=folder/('other' if test else 'blind')/(r['card']+'.jpg')
  yield r['p'],r.get('q','-'),r['card'],r['g'],np.array(Image.open(path).convert('L'),dtype=float)
def rawdata():
 for i,(x,y) in enumerate([(2561,1366),(2649,1358)]):
  for b in bands:
    yield 'f116v','T',str(i+1)+'_b'+str(b),'?',band('116v',b,(x-30,y-30,x+30,y+30))
def records(gen):
 for p,q,k,g,R in gen:
  yield dict(p=p,q=q,k=k,g=g,**dict(zip(['median','r35','r45','r55','r65','r75'],scores(R))))
if __name__=='__main__':
 write(T/'old.tsv',list(records(examples()))+list(records(rawdata())))
