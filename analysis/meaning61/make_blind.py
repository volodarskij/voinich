"""Generate controls independently of the blind solver. Run from meaning61."""
import json,random,itertools,string
rng=random.Random(610070)
D=sorted(json.load(open('images/features.json')),key=lambda d:d['fold'])
assert [d['fold'] for d in D].count(2)==28
methods=list(itertools.product(['word','suffix','order','rare'],[False,True],[0,1]))
rng.shuffle(methods)
tasks=[];answers=[]
for num,(method,linked,rep) in enumerate(methods,1):
 uid='B%02d'%num
 letters=string.ascii_lowercase
 tr=str.maketrans(letters,''.join(rng.sample(letters,26)))
 def bits():return [rng.randrange(2) for d in D]
 Y=bits();Z=bits()
 posts=[];u,v=rng.sample(['qokam','otaly','dairol','sholam','ykeodal','olkeey','ykair','oteol'],2)
 end=rng.sample(['kam','ral','olr','air','omd','kol','dys','cheo'],2)
 for j,d in enumerate(D):
  a=d['zl'][:];bit=Y[j] if linked else Z[j]
  at=rng.randrange(len(a))
  if method=='word':a.insert(at,[u,v][bit])
  if method=='rare' and rng.random()<.35:a.insert(at,[u,v][bit])
  if method=='suffix':
   for i in rng.sample(range(len(a)),4):a[i]=a[i][:-1]+end[bit]
  if method=='order':a[at:at]=[u,v] if bit else [v,u]
  posts.append(dict(p=d['p'],words=[w.translate(tr) for w in a],y=Y[j] if j<57 else None))
 tasks.append(dict(id=uid,pages=posts))
 answers.append(dict(id=uid,linked=linked,method=method,bits=Y[57:]))
json.dump(answers,open('truth.json','w'))
json.dump(tasks,open('blind/task.json','w'))
