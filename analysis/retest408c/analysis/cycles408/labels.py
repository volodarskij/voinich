"""Extend the selected key to all 28 fitted tables. Keep every wrong match."""
from ten import *
def tables():
    allrows=[];hits=[];changes=[];support=[];summary=[];traces=[]
    for source in read('ten_maps.tsv'):
        key={x:y for x,y in (v.split('=') for v in source['key'].split())}
        ix=int(source['num'])
        for ed in ['IT','ZL']:
            d=data(ed);z=zodiac(d)
            notes=targets('notes')
            diagrams=sorted(set(sum(variants('both'),[])))
            true=set();wrong=set();distinct=set();count=Counter()
            for i,dd in enumerate(z):
                for page in PAGES[i].split():
                    block={a:s for a,s in dd.items() if a.split('.')[0]==page}
                    local=Counter()
                    for a,p,s,t,k,c,parts in allhits(key,block,notes+diagrams+targets('months')+['sol','luna']):
                        ok=(t in (notes[i],targets('months')[i],*variants('both')[i]))
                        name='notes' if t in notes else 'diagram' if t in diagrams else 'latin' if t in targets('months') else 'sky'
                        hits.append((ix,ed,page,i,notes[i],name,int(ok),a,p,s,t,k,c,parts))
                        if name=='notes':
                            local[t]+=1
                            if ok:
                                true.add(page);distinct.add(i)
                                count['correct']+=1
                                if k!='part':count['whole']+=1
                            else:
                                wrong.add((page,t));count['wrong']+=1
                        elif ok:count[name]+=1
                    allrows.append((ix,ed,page,notes[i],*(local[t] for t in notes)))
            summary.append((ix,ed,len(key),len(true),len(distinct),count['correct'],count['whole'],len(wrong),count['wrong'],count['diagram'],count['latin'],' '.join(sorted(true))))
            for a in ('f1r.1','f73r.22','f73v.22'):
                text=units(d[a][2],True)
                traces.append((ix,ed,a,text,''.join(c if c in '.,' else key.get(c,'?') for c in text)))
    write('tables_counts.tsv','table ed page expected '+' '.join(targets('notes')),allrows)
    write('tables_hits.tsv','table ed page sign expected list right locus start cipher target level context chunks',hits)
    write('tables_report.tsv','table ed defined correct_pages correct_signs correct_spans whole_correct wrong_labels wrong_spans zodiac latin positions',summary)
    write('tables_examples.tsv','table ed locus units output',traces)
def pipes():
    gc=(ROOT/'data/voyn_101.txt').read_text(encoding='latin-1')
    pairs={int(i):s.strip('=') for i,s in re.findall(r'^<69v.radial_(\d+)>([^\n]+)',gc,re.M)}
    assert len(pairs)==28
    src={ed:source(data(ed),'pipes') for ed in FILES}
    rows=[];scores=[];matches=[]
    keys=defaultdict(list)
    for i,(a,z) in enumerate(src['ZL'],1):
        it=src['IT'][i-1][1]
        rn=(3-i)%28+1
        s=pairs[rn]
        rows.append((i,a,z,it,rn,s))
        for ed,t in [('ZL',z),('IT',it),('GC',flat(s))]:keys[ed,t].append(i)
    for (ed,t),idx in keys.items():
        if len(idx)>1 and '?' not in t:
            for i,j in combinations(idx,2):
                gap=min(j-i,28-j+i)
                matches.append((ed,t,i,j,gap,(j-i)%7))
    for ed in ['ZL','IT','GC','ZL_IT_GC','repeat_11_15','repeat_11_15_24']:
        groups=[v for (k,t),v in keys.items() if k==ed and len(v)>1 and '?' not in t]
        if ed=='ZL_IT_GC':
            groups=[[i,j] for i,j in combinations(range(1,29),2) if all(any(i in v and j in v for (k,t),v in keys.items() if k==e and '?' not in t) for e in ['ZL','IT','GC'])]
        if ed.startswith('repeat'):groups=[list(map(int,ed.split('_')[1:]))]
        for h in ['position','weekday','quarter','cycle4']:
            scores2=[]
            for origin,dr in product(range(28),[-1,1]):
                def position(i):
                    p=(origin+dr*(i-1))%28
                    return {'position':p,'weekday':p%7,'quarter':p//7,'cycle4':p%4}[h]
                diff=sum(len(set(map(position,g)))-1 for g in groups)
                scores2.append(diff)
            scores.append((ed,h,' '.join('/'.join(map(str,g)) for g in groups),len(scores2),scores2.count(0),min(scores2)))
    write('radial.tsv','position locus ZL IT GC_number GC',rows)
    write('repeats.tsv','transcription word first second distance mod7',matches)
    write('calendar.tsv','transcription rule positions alignments consistent min_extra_values',scores)
def rays():
    a=[];dist=[];details=[]
    for ed in FILES:
        matches=[r for r in read('matches.tsv') if r['edition']==ed and r['series']=='rays67']
        src=[(int(x['query'].split('.')[1])-7,SIGNS.index(x['sign'])+1,x['query'],x['target']) for x in matches]
        for (u,v,s,t),(x,y,m,n) in combinations(src,2):
            delta=lambda i,j:min((i-j)%12,(j-i)%12)
            dist.append((ed,s,m,t,n,u,x,v,y,delta(u,x),delta(v,y)))
        for phase,dr in product(range(12),(-1,1)):
            mapped=[1+(phase+dr*(u-1))%12 for u,v,s,t in src]
            a.append((ed,phase,dr,' '.join(map(str,mapped)),sum(y==k for (u,y,s,t),k in zip(src,mapped))))
    write('rays.tsv','ed rotation direction projected n',a)
    write('rays_distance.tsv','ed ray1 ray2 zodiac1 zodiac2 i1 i2 z1 z2 arc_rays arc_zodiac',dist)
if __name__=='__main__':tables();pipes();rays()
