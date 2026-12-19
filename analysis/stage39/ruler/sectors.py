from stats import *
from bisect import bisect_right
from statistics import median
import csv
starts=[(1,174,1360),(2,314,869),(3,775,478),(4,1264,420),(5,1814,594),(6,2101,993),(7,2172,1396),(8,1940,2034),(9,1547,2325),(10,1035,2393),(11,527,2188),(12,224,1757)]
boundaries=sorted((angle(x+2500,y+100),s) for s,x,y in starts)
print('boundaries',boundaries)
def sector(a):return boundaries[bisect_right([v for v,s in boundaries],a)-1][1]
spans={}
for row in detailed:
    i,X,Y,a,h,n,ran,event,gap,dist,*rest=row
    b=detailed[i%46][3]; centre=(a+(b-a)%360/2)%360
    spans[i]=(i,sector(a),sector(centre) if i!=36 else None,n,dist,h,ran)
with open('sectors.tsv','w') as f:
    o=csv.writer(f,delimiter='\t',lineterminator='\n');o.writerow('sector angle_start angle_end x_start_full y_start_full ids counts ticks_or_loops'.split())
    for s,x,y in starts:
        ids=[i for i in spans if spans[i][1]==s]
        ids.sort(key=lambda i:(detailed[i-1][3]-angle(x+2500,y+100))%360)
        marks=[f'T{i:02}' for i in picks if spans[i][2]==s]
        o.writerow([s,round(angle(x+2500,y+100),1),round(angle(starts[s%12][1]+2500,starts[s%12][2]+100),1),x+2500,y+100,','.join(map(str,ids)),','.join(str(spans[i][3])+('?' if '-' in spans[i][6] else '') for i in ids),','.join(marks)])
def evaluate(include,feature):
    rs=[]
    for i,s,t,n,d,h,ran in spans.values():
        prev=spans[46 if i==1 else i-1]
        if n not in [3,4] or ('-' in ran and not include) or not d or not prev[4]: continue
        x={'before':prev[4],'after':d,'both':(prev[4]+d)/2}[feature]
        rs.append((i,s,n,x,h,prev[3]))
    prediction_results=[]
    for i,s,n,x,h,p in rs:
        train=[r for r in rs if r[1]!=s]
        mid=mean(mean(r[3] for r in train if r[2]==k) for k in [3,4])
        pred=(4 if x>=mid else 3, 4 if h=='U' else 3, 3, 4, 4 if p>=4 else 3)
        prediction_results.append([int(k==n) for k in pred])
    print('incl uncertain?',include,feature,len(rs),'hits distance/hemisphere/always3/always4/previous',list(map(sum,zip(*prediction_results))),'median interval by class',[median(r[3] for r in rs if r[2]==k) for k in [3,4]])
for inc in [False,True]:
    for feat in ['before','after','both']:evaluate(inc,feat)
