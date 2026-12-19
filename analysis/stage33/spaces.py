from margins import *
from PIL import Image
T=B/'glyph'
def source():
    P=defaultdict(dict)
    for a in read():
        if a.kind[0]=='P':P[a.p][a.name]=a
    rows=[]
    for p,D in P.items():
        doc=fol(p)
        if not doc:continue
        G=defaultdict(list)
        for k,g,box,qual,*_ in doc['glyphs']:G[k].append((g,box,qual))
        for i,w in enumerate(doc['words']):
            lid,j=w[0].rsplit('.w',1);j=int(j)-1
            r=D.get(lid)
            if r is None or j>=len(r.words) or w[3]!=r.words[j]:continue
            for z,(x,a,k) in enumerate(G[i]):
                if x not in ('r','o') or not a:continue
                if z+1<len(G[i]):(y,b,l),ct=G[i][z+1],'inside'
                else:
                    if not G[i+1] or j>=len(r.cuts) or r.cuts[j] not in '.,' or doc['words'][i+1][3]!=r.words[j+1] or not doc['words'][i+1][0].startswith(lid+'.'):continue
                    (y,b,l),ct=G[i+1][0],r.cuts[j]
                if not b or (x,y) not in [('r','sh'),('o','d')] or {k,l}-{'T1','T1U'}:continue
                rows.append(dict(word=w[0],q=r.q,hand=r.hand,pair=x+y,ref=ct,tier='T1' if k==l=='T1' else 'U',distance=b[0]-a[2]))
    write(T/'gaps.tsv',rows)
    return rows
if __name__=='__main__':
    rows=source()
    print([a for a in rows if a['word'] in ('f104r.28.w4','f114v.21.w6')])
    for key in ['rsh','od']:
        for tier in [0,1]:
            for q in ['T',None]:
                for ref in ['inside',',','.']:
                    D=[a['distance'] for a in rows if a['pair']==key and (not tier or a['tier']=='T1') and (not q or q==a['q']) and a['ref']==ref and a['word'] not in ('f104r.28.w4','f114v.21.w6')]
                    print(key,tier,q,ref,len(D),np.percentile(D,[5,10,50,90,95]).round(2).tolist() if D else '-')
    # Body band maximum blank run, hand-set local windows for the 4 inspection pairs
    for p,a,b,y,h in [('f116v',285,360,189,25),('f104r',401,472,100,25),('f66r',206,266,98,25),('f114v',410,461,91,25)]:
        I=np.array(Image.open(T/(p+'.jpg')).convert('L'),dtype=float)[y:y+h,a:b]
        fre=[]
        for thr in [.3,.4,.5,.6]:
            dark,bg=np.percentile(I,[2,60])
            ink=(I<bg-thr*(bg-dark)).sum(0)>=3
            seq=''.join('x' if i else '.' for i in ink)
            m=max(re.finditer('(?<=x)\\.+(?=x)',seq),key=lambda j:len(j[0]),default=None)
            fre.append((a+m.start(),a+m.end(),len(m[0])) if m else None)
        print(p,fre)
