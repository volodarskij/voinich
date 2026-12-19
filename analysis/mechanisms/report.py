from sim import *
def read(n):
 d=defaultdict(list)
 for r in csv.DictReader(open(P/(n+'.tsv')),delimiter='\t'):d[r['model']].append([float(r[f]) for f in fields])
 return {k:np.array(v) for k,v in d.items()}
s=read('runs')|read('extra');obs=np.array(evaluate(target))
save('summary','model '+' '.join(fields),[['f113_114',*obs]]+[[k,*v.mean(0)] for k,v in s.items()])
save('intervals','model metric real low median high',([k,f,obs[j],*np.quantile(v[:,j],[.025,.5,.975])] for k,v in s.items() for j,f in enumerate(fields)))
def compare(which,tag,idx):
 train=np.stack([s[m][:60,idx] for m in which])
 test=np.stack([s[m][60:,idx] for m in which])
 center=train.mean(1);scale=train.std((0,1))
 def dist(x):return np.sqrt(np.mean(((x[...,None,:]-center)/scale)**2,axis=-1))
 predictions=dist(test).argmin(-1)
 confusion=np.array([np.bincount(g,minlength=len(which)) for g in predictions])
 save('confusion_'+tag,'source '+' '.join(which),([name,*c] for name,c in zip(which,confusion)))
 print(tag,confusion.trace(),confusion.sum())
 results=[]
 for i,model in enumerate(which):
  selfd=dist(test[i])[:,i];d=dist(obs[idx])[i]
  results.append([model,d,np.median(selfd),selfd.max(),sum(selfd>=d),sum(predictions[i]==i)])
 save('distance_'+tag,'model distance controlMedian controlMax nFarther correct',sorted(results,key=lambda r:r[1]))
compare(models,'all',slice(None));compare(models,'noLength',slice(1,None));compare(models[:-1],'five',slice(None));compare(list(s),'extra',slice(None))
ms=read('matched')
ref=np.stack([s[m][:60] for m in models]).std((0,1))
save('matchedSummary','model distance '+' '.join(fields),([m,np.linalg.norm((v.mean(0)-obs)/ref)/np.sqrt(len(fields)),*v.mean(0)] for m,v in ms.items()))
save('matchedIntervals','model metric real low median high',([k,f,obs[j],*np.quantile(v[:,j],[.025,.5,.975])] for k,v in ms.items() for j,f in enumerate(fields)))
