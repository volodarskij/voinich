from height import *
from collections import Counter
import itertools,math
abc='oeaydiklrtnqshcpfmg'
out=[];preds=[];planes=[];frequencies=[]
for book in ('ZL','IT'):
    lines=[g for g in read('grid16/'+book) if g['page'] in focus]
    rows=[r for r in read('modifiers/'+book) if r['page'] in focus and r['kind']=='D']
    def tokens(p,first):
        return [w for g in lines if g['page']==p and (int(g['line'])<=22)==first for w in g['words'].split() if w!='?']
    def js(x,y):
        a,b=Counter(x),Counter(y);u=sum(a.values());v=sum(b.values())
        return .5*sum(c[k]/n*math.log2(2*c[k]/n/(a[k]/u+b[k]/v)) for c,n in [(a,u),(b,v)] for k in c)
    def score(p,unit):
        a,b=tokens(p,True),tokens(p,False)
        if unit=='glyph':a,b=''.join(a),''.join(b)
        if unit=='bigram':a,b=[[w[i:i+2] for w in t for i in range(len(w)-1)] for t in (a,b)]
        def swap(s,t):
            table=str.maketrans(s+t,t+s)
            return js([w.translate(table) for w in a],b)
        return {(s,t):swap(s,t) for s,t in itertools.combinations(abc,2)}|{('',''):js(a,b)}
    def change(w,mode):
        if mode=='invert':return w[1:] if w.startswith('da') else 'd'+w if w.startswith('a') else w
        if mode=='collapse':return w[1:] if w.startswith('da') else w
        if mode=='split' and len(w)>5 and w.endswith('daiin'):return w[:-5]+' daiin'
        return w
    for unit in ('glyph','bigram','word'):
        scores={p:score(p,unit) for p in focus}
        top=min(scores['f114r'],key=scores['f114r'].get)
        for p,v in scores.items():
            out.append([book,unit,''.join(top),p,v['',''],v[top],v['','']-v[top]])
            if unit!='glyph':out.append([book,unit,'di',p,v['',''],v['d','i'],v['','']-v['d','i']])
    for p in focus:
        a,b=tokens(p,True),tokens(p,False)
        for mode in ('raw','invert','collapse','split'):
            aa=' '.join(change(w,mode) for w in a).split()
            bb=' '.join(change(w,mode) if mode!='invert' else w for w in b).split()
            out.append([book,'word',mode,p,js(a,b),js(aa,bb),js(a,b)-js(aa,bb)])
        for k in abc:
            u,v=[''.join(t) for t in (a,b)]
            frequencies.append([book,p,k,u.count(k),len(u),v.count(k),len(v),u.count(k)/len(u)-v.count(k)/len(v)])
        for bit in (8,4,2,1):
            t=[[int(c,16)&bit>0 for g in lines if g['page']==p and (int(g['line'])<=22)==side for c in g['hex'] if c!='?'] for side in (True,False)]
            planes.append([book,p,bit,*[round(np.mean(s),5) for s in t]])
    train=[r for r in rows if r['page']=='f114r']
    def decision(s):
        return int(sum(int(r['bit']) for r in s)>len(s)/2)
    for r in rows:
        if r['page']=='f114r':continue
        side=int(r['line'])<=22
        same=[a for a in train if a['base']==r['base']]
        ctx=[a for a in train if a['left'][-1]==r['left'][-1]]
        preds.append([book,r['page'],r['line'],r['word'],r['left'],r['base'],int(r['bit']),decision(train),decision([a for a in train if (int(a['line'])<=22)==side]),decision(same or train),decision(ctx or train)])
save('substitution','book unit rule page JSraw JSrule gain',out)
save('frequency','book page sign upper nUpper lower nLower delta',frequencies)
save('planes','book page bit upper lower',planes)
save('reading','book page line word left base actual constant vertical vocabulary ending',preds)
for book in ('ZL','IT'):
    for p in focus:
        a=np.array([r[6:] for r in preds if r[:2]==[book,p]])
        if len(a):print(book,p,len(a),(a[:,1:]==a[:,:1]).sum(0))
