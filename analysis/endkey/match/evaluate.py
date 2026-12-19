"""Measure masked prediction separately from recovery of the plaintext."""
from prepare import *
from math import log2

def write(file,fields,out):
    with (B/file).open('w',encoding='utf-8',newline='') as f:
        csv.writer(f,delimiter='\t',lineterminator='\n').writerows([fields.split(),*out])

def evaluate(folder):
    library=np.loadtxt(folder/'library',dtype=int).reshape(-1,14,5)
    labels=[x.split() for x in (folder/'names').read_text().splitlines()]
    names,ends,ms=open_data()
    truth=np.loadtxt(folder/'truth',dtype=int)
    def plain(i,r,c):
        assert sorted(r)==list(range(14)) and sorted(c)==list(range(5))
        stems=[labels[i][j] for j in r]
        tails=[labels[i][j+14] for j in c]
        return stems,tails,np.array([[p+s for s in tails] for p in stems])
    fits=[];percell=[];keys=[];bycase=defaultdict(list)
    guesses=defaultdict(lambda:{'row':{},'column':{}})
    for samples,file in [('controls','fits1'),('tests','fits2')]:
        obs={a:np.array(vals,dtype=int).reshape(14,5) for a,*vals in (x.split() for x in (folder/samples).read_text().splitlines())}
        for line in (folder/file).read_text().splitlines():
            case,h,id,other,loss,*maps=line.split()
            h,id,other=int(h),int(id),int(other)
            r=list(map(int,maps[:14])); c=list(map(int,maps[14:]))
            table=obs[case]
            start,tail,pred=plain(id,r,c)
            counts=library[id][r,:][:,c]
            ix=(h,slice(None)) if h<14 else (slice(None),h-14)
            axis='row' if h<14 else 'column'
            hidden=(names+ends)[h]
            for j,word in enumerate(pred[ix]):
                cell=(h,j) if h<14 else (j,h-14)
                assert cell not in guesses[case][axis]
                guesses[case][axis][cell]=word
            assert ((r[h] if h<14 else 14+c[h-14])==other)
            vis=table.copy();vis[ix]=0
            ref=counts.copy();ref[ix]=0
            assert np.isclose(((np.sqrt(vis/vis.sum())-np.sqrt(ref/ref.sum()))**2).sum(),float(loss),atol=1.e-10)
            latin=counts[ix]/counts[ix].sum()
            base=vis.sum(axis=0 if h<14 else 1)/vis.sum()
            assert np.all(base>0)
            gain=np.log2(latin/base)
            correct=0;truth_count=0;template=-1
            if samples=='controls':
                target=truth[int(case[5:])]
                true=plain(target[0],target[1:15],target[15:])[2][ix]
                correct=int((pred[ix]==true).sum())
                truth_count=len(true)
                template=int(id==target[0])
            cases=ms.items() if case=='ms' else [(case,table)]
            for sample,tbl in cases:
                actual=tbl[ix]
                n=actual.sum()
                top=int(actual[np.argmax(latin)])
                naive=int(actual[np.argmax(base)])
                bits=float(actual@gain)
                bycase[sample,axis].append((n,top,naive,bits,correct,truth_count,template))
                if case=='ms':
                    fits.append([sample,axis,hidden,n,top,naive,round(bits/n,6),int(np.argmax(latin)==np.argmax(actual)),id])
                    for j,otherpart in enumerate(ends if h<14 else names):
                        w=hidden+otherpart if h<14 else otherpart+hidden
                        percell.append([sample,axis,hidden,w,pred[ix][j],actual[j],round(latin[j],7),round(base[j],7)])
            if case=='ms':
                keys.append([axis,hidden,id,round(float(loss),8),*start,*tail])
    write('folds.tsv','data axis hidden n model_hits marginal_hits bits_gain top_agree template',fits)
    write('readings.tsv','data axis hidden word candidate occurrences model_p marginal_p',percell)
    write('keys.tsv','axis hidden template distance '+' '.join(['start_'+x for x in names]+['end_'+x for x in ends]),keys)
    scores={}
    cases=[]
    for (sample,axis),arr in bycase.items():
        assert len(arr)==(14 if axis=='row' else 5)
        n,a,b,bits,hits,fixed,matched=np.sum(arr,axis=0)
        scores[sample,axis]=bits/n
        cases.append([sample,axis,int(n),int(a),int(b),round(bits/n,7),int(hits),int(fixed),int(matched)])
    write('scores.tsv','sample axis tokens model_hits marginal_hits bits_gain forms_correct forms_tested templates_recovered',cases)
    comparisons=[]
    for case,both in guesses.items():
        rows,cols=both.values()
        assert len(rows)==len(cols)==70 and set(rows)==set(cols)
        same=sorted(k for k in rows if rows[k]==cols[k])
        correct='-'
        if case.startswith(('exact','noisy')):
            key=truth[int(case[5:])]
            true=plain(key[0],key[1:15],key[15:])[2]
            correct=sum(int(rows[k]==true[k]) for k in same)
        if case=='ms':
            print('row/column agreement',len(same),'of 70',[(names[i]+ends[j],str(rows[i,j])) for i,j in same])
        comparisons.append([case,len(same),correct])
    write('agreement.tsv','case same_of_70 same_and_true',comparisons)
    for kind in ('exact','noisy','perm'):
        values=[r[1] for r in comparisons if r[0].startswith(kind)]
        print(kind,'matching readings',sum(values),'of',70*len(values),'range',min(values),max(values),'median',float(np.median(values)))
    for label in ('exact','noisy'):
        for axis in ['row','column']:
            data=np.array([r[2:] for r in cases if r[0].startswith(label) and r[1]==axis])
            print(label,axis,'words %d/%d templates %d/%d median gain %.4f'%(data[:,4].sum(),data[:,5].sum(),data[:,6].sum(),16*(14 if axis=='row' else 5),np.median(data[:,3])))
    for row in cases:
        if row[0] in ms:print(*row[:6])
    for axis in ['row','column']:
        null=np.array([scores['perm'+str(i),axis] for i in range(199)])
        ge=(null>=scores['open56',axis]-1e-10).sum()
        print(axis,'null >=',ge,'of 199, p',(ge+1)/200,'null median',round(float(np.median(null)),5))
    print('different templates',len(set(r[2] for r in keys)),'from 19')
    for j in range(5):
        print('most common',ends[j],Counter(row[j+18] for row in keys).most_common(3))
if __name__=='__main__':evaluate(Path(sys.argv[1]))
