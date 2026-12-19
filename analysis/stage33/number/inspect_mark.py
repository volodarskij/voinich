from PIL import Image
import numpy as np
from pathlib import Path
B=Path(__file__).parent
def read(n):
 return np.asarray(Image.open(B/('raw/'+n+'.jpg')).convert('L'),dtype='float64')
def smooth(a,r=1.):
 x=np.arange(-int(3*r),int(3*r)+1)
 k=np.exp(-x*x/(2*r*r))
 def conv(v):return np.convolve(v,k/k.sum(),mode='same')
 return np.apply_along_axis(conv,0,np.apply_along_axis(conv,1,a))
def corr(field,template):
 h,w=template.shape
 def box(M):
  S=np.pad(M,((1,0),(1,0))).cumsum(0).cumsum(1)
  return S[h:,w:]+S[:-h,:-w]-S[h:,:-w]-S[:-h,w:]
 k=template-template.mean()
 s=field.shape
 dot=np.fft.ifft2(np.fft.fft2(field)*np.fft.fft2(k,s).conj()).real[:s[0]-h+1,:s[1]-w+1]
 return dot/np.sqrt((k*k).sum()*np.maximum(box(field**2)-box(field)**2/k.size,1e-8))
