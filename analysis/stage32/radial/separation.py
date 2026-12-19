from measure import *
import csv
rows=[]
C=field()
for T in (12,14,16,18,20,22):
 for M in (30,40,50):
  G,L=run(C,T,M)
  for D in (8,9,10,11,12,13,14):
   Q=interpret(G,L,D)
   edges=sorted([(int(v[:,1].min()),int(v[:,1].max())) for v in Q])
   spans=sorted([((a-u)/16,u/16,a/16) for ((t,u),(a,b)) in zip(edges,edges[1:]+[(edges[0][0]+k,0)])],reverse=True)
   h=spans[0]
   rows.append([T,M,D,*h,*spans[1]])
   if (T,M,D) in [(18,40,9),(18,40,10),(12,30,10)]:print(T,M,D,spans[:3])
print('all settings, largest projected space after 298 to 309',sum(296<z[4]<306 and 302<z[5]<312 for z in rows),'of',len(rows))
with open('projection.tsv','w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow('T M D largest start end runner_up start2 end2'.split());w.writerows(rows)
