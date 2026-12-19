"""Read original Yale JPEGs and numeric map. Only numeric outputs."""
import csv, re, json, sys
from pathlib import Path
import numpy as np
import cv2
cv2.setNumThreads(1)
from pixels import enclosed
from PIL import Image
from collections import defaultdict, Counter

def rows(p):
 f=json.loads(Path('scans/'+p+'.json').read_text())
 img=np.asarray(Image.open('scans/'+p+'.jpg'))[:,:,1]
 assert img.shape==(f['height'],f['width'])
 GG=defaultdict(list)
 for g in f['glyphs']:GG[g[0]].append(g)
 last={w[1]:k for k,w in enumerate(f['words'])}
 for k,w in enumerate(f['words']):
  wi,j,_,W=w[:4]
  lin=f['lines'][j]
  mat=re.search('a(m|r|i{1,2}n|l)$',W)
  if not mat or w[4]!=W or lin[1]!='P' or not w[8]: continue
  e=mat[1];gs=GG[k][-len(e)-1:]
  if ''.join(g[1] for g in gs)!='a'+e or any(g[3] not in ('T1','TA') or not g[2] for g in gs):continue
  if lin[-1] is None or not lin[-1][4]: print("No height",wi);continue
  a,term=gs[0][2],gs[-1][2];h=lin[-1][4]
  info=dict(page=p,hand=f['hand'],id=wi,word=W,end=e,da=int(W.endswith('da'+e)),atlast=int(last[j]==k),xheight=h,anchor=a[2],base=a[3],x=term[0],right=term[2],tier=' '.join(g[3] for g in gs),URL=f['service']+'/%s,%s,%s,%s/full/0/default.jpg'%(a[0]-44,round(a[3]-3*h),term[2]-a[0]+66,round(5*h)))
  yield img,info
def normimg(img,x,b,h):
 D=24
 xx,yy=np.meshgrid(np.arange(-D,5*D+1),np.arange(-3*D,2*D+1))
 ix=(x+xx*h/D).astype('float32');iy=(b+yy*h/D).astype('float32')
 I=cv2.remap(img,ix,iy,cv2.INTER_LINEAR).astype(float)
 hi,lo=np.percentile(I[35:82,16:63],[78,2])
 return np.clip((hi-I)/max(35,hi-lo),0,1)
def stem(I):
 # Match a broad diagonal downstroke with left boundary and finite height.
 x,y,u=np.meshgrid(np.arange(0,18),np.arange(-8,9),np.arange(20),indexing='ij')
 X=np.rint(x+24+(u-10)*.28).astype(int);Y=y+72-22+u
 sc=lambda d:I[Y,X+d]
 body=((sc(-2)+sc(2)+sc(0))/3).mean(axis=2)
 sep=(sc(-7)+sc(-8)).mean(axis=2)*.5
 limit=(I[Y[:,:,:4]-5,X[:,:,:4]-1]+I[Y[:,:,-4:]+6,X[:,:,-4:]+1]).mean(axis=2)*.5
 score=body-.36*sep-.38*limit-((x[:,:,0]-7)/19)**2*.32-(y[:,:,0]/14)**2*.18
 dx,dy=np.unravel_index(np.argmax(score),score.shape)
 return dx+24,dy+72-8,score.max()
def extract(img,inf):
 h=inf['xheight']
 I=normimg(img,inf['x'],inf['base'],h)
 x,b,quality=stem(I)
 # Darkest bridge on ray toward top right.
 zz=np.arange(-31,0)
 xx=np.arange(8,15)
 bridge=np.mean([I[b+zz[:,None]+np.rint((11-xx)*.48).astype(int)+off,x+xx] for off in (-2,-1,0,1,2)],axis=(0,2))
 best=np.argmax(bridge)
 z=-zz[best]/24
 # Reflects horizontal crosscut from body toward curve.
 L=I[b-62:b+10,x-13:x+41]
 def loop(t):
  return max([a/576 for a,cx,cy in enclosed(L<t) if cy<62-24 and 10<=cx<45]+[0.])
 obs=dict(dx=x-24,dy=b-72,fit=quality,attach=z,bridge=bridge[best],loop25=loop(.25),loop35=loop(.35),loop45=loop(.45))
 # Fixed-height non-overlapping statistical summaries of dark pixels 
 M=I[b-60:b+12,x-6:x+30]
 V=M.reshape(12,6,6,6).mean(axis=(1,3))
 J=normimg(img,inf['anchor'],inf['base'],h)
 ax,ab,aq=stem(J)
 block=J[ab-36:ab,ax-6:ax+66].reshape(6,6,12,6).mean(axis=(1,3))
 obs.update(ax=ax-24,ay=ab-72,afit=aq)
 return obs,V,block
def write(name,records):
 with open(name,'w') as f:
  c=csv.DictWriter(f,fieldnames=records[0].keys(),delimiter='\t',lineterminator='\n')
  c.writeheader()
  for r in records:c.writerow({k:round(v,5) if isinstance(v,float) else v for k,v in r.items()})
def run(pages):
 rr=[]; vv=[]; blocks=[]
 for p in pages:
  for img,inf in rows(p):
   info,V,block=extract(img,inf)
   rr.append(inf|info);vv.append(V);blocks.append(block)
 write('measurements.tsv',rr)
 if 'f108v' in pages:write('pilot_measurements.tsv',[r for r in rr if r['page']=='f108v'])
 np.save('bins.npy',np.array(vv))
 np.save('after_a.npy',np.array(blocks))
 return rr,np.array(vv)
if __name__=='__main__':
 rr,vv=run(sys.argv[1:] or [x.stem for x in sorted(Path('scans').glob('*.json'))])
 for e in ('r','in','iin','m','l'):
  a=[r for r in rr if r['end']==e]
  print(e,len(a),*(k+' '+str(np.round(np.percentile([r[k] for r in a],[10,25,50,75,90]),2)) for k in ['attach','bridge','fit']),*[sum(r[k]>0 for r in a) for k in ['loop25','loop35','loop45']])
  if len(rr)<300:print(' '.join('%s %.2f/%.2f'%(r['id'].split('.',1)[1],r['attach'],r['bridge']) for r in a if r['da'] or e=='m'))
