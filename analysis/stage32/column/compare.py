from get import *
sys.path.insert(0,str(S.parent/'anchor'))
from shapes import ink,chamfer,Image,ImageFilter,np,itertools
from measure import load,csv
def compare():
 cards=load(S/'key.tsv')
 ids={a['card']:int(a['locus']) for a in cards}
 gold={1:[37],2:[42],3:[38],4:[25,39,47],5:[21,27,34,49],6:[17,22,33,41,46]}
 for j in (1,2):
  print('reader',j)
  with open(S/f'reader{j}.tsv') as f:
   reader=list(csv.reader(f,delimiter='\t'))
  assert len(reader)==6
  for q,a,b,c,conf in sorted(reader):
   chosen=[ids[k] for k in [a,b,c]]
   print(q,'slot',ids[q+'_1'],'choices',chosen,'confidence',conf,'first expected',chosen[0] in gold[int(q[1])])
 pics={k:np.asarray(Image.open(S/'blind'/(k+'.jpg')).convert('L').filter(ImageFilter.GaussianBlur(1.3)),dtype=float) for k in ids}
 rows=[];wins={q:[] for q in gold}
 for radius,thr in itertools.product((30,31,32),(.25,.35,.45,.55,.65)):
  m={k:ink(v,thr,radius) for k,v in pics.items()}
  for q in gold:
   scores=[]
   for k in m:
    if k[0]!='C':continue
    values=[chamfer(m[k],m[f'Q{q}_{j}']) for j in range(1,5)]
    scores.append((sum(values)/4,ids[k],values))
   scores.sort()
   for rank,(s,col,vs) in enumerate(scores,1):
    rows.append(dict(slot=ids[f'Q{q}_1'],rad=radius,threshold=thr,column=col,rank=rank,ave=round(s,6),**{f'part{j}':round(z,6) for j,z in enumerate(vs,1)}))
   winners=[i for i,(_,c,_) in enumerate(scores,1) if c in gold[q]]
   wins[q].append(min(winners))
   if radius==31 and thr==.45:
    print('Q'+str(q),'slot',ids[f'Q{q}_1'],'target ranks',winners,'top5', [(c,round(s,3)) for s,c,v in scores[:5]],'sectors',[min((vs[j],c) for s,c,vs in scores)[1] for j in range(4)])
 write(S/'dist.tsv',rows)
 for q,r in wins.items():print('Q'+str(q),'target first',r.count(1),'range',min(r),max(r))
if __name__=='__main__':compare()
