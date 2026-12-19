from compare import *
import importlib.util
spec=importlib.util.spec_from_file_location('legacy',P.parent/'optical114/scan.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
legacy.ink=ink
import compare as mod
mod.R=legacy.extract()[0]
mod.M=align()
alt=list(triples())
control=[i for i in alt if ok(i)]
save('threshold','scheme n matched triples aligned',[['old123',len(old['R']),3687,5231,len(oldIDs)],['old148',len(mod.R),len(mod.M),len(alt),len(control)],['new148',len(newR),len(newM),len(T),len(paired)]])
mod.R=newR;mod.M=newM
X=data['X'];assert X.shape[1]==132
results=[]
mod.data={k:data[k] for k in data.files}
for name,l,r in [('loops',117,119),('nodes',119,122),('axis',122,126),('height',126,128),('joins',128,132)]:
 x=np.delete(X,np.s_[l:r],axis=1)
 for p in pages:
  mod.data[p+'plain']=cluster(x,R[:,0]!=p,24)[0]
  start=len(cases)
  for target in ['EVA','shape']:evaluate(24,p,'paired',paired,target,'plain')
  for t in cases[start:]:results.append([name,p,t[3],*t[-2:]])
out=[]
for name in sorted(set(t[0] for t in results)):
 for target in ['EVA','shape']:
  a=[r[-2:] for r in results if r[0]==name and r[2]==target]
  out.append([name,target,len(a),*np.mean(a,0).round(5)])
save('ablation','removed target n accuracy bits',out)
