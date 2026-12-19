from pathlib import Path
import numpy as np,csv,zipfile,json
P=Path(__file__).resolve().parent
focus=['f113r','f113v','f114r','f114v']
def save(name,h,vals):
 with open(P/(name+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(vals)
if __name__=='__main__':
 z=zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip')
 meta=[];X=[];C=[];names=[];Q=[];words=[];I=[]
 for path in sorted((P/'cache').glob('*.npz')):
  p=path.stem;f=json.loads(z.read('data/v1/folio/'+p+'.json'))
  with np.load(path) as a:
   i=a['ids'];m=len(i);q=f['quire']
   meta.append([p,q,f['image'],f['service'],len(a['C']),m])
   if not m:continue
   X.append(np.hstack((a['X'][i-1],a['X'][i+1])))
   C.append(a['C'][i[:,None]+[-1,0,1]]);names.extend([p]*m);Q.extend([q]*m)
   words.extend(a['word'][i]);I.extend(a['raw'][i])
 save('sources','page quire image source matched triples',meta)
 X=np.vstack(X);C=np.vstack(C);pages=np.array(names);test=np.isin(pages,focus)
 old=list(csv.DictReader(open(P.parent/'optical5/predictions.tsv'),delimiter='\t'))
 ref=[r for r in old if r['k']=='48' and r['subset']=='paired' and r['target']==r['context']=='EVA']
 oldR=np.load(P.parent/'optical5/optical.npz')['R'][:,0]
 assert [(r['page'],r['actual'],int(r['id'])-np.where(oldR==r['page'])[0][0]) for r in ref]==list(zip(pages[test],C[test,1],np.array(I)[test]))
 print(X.shape,np.unique(C[:,1],return_counts=True),len(set(pages)),sum(test),sum(np.array(Q)=='T'))
 np.savez_compressed(P/'corpus.npz',X=X,C=C,pages=pages,Q=Q,words=words,I=I,test=test)
