"""Position and spelling checks. See LAYOUT_PLAN.md. Uses only Python's standard library."""
from extract import readtab,write,Path,sha256,sys,Counter,re,defaultdict
from statistics import mean
from itertools import groupby

ALT=re.compile(r'\[([^\[\]]*)\]')
SEP=re.compile(r'([.,~|])')
BRIDGE=re.compile(r'c[fpkt]h')
COMBO=re.compile(r'c[fpkt]h|[cs]h')
SEQ='pe fe ke te'.split()
ORDER='top start end before after middle'.split()

def plain(t,alt=0,merge=False,bench=False):
    """Conservative defaults. Keep single unknowns distinct so adjacency is not invented."""
    t=ALT.sub(lambda m:m[1].split(':')[alt] if alt is not None else '?',t)
    t=re.sub(r'@\d+;','?',t)
    t=t.translate(str.maketrans('','','{}\''))
    if merge:t=t.replace(',','')
    if not bench:t=BRIDGE.sub('_',t)
    return t

def parse(path,panels):
    data={}
    active=None
    for v in path.read_text().splitlines():
        if not v.startswith('<f') or ',' not in v.split('>')[0]:continue
        m=re.fullmatch(r'<(f\w+)\.([^,]+),(.)(\w\w)>\s*(.*)',v)
        assert m,v
        name,seq,loc,tag,t=m.groups()
        if loc=='!':continue
        locus=name+'.'+seq
        assert locus not in data
        start='<%>' in t;stop='<$>' in t
        p=panels[name];hand=p['hand']
        if name=='f115r':hand='2' if int(seq)<13 else '3'
        if start:
            assert tag[0]=='P' and not active
            active=locus
        para=active if tag[0]=='P' else ''
        if para:assert name==para.split('.')[0]
        if stop:
            assert para
            active=None
        b=re.sub(r'<[!@][^>]*>', '',t)
        b=b.replace('<%>','').replace('<$>','').replace('<->','|').replace('<~>','~')
        assert not re.search(r'[ <>\[\]]',ALT.sub('?',b)),v
        assert all(not re.search(r'[.,|~]',alt) for alt in ALT.findall(b))
        seg=SEP.split(b)
        assert len(seg)%2 and all(seg),v
        normal=tag in ('P0','P1') and bool(para)
        x=plain(b)
        bits=SEP.split(x)[::2]
        yes=lambda text:int(bool(re.search('[pf]',text)))
        data[locus]=dict(locus=locus,panel=name,sheet=p['sheet'],hand=hand,theme=p['theme'],tag=tag,locator=loc,
            para=para or '',start=int(start),end=int(stop),normal=int(normal),
            gaps=b.count('|'),gaps_shift=b.count('~'),faint=b.count(','),tokens=len(bits),
            has_pf=yes(x),pf_after_first=yes(' '.join(bits[1:])),g_start=int(x[0] in 'ktpf'),pf_start=int(x[0] in 'pf'),
            **{s:x.count(s) for s in SEQ},_src=b,_segs=seg)
    assert not active
    return data

def hit(data):
    return [r for r in data.values() if r['normal']]

def freq(ver,name,subgroup,scope,data):
    if not data:return []
    D={d['locus']:d for d in data}
    pairs=defaultdict(list)
    for r in data:pairs[r['para']].append(r)
    p=[(v[0],v[1]) for v in pairs.values() if len(v)>1 and v[0]['start']]
    out=[]
    for group,select in [('top',[r for r in data if r['start']]),('rest',[r for r in data if not r['start']]),
                         ('first',[a for a,b in p]),('second',[b for a,b in p])]:
        if not select:continue
        out.append(dict(src=ver,variant=name,hand=subgroup,scope=scope,position=group,n=len(select),
             pages=len({r['panel'] for r in select}),sheets=len({r['sheet'] for r in select}),
             **{k:sum(r[k] for r in select) for k in ('tokens','has_pf','pf_after_first','g_start','pf_start')},
             has_pair_A_only=sum(a['has_pf']>b['has_pf'] for a,b in p) if group=='first' else '',
             has_pair_B_only=sum(a['has_pf']<b['has_pf'] for a,b in p) if group=='first' else ''))
    return out

def lengthclasses(ver,data,exact):
    points=[]
    for d in hit(data):
        if d['hand']!='1' or d['theme']!='растения':continue
        ss=d['_segs'];n=(len(ss)+1)//2
        for i,t in enumerate(ss[::2]):
            if i==n-1 and d['end']:continue
            before=ss[2*i-1] if i>0 else ''
            after=ss[2*i+1] if i<n-1 else ''
            if ',' in (before,after) or re.search(r'[\[?@]',t):continue
            kind=[k for k,yes in zip(ORDER,[d['start'],i==0,i==n-1,after in ['|','~'],before in ['|','~']]) if yes]
            if len(kind)>1:continue
            norm=plain(t,bench=True)
            assert norm.isalpha() and norm.islower(),t
            points.append(dict(src=ver,panel=d['panel'],sheet=d['sheet'],locus=d['locus'],ordinal=i+1,
                group=kind[0] if kind else 'middle',letters=len(norm),blocks=len(COMBO.sub('_',norm)),match=int(d['locus'] in exact)))
    return points

def rd(s):
    return round(s,5)
def lengthstats(ver,points):
    stats=[];blocks=[];positions=[]
    for sample,p in [('all',points),('matched',[d for d in points if d['match']])]:
        groups=defaultdict(list)
        for d in p:groups[d['group']].append(d)
        for unit in ['letters','blocks']:
            scores={}
            for group,v in groups.items():
                x=defaultdict(list)
                for d in v:x[d['locus']].append(d[unit])
                scores[group]={k:mean(y) for k,y in x.items()}
            for group in ORDER:
                v=groups[group]
                if not v:continue
                overall=mean(d[unit] for d in v);middle=mean(d[unit] for d in groups['middle'])
                delta={l:scores[group][l]-scores['middle'][l] for l in scores[group] if l in scores['middle']}
                stats.append(dict(src=ver,sample=sample,unit=unit,group=group,tokens=len(v),pages=len({d['panel'] for d in v}),
                    lines=len({d['locus'] for d in v}),mean=rd(overall),middle_mean=rd(middle),relative_pct=rd(100*(overall/middle-1)),
                    lines_compared=len(delta),mean_line_delta=rd(mean(delta.values())) if delta else ''))
                if group=='middle':continue
                for level in ['panel','sheet']:
                    dd=defaultdict(list)
                    ids={d['locus']:d[level] for d in v}
                    for k,u in delta.items():dd[ids[k]].append(u)
                    avgs=[mean(aa) for aa in dd.values()]
                    if not avgs:continue
                    blocks.append(dict(src=ver,sample=sample,unit=unit,group=group,level=level,n=len(avgs),
                        positive=sum(a>1e-10 for a in avgs),negative=sum(a< -1e-10 for a in avgs),
                        zero=sum(abs(a)<=1e-10 for a in avgs),mean_delta=rd(mean(avgs))))
                    for item,vals in dd.items():positions.append(dict(src=ver,sample=sample,unit=unit,group=group,
                        level=level,id=item,n_lines=len(vals),mean_delta=rd(mean(vals))))
    return stats,blocks,positions

def run(base):
    shas={r['filename']:r['sha256'] for r in readtab("inputs.tsv")}
    corp={};pages={r['panel']:r for r in readtab("panels.tsv")}
    for label,filename in [('ZL','ZL3b-n.txt'),('IT','IT2a-n.txt')]:
        assert sha256((base/filename).read_bytes()).hexdigest()==shas[filename]
        corp[label]=parse(base/filename,pages)
    A,B=corp.values()
    both=[(k,A[k],B[k]) for k in A if k in B and A[k]['normal'] and B[k]['normal']]
    aligned={k for k,a,b in both if a['start']==b['start'] and a['end']==b['end']}
    exact={k for k,a,b in both if k in aligned and a['_src']==b['_src']}
    print('shared positional IDs / same boundaries / exact',len(both),len(aligned),len(exact))
    info=[];all_lines=[];summaries=[];pairs=[];lights=[];scores=[];blocks=[];positions=[]
    shared=defaultdict(set)
    for key,data in corp.items():
        lines=list(data.values())
        print(key,len(lines),'normal',len(hit(data)),'top',sum(d['start'] for d in hit(data)))
        P=[d for d in lines if d['tag'][0]=='P']
        p0=hit(data)
        for group,subset in [('any',lines),('P',P),('normal',p0),*[(tag,[d for d in lines if d['tag']==tag]) for tag in sorted(set(d['tag'] for d in lines))]]:
            summaries.append(dict(src=key,tag=group,n=len(subset),pages=len({d['panel'] for d in subset}),
                sheets=len({d['sheet'] for d in subset}),marked=sum(bool(d['para']) for d in subset),
                starts=sum(d['start'] for d in subset),ends=sum(d['end'] for d in subset),
                interrupted=sum((d['gaps']+d['gaps_shift'])>0 for d in subset),gaps=sum(d['gaps'] for d in subset),
                shifted=sum(d['gaps_shift'] for d in subset),weak=sum(d['faint'] for d in subset),
                tokens=sum(d['tokens'] for d in subset)))
        for d in lines:
            all_lines.append(dict(src=key,**{k:v for k,v in d.items() if not k.startswith('_')},same_bounds=int(d['locus'] in aligned),exact=int(d['locus'] in exact)))
        for variant,alt,merge,bench in [('first',0,False,False),('last',-1,False,False),('mask',None,False,False),('join',0,True,False),('raw',0,False,True)]:
            if key=='IT' and variant in ['last','mask']:continue
            rows=[];bytype=defaultdict(Counter)
            for d in lines:
                t=plain(d['_src'],alt,merge,bench)
                for sc in ('any',d['tag'][0]):
                    bytype[sc].update({s:t.count(s) for s in SEQ})
                    for s in ['pe','fe']:
                        if s in t:shared[key,variant,sc,s].add(d['locus'])
                if d['normal']:
                    words=SEP.split(t)[::2]
                    rows.append(dict(d,has_pf=int(bool(re.search('[pf]',t))),pf_after_first=int(bool(re.search('[pf]',' '.join(words[1:])))),
                        g_start=int(t[0] in 'ktpf'),pf_start=int(t[0] in 'pf'),tokens=len(words)))
            for sc,c in bytype.items():
                pairs.append(dict(src=key,variant=variant,scope=sc,**c,
                  **{s+'_loci':' '.join(sorted(shared[key,variant,sc,s])) for s in ['pe','fe']}))
            for scope,v in [('all',rows),('aligned',[r for r in rows if r['locus'] in aligned])]:
                info.extend(freq(key,variant,'all',scope,v))
                if variant=='first':
                    for hd in '12345':info.extend(freq(key,variant,hd,scope,[d for d in v if d['hand']==hd]))
        pts=lengthclasses(key,data,exact);lights.extend(pts)
        s,b,p=lengthstats(key,pts);scores.extend(s);blocks.extend(b);positions.extend(p)
    rare=set().union(*(s for k,s in shared.items() if k[2]=='any'))
    assert rare=={r['locus'] for r in readtab('rare_notes.tsv')},rare
    for name,value in [('layout',all_lines),('layout_totals',summaries),('layout_positions',info),('layout_pairs',pairs),
                       ('length_cells',lights),('length_scores',scores),('length_blocks',blocks),('length_local',positions)]:
        write(name+'.tsv',value)
if __name__=="__main__":run(Path(sys.argv[1]))
