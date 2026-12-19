"""Audit the additional, shorter September spelling. Test transfer to the earlier H."""
from ten import *
from spellings import lists
def sources(ed):
    if ed!='H':return data(ed)
    q=data('IT')
    alt={r['locus']:r['text'] for r in read('historical.tsv') if r['source']=='H'}
    d={}
    for block in zodiac(q):
        for a,s in block.items():
            raw=alt[a]
            v=re.sub(r'\[[^]]*\]|@\d+;','?',raw).replace('{','').replace('}','').replace(' ','.')
            v=re.sub('[^a-z.,?]','?',v)
            d[a]=(q[a][0],raw,v)
    return d
def contexts(ed,wrap):
    d=sources(ed);out=[]
    for dd in zodiac(d):
        ent=[]
        for a,s in dd.items():
            u=flat(units(s,True))
            if wrap and d[a][0]=='Cc':
                assert len(u)>10;u+=u[:10]
            for m in re.finditer('[A-Za-z]+',u):
                ent.append((a,m.start()+1,m[0]))
        out.append(ent)
    return out
def fit():
    tar=dict(lists())['m0000']
    known={};maps=[];stats=[]
    for wrap,truth in [(False,264),(True,268)]:
        src=contexts('ZL',wrap)
        D=build(src,tar,'double')
        print('solving',wrap,list(map(len,D)),flush=True)
        keys,n=count_all(D,tar)
        print('tuples',n,'distinct',len(keys),flush=True)
        assert n==truth
        added=0
        for key,sol in keys.items():
            if key in known:continue
            k=keystr(dict(key)); ix=len(known);known[key]=ix
            w=[D[i][sol[i]] for i in range(10)]
            shapes=' '.join(s for a,p,s,t in w)
            pos=' '.join(a+'#'+str(p) for a,p,s,t in w)
            maps.append((ix,int(wrap),k,shapes,pos))
            added+=1
        stats.append((int(wrap),n,len(keys),added))
        assert set(known)==set(keys)
    write('extra_maps.tsv','table needs_wrap key shapes places',maps)
    write('extra_tables.tsv','wrap tuples distinct new',stats)
def replay():
    D={(ed,wrap):contexts(ed,wrap) for ed in ['ZL','IT','H'] for wrap in [0,1]}
    sets=[('m0100','IT',read('ten_maps.tsv')),('m0000','ZL',read('extra_maps.tsv'))]
    summary=[];scores=[];selected=[];invars=[]
    for label,home,records in sets:
        ts=dict(lists())[label]
        keys=[dict(p.split('=') for p in r['key'].split()) for r in records]
        vals={c:set(k.get(c,'?') for k in keys) for c in set().union(*keys)}
        for c,q in sorted(vals.items()):invars.append((label,home,c,' '.join(sorted(q))))
        for ed,wrap in D:
            good=Counter();page=Counter()
            for j,key in enumerate(keys):
                hits=Counter();bad=Counter()
                for i,side in enumerate(D[ed,wrap]):
                    for a,p,s in side:
                        for start in range(len(s)):
                            w=''
                            for b in range(start,min(len(s),start+max(map(len,ts)))):
                                w+=key.get(s[b],'?')
                                if '?' in w or len(w)>max(map(len,ts)):break
                                if w not in ts:continue
                                pg=a.split('.')[0]
                                if w==ts[i]:hits[pg]+=1
                                else:bad[pg,w]+=1
                                if j==0 or (w==ts[i] and ed==home and not wrap):selected.append((label,j,ed,wrap,a,p+start,s[start:b+1],w,ts[i],int(w==ts[i])))
                n=len(set(SIG[k] for k in hits))
                scores.append((label,j,ed,wrap,n,len(hits),sum(hits.values()),len(bad),sum(bad.values()),' '.join(sorted(hits))))
                good[n]+=1;page[len(hits)]+=1
            summary.append((label,home,ed,wrap,len(keys),min(good),max(good),good[10],min(page),max(page),page[12]))
    write('extra_replay.tsv','variant table ed wrap signs panels right_sites wrong_panel_names wrong_sites places',scores)
    write('extra_examples.tsv','variant table ed wrap locus pos units output expected right',selected)
    write('extra_summary.tsv','variant fit test wrap keys min_signs max_signs ten min_panels max_panels twelve',summary)
    write('extra_symbols.tsv','variant fit symbol values',invars)
if __name__=='__main__':fit();replay()
