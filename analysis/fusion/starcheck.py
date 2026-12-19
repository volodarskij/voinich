from experiment import *
out=[];events=[]
for book in ('ZL','IT'):
    lines=read('stage29/images/lines_scored.tsv')
    mods=read('recurrence/'+book+'.tsv')
    scores=defaultdict(list)
    for r in mods:scores[r['page']+'.'+r['line']].append(-np.log2(float(r['page_static']) if r['bit']=='1' else 1-float(r['page_static'])))
    for mode in ('row','nearest'):
        R=[r for r in lines if r['book']==book and r['map']==mode]
        for target in ('star','fill'):
            rs=[r for r in R if r[target]!='-']
            groups=defaultdict(list)
            for i,r in enumerate(rs):groups[r['loc'].split('.')[0]].append(i)
            rng=np.random.default_rng(78)
            perm=np.tile(np.arange(len(rs)),(10000,1))
            for ix in groups.values():
                perm[1:,ix]=np.array(ix)[(np.arange(len(ix))+rng.integers(len(ix),size=(9999,1)))%len(ix)]
            y=np.array([int(r[target]) for r in rs])
            for key in ('pf','mid','either'):
                a=np.array([int(r[key]) if key!='either' else max(int(r['pf']),int(r['mid'])) for r in rs])
                bal=.5*((a[perm][:,y==1]).mean(1)+1-a[perm][:,y==0].mean(1))
                out.append([book,mode,target,key,len(y),int(y@a),sum(y),int((1-y)@a),sum(1-y),round(bal[0],5),np.mean(abs(bal-.5)>=abs(bal[0]-.5)-1e-10)])
        for page in sorted(set(r['loc'].split('.')[0] for r in R)):
            pos=[i for i,r in enumerate(R) if r['loc'].split('.')[0]==page and r['star']=='1']
            for j,i in enumerate(pos[1:],1):
                prev=pos[j-1];ss=scores[R[i]['loc']]
                segment=sum([scores[r['loc']] for r in R[prev+1:i+1]],[])
                events.append([book,mode,page,int(R[i]['row']),R[prev]['fill']+R[i]['fill'],i-prev,len(ss),sum(ss),len(segment),np.mean(segment)])
save('starcheck','book map target rule n tp positives fp negatives balanced shiftP',out)
save('transitions','book map page row pair gap nLine lossSum nInterval meanLossInterval',events)
for b in ('ZL','IT'):
    for m in ('row','nearest'):
        t=[r for r in events if r[:2]==[b,m]]
        q=next(r for r in t if r[4]=='11')
        print(q,'ranks',[1+sum(r[j]>q[j] for r in t) for j in (5,7,9)])
