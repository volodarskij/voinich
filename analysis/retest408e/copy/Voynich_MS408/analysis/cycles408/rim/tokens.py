"""Concordance of the seven inscriptions. No guesswork at the matching stage."""
from pairing import *
from core import data,FILES,PAGES,source,SERIES,SIG,SIGNS as ZODIAC
from location import lines
EXTRA=['f67r1','f67v1','f67v2','f68r1','f68r2','f68r3','f68v3','f68v2','f68v1','f69r','f69v']
def spellings(name,d):
    raw=d[name][2]
    if name=='f67r2.28' and raw=='okain.a?':return ['okain.am','okain.ag']
    return [raw]
def main():
    header=[];hits=[];rel=[];xhit=[];parts=[];bridge=[]
    episodes=rows('orientation');assoc={int(z['id']):z for z in episodes}
    for ed in FILES:
        d=data(ed)
        stream={a:flat(tx) for a,(k,raw,tx) in d.items()}
        for i,k in enumerate(heads,1):
            if not k:continue
            name='f67r2.'+str(k)
            code=assoc[i]['mark']
            related=[t for t,r in assoc.items() if r['ruler']==code and t!=i]
            assert len(related)==int(code not in 'SL')
            ways=spellings(name,d)
            for target in ways:
                full=flat(target)
                assert '?' not in full
                visits=Counter()
                for kind,value in [('phrase',full)]+[('word'+str(nn),x) for nn,x in enumerate(target.split('.'),1) if '.' in target]:
                    if len(value)<3:continue
                    for alias,s in stream.items():
                        if alias==name or value not in s:continue
                        pg=alias.split('.')[0]
                        w=d[alias][2]
                        whole=value in w.split('.')
                        zone='f67r2' if pg=='f67r2' else 'near' if pg in EXTRA else 'zodiac' if pg in SIG else 'book'
                        for j in range(len(s)):
                            if not s.startswith(value,j):continue
                            index=[n for n,c in enumerate(w) if c not in '.,']
                            a,b=index[j],index[j+len(value)-1]+1
                            space=(a==0 or w[a-1]=='.') and (b==len(w) or w[b]=='.')
                            context=w[max(0,a-8):a]+'['+w[a:b]+']'+w[b:b+8]
                            visits[kind,zone]+=1
                            visits[kind,'all']+=1
                            if space:visits[kind,'boundary']+=1
                            if s==value:visits[kind,'row']+=1
                            hits.append([ed,i,name,code,target,kind,value,alias,d[alias][0],zone,j+1,int(space),int(s==value),context])
                header.append([ed,i,name,code,d[name][1],target,related[0] if related else '',*[visits['phrase',s] for s in ('all','boundary','row','near','zodiac','f67r2')]])
                for sec in range(1,13):
                    a=[f'f67r2.{n}' for n in lines(sec) if n!=k]
                    record=[stream[q] for q in a]
                    seq=sorted({word for u in a for word in d[u][2].split('.') if len(word)>=2})
                    overlap=sorted(set().union(*(subs(h) for h in record))&subs(full),key=lambda s:(-len(s),s))
                    rel.append([ed,i,code,target,sec,int(sec in related),int(i==sec),sum(full in t for t in record),int(full in seq),
                                len(overlap[0]) if overlap else 0,' '.join(s for s in overlap if len(s)==len(overlap[0]))])
                for j0,goal in enumerate(ZODIAC):
                    j=next(n for n,q in assoc.items() if q['sign']==goal)
                    group=PAGES[j0].split()
                    for cl in ('Cc','Lz'):
                        ids=[u for u in d if u.split('.')[0] in group and d[u][0]==cl]
                        seqs=[stream[a] for a in ids]
                        record=[u for u,w in zip(ids,seqs) if full in w]
                        seg=[u for u in record if full in d[u][2].split('.')]
                        bridge.append([ed,target,i,code,goal,j,int(i==j),int(j in related),cl,len(record),len(seg),' '.join(record)])
                for series in ('rays67','rim','rays68','pipes'):
                    for index,(alias,s) in enumerate(source(d,series),1):
                        if full in s:xhit.append([ed,name,target,series,index,alias,s])
    table('candidate','edition sector locus symbol raw variant mate occurrences bounded complete near zodiac own',header)
    table('concordance','edition sector locus symbol variant kind token target type zone position bounded complete context',hits)
    table('linked','edition sector symbol variant side same_planet same_sector full word largest shared',rel)
    table('transfers','edition variant sector symbol sign side same_sector same_planet class full bounded loci',bridge)
    table('next','edition locus variant series position target token',xhit)
    print('predicted text repeats',sum(z[5] and z[7] for z in rel),'elsewhere',xhit[:6])
if __name__=='__main__':main()
