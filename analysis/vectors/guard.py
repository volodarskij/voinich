from train import *
Z=zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip')
R=np.load(P.parent/'optical5/optical.npz')['R']
targets=C[test];gaps=[];w=a['words'][test];idx=a['I'][test]
for p in focus:
 f=json.loads(Z.read('data/v1/folio/'+p+'.json'))
 r=R[R[:,0]==p]
 for i in np.where(pages[test]==p)[0]:
  j=idx[i];_,_,h,x,b=r[j];h,x,b=map(int,(h,x,b))
  boxes=[box for wi,c,box,t,*_ in f['glyphs'] if box and t=='T1' and c==targets[i,1] and f['words'][wi][0]==w[i] and x-2<=(box[0]+box[2])/2<x+b+2 and abs(box[3]-13-h)<20]
  assert len(boxes)==1
  left=int(r[j-1,3])+int(r[j-1,4]);right=int(r[j+1,3])
  gaps.append(min(boxes[0][0]-left,right-boxes[0][2]))
r=dict(np.load(P/'all.npz'))
for mode in ['away','toward','density']:r[mode]=np.load(P/(mode+'.npy'))
r['mixSeparate']=.8*r['evaJoint']+.2*r['separate']
save('gaps','word localID gap',zip(w,idx,gaps))
out=[]
for d in [-10000,0,3,6]:
 keep=np.array(gaps)>=d;t=y[test][keep]
 for name in ['evaJoint','separate','density','away','toward','mix','mixSeparate','EVA']:
  q=r[name][keep];row=[d,name,len(t),np.mean(q.argmax(1)==t),-np.log2(q[np.arange(len(t)),t]).mean()]
  print(*row);out.append(row)
save('guarded','gap model n accuracy bits',out)
