from align import *
def ties():
 Y=np.array(Image.open(B/'views/f17r.jpg').convert('L'))
 R=np.array(Image.open(FMS('17r')).convert('L'))
 D=fol('f17r'); rows=[]
 for i,(l,k,box,a,b,c,*rest) in enumerate(D['words']):
  if not box:continue
  x,y,X,Z=box
  # Sample across a Yale word at the approximate scale of the other camera.
  x0=(x+X)//2;y0=(y+Z)//2
  h,w=63,max(60,min(148,int(.85*(X-x))))
  xx=x0+np.rint(np.arange(-w,w)/1.86).astype(int);yy=y0+np.rint(np.arange(-h,h)/1.86).astype(int)
  T=Y[yy[:,None],xx].astype(float)
  u=int(x0*1.86);v=int(y0*1.86+700)
  pad=112
  F=clip(R,(u-w,v-h,u+w,v+h),pad+20).astype(float)
  dx,dy,t,t2=peak(hp(F)[20:-20,20:-20],hp(T),pad)
  rows.append(dict(i=i,locus=l,word=a,other=c,x0=x0,y0=y0,u=u+dx,v=v+dy,dx=dx,dy=dy,cc=t,next=t2))
 write(B/'end/tie.tsv',rows)
if __name__=='__main__':ties()
