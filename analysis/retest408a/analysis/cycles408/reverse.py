"""Conditional finite-population checks for y ... or ... on whole pages."""
from core import *
from math import comb
from fractions import Fraction
from itertools import product
letters='[a-z]+'
noted={'f55v.9','f76r.55','f79v.39','f112v.3','f104r.28','f116v.1'}
alternatives={'f116v':['aror sheey','oror sheey'],'f66r':['otcheo daiin','otcheo chty'],'f17r':['oteeeon oiil','oteeeol aim','otaiol oim']}
def prose(ed,over=False):
    for a,(t,raw,s) in data(ed).items():
        if not t.startswith('P'):continue
        if not over and ('<->' in raw or '<~>' in raw):
            s=re.sub(r'\[[^]]*\]|@\d+;','?',raw).replace('{','').replace('}','').replace('<->','.#.').replace('<~>','.#.')
            s=re.sub('[^a-z.,?#]','?',s)
        yield a,s
def matched():
    scores=[];examples=[]
    for ed in FILES:
        blocks=list(prose(ed))
        for pg,words in alternatives.items():
            for pair in words:
                X,Y=pair.split()
                for direct,u,v in [('same',X,Y),('swapped',Y,X)]+([('mirror',Y,X[2:]+X[:2])] if X=='aror' else []):
                    found=[];with_edges=[];same=[]
                    for a,s in blocks:
                        if a.split('.')[0]==pg:continue
                        if u+v not in flat(s):continue
                        ix=[j for j,c in enumerate(s) if c not in '.,']
                        for m in re.finditer('(?='+u+v+')',flat(s)):
                            i=ix[m.start()];j=ix[m.start()+len(u)+len(v)-1]+1
                            left=i==0 or s[i-1]=='.';right=j==len(s) or s[j]=='.'
                            found.append(a)
                            if left and right:with_edges.append(a)
                            if left and right and s[i:j]==u+'.'+v:same.append(a)
                            examples.append((ed,pg,pair,direct,u+v,a,s[max(0,i-15):i]+'['+s[i:j]+']'+s[j:j+15],int(left and right),int(left and right and s[i:j]==u+'.'+v)))
                    scores.append((ed,pg,pair,direct,u+v,len(found),len(with_edges),len(same),' '.join(found)))
    write('other_pairs.tsv','ed pg query order flat any definite_edges exact_groups loci',scores)
    write('other_examples.tsv','ed pg query order flat locus context definite_edges exact_groups',examples)
def terms(ed,over):
    for a,s in prose(ed,over):
        tokens=s.split('.')
        for j in range(len(tokens)-2):
            u,v,w=tokens[j:j+3]
            if not all(re.fullmatch(letters,t) for t in (u,v,w)):continue
            yield a.split('.')[0],a,j+1,u,v,w,' '.join(tokens[j+3:j+5])
def prob(rows,word):
    # Randomly reassign known prefixes to eligible places on each intact page.
    # This is conditional on the fixed list of places, not a resampled book.
    s=[Fraction(1)]
    for pg,N,K,m,C in rows:
        k=C[word];r=[Fraction(comb(k,j)*comb(N-k,m-j),comb(N,m)) for j in range(m+1)]
        out=[Fraction(0)]*(len(s)+m)
        for i,a in enumerate(s):
            for j,b in enumerate(r):out[i+j]+=a*b
        s=out
    assert sum(s)==1
    return s
def randomization():
    totals=[];sub=[];ex=[];code=[];prefix=[]
    for ed,over in product(FILES,[False,True]):
        T=list(terms(ed,over))
        for pg,a,j,u,v,w,c in T:
            if u=='sheey' and v=='or' or v=='or' and w in ('or','ar'):
                ex.append((ed,int(over),pg,a,j,u,v,w,c))
        for cond in ('y','yor','or','any','y_length','yor_length'):
            pop=defaultdict(list);hits=defaultdict(list)
            for pg,a,j,u,v,w,c in T:
                if cond.startswith('y') and not u.endswith('y'):continue
                if 'or' in cond and v!='or':continue
                if 'length' in cond and len(u)!=len('sheey'):continue
                pop[pg].append(u)
                if v=='or' and w in ('or','ar'):hits[pg].append(u)
            R=[]
            for pg,vs in hits.items():
                C=Counter(pop[pg])
                R.append((pg,len(pop[pg]),C['sheey'],len(vs),C))
                sub.append((ed,int(over),cond,pg,len(pop[pg]),C['sheey'],len(vs),vs.count('sheey'),' '.join(vs)))
            obs=Counter(v for vs in hits.values() for v in vs)
            cut=obs['sheey'];p=sum(prob(R,'sheey')[cut:])
            exp=sum(Fraction(k*m,n) for pg,n,k,m,C in R)
            possible=sorted(set().union(*(c for pg,n,k,m,c in R)))
            upper=Fraction(0)
            for word in possible:
                if sum(min(c[word],m) for pg,n,k,m,c in R)<cut:continue
                q=sum(prob(R,word)[cut:]);upper+=q
                prefix.append((ed,int(over),cond,word,cut,float(q)))
            totals.append((ed,int(over),cond,sum(map(len,pop.values())),sum(z.count('sheey') for z in pop.values()),sum(map(len,hits.values())),cut,float(exp),str(p),float(p),len(possible),float(min(1,upper)),sum(1 for pg,n,k,m,c in R if k!=0 and n!=k and n!=m)))
    write('reverse_cond.tsv','ed over_gap pool all_slots all_sheey target_slots sheey expected tail_exact tail prefixes bound_any_prefix variable_pages',totals)
    write('reverse_pages.tsv','ed over_gap pool page slots sheey or_pair found words',sub)
    write('reverse_examples.tsv','ed over_gap page locus start prefix first second following',ex)
    write('reverse_alternatives.tsv','ed over_gap pool word threshold tail',prefix)
def prediction():
    summaries=[];places=[]
    for ed in FILES:
        sides=defaultdict(list)
        for a,s in prose(ed):
            if a in noted:continue
            val=flat(s)
            for m in re.finditer(r'(?=yor([a-z]{2}))',val):
                i=m.start()
                focus=(i>=4 and val[i-4:i]=='shee')
                target=m[1] in ('or','ar')
                sides[a.split('.')[0]].append((int(focus),int(target)))
                if focus or target:
                    places.append((ed,a,i+1,int(focus),int(target),val[max(0,i-9):i]+'['+val[i:i+5]+']'+val[i+5:i+14],s))
        for sample in ['all','same_pages']:
            groups=[r for pg,rs in sides.items() if sample=='all' or any(a for a,b in rs) for r in rs]
            c=Counter(groups)
            summaries.append((ed,sample,len(groups),c[1,0]+c[1,1],c[1,1],c[0,0]+c[0,1],c[0,1],sum(1 for q in sides.values() if any(i for i,j in q)),sum(1 for q in sides.values() if (1,1) in q)))
    write('reverse_prediction.tsv','ed scope yor sheeyor sheeyor_hits other other_hits pages target_pages',summaries)
    write('reverse_check.tsv','ed locus y_index sheeyor followed_or_ar stream text',places)
if __name__=='__main__':matched();randomization();prediction()
