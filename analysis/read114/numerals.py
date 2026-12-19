from height import *
obs=[];out=[]
for book in ('ZL','IT'):
    lines=read('grid16/'+book)
    for method in ('row','nearest'):
        starts=read('stage29/images/lines_scored')
        for page in focus:
            w={int(t['line']):t['words'] for t in lines if t['page']==page}
            g=[(int(t['loc'].split('.')[1]),int(t['fill'])) for t in starts if t['book']==book and t['map']==method and t['star']=='1' and t['loc'].startswith(page+'.')]
            for j,(n,fill) in enumerate(g):
                if j==len(g)-1:continue
                end=g[j+1][0]
                seq=' '.join(s for i,s in w.items() if n<=i<end).split()
                found=[(s,len(m[1])) for s in seq if (m:=re.search('da(i*)n$',s)) and '?' not in s]
                if not found:continue
                word,legs=found[0]
                obs.append([book,method,page,n,fill,end-n,word,legs,len(found)])
        t=[r for r in obs if r[:2]==[book,method]]
        for offset in (0,1):
            hit=sum(r[5]==r[7]+offset for r in t)
            expect=sum(np.mean([r[5]==s[7]+offset for s in t if s[2]==r[2]]) for r in t)
            out.append([book,method,offset,len(t),hit,round(expect,3)])
save('number_cases','book map page start fill span word iCount occurrences',obs)
save('numbers','book map offset n hits expected',out)
