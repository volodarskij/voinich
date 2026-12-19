from lex import *
from iv import FILES
from difflib import SequenceMatcher
def run(ed):
    suffix=['r','l','in','iin'];ref=defaultdict(list);ends=[];out=[]
    for r in read(ed):
        if r.kind!='P0':continue
        for i,w in enumerate(r.words):
            if not i or not w or r.cuts[i-1]!='.' or not r.words[i-1]:continue
            u=r.words[i-1];prev=r.words[i-2] if i>1 and r.cuts[i-2]=='.' else ''
            if i==len(r.words)-1:
                if len(w)>1 and w.endswith('m'):ends.append((r,w,u,prev))
            else:
                for j,s in enumerate(suffix):
                    if len(w)>len(s) and w.endswith(s):ref[r.lang,w[:-len(s)],r.q].append((r.name,u,prev,j))
    print(ed,'targets',len(ends))
    rng=np.random.default_rng(116)
    for s in suffix:
        obs=0;null=np.zeros(19999);rows=set()
        for (lang,stem,q),v in ref.items():
            terms=[(r,w,u,prev) for r,w,u,prev in ends if r.lang==lang and r.q!=q and w[:-1]==stem]
            if not terms:continue
            weights=Counter(u for r,w,u,prev in terms)
            x=np.array([weights[u]for l,u,b,j in v])
            if not x.sum():continue
            z=np.array([suffix[j]==s for l,u,b,j in v])
            obs+=x@z
            if z.any():
                null+=rng.permuted(np.broadcast_to(z,(len(null),len(z))),axis=1)@x
            for l,u,b,j in v:
                if suffix[j]!=s:continue
                for r,w,a,prev in terms:
                    if a==u:
                        rows.add(r.name)
                        out.append(dict(source=r.name,match=l,previous=u,word=w,alternative=stem+s,suffix=s,long=int(bool(b)and b==prev),before=prev,other=b))
        print(s,obs,len(rows),round(null.mean(),2),np.quantile(null,[.025,.975]),(1+sum(null>=obs))/20000)
    write(D/(ed+'_m_repeat.tsv'),out)
    print('long', [r for r in out if r['long']][:6])
    print('alternatives',Counter(x for x in re.findall(r'\[([^\]]{1,15})\]',FILES[ed].read_text())if 'm' in x).most_common(10))
for e in ('ZL','IT'):run(e)
a={r.name:r for r in read('ZL')};b={r.name:r for r in read('IT')}
for d,e in [(a,b),(b,a)]:
    tally=Counter()
    for line,r in d.items():
        if line not in e:continue
        w=r.words[-1];v=e[line].words[-1]
        if len(w)>1 and w.endswith('m'):tally['same' if w==v else v[len(w)-1:] if v.startswith(w[:-1]) else 'other' if v else '?']+=1
    print(tally)
