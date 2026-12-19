"""Independent of selected word boundaries. Count and measure yqo as three glyphs."""
from collections import defaultdict, Counter
from itertools import groupby
from statistics import median
from qgap import META, events, runs
from qink import word_map, load_source, space, NAMES
from loci import BASE, table, folio
from joins import pieces


def spans(pg,blocks,mapped):
    # Reconstruct each retained ZL segment, irrespective of inter-word separators.
    for obj in blocks:
        seq=[]
        for j,s in enumerate(obj.words,obj.offset):
            uid=obj.name+'.w'+str(j)
            word,gs=mapped.get(uid,(None,[]))
            if word!=s:
                seq.extend((uid,h,c,None) for h,c in enumerate(s,1))
            else:
                seq.extend((uid,h,c,b) for h,(c,b) in enumerate(gs,1))
        assert ''.join(z[2] for z in seq)==obj.s
        for i in range(1,len(seq)-1):
            if seq[i][2]!='q' or seq[i+1][2]!='o':continue
            u,v,w=seq[i-1:i+2]
            yield u,v,w


def geometry(events,mapped):
    for t in events:
        previous=t.name+'.w'+str(t.start)
        if t.id not in mapped or previous not in mapped:continue
        if mapped[t.id][0]!=t.current or mapped[previous][0]!=t.prev:continue
        last,a=mapped[previous][1][-1]
        q=mapped[t.id][1][0][1] if t.y else None
        o=mapped[t.id][1][t.y][1]
        if not (a and o and (not t.y or q)):continue
        span=o[0]-a[2]
        gap=q[0]-a[2] if t.y else span
        extra=o[0]-q[0] if t.y else 0
        assert span==gap+extra
        yield (t.pg,t.bifolio,t.id,last,t.prev,t.stem,t.y,span,gap,extra)


def scan():
    counts=Counter()
    agreed=defaultdict(list)
    for t in events('ZL','Q',0,'both'):
        if len(t.stem)>=4 and t.edge=='in':agreed[t.pg].append(t)
    rows=[];width=[];sources=[]
    for pg,bs in groupby(pieces('ZL','raw'),key=lambda a:a.pg):
        mp=word_map(folio(pg))
        width.extend(geometry(agreed[pg],mp))
        im=None
        for u,v,w in spans(pg,bs,mp):
            relation='between' if u[0]!=v[0] else 'inside'
            other=int(v[0]!=w[0])
            group='y' if u[2]=='y' else 'other'
            a,b,c=u[3],v[3],w[3]
            counts[group,relation,other,'all']+=1
            if not (a and b and c):continue
            counts[group,relation,other,'T1']+=1
            if im is None:
                im,gray,index=load_source(pg)
                sources.append(index)
            left=space(im,gray,a,b);right=space(im,gray,b,c)
            valid=int(bool(left and right))
            if valid:counts[group,relation,other,'measured']+=1
            rows.append([pg,META[pg]['bifolio'],u[0],u[1],u[2],v[0],v[1],w[0],relation,other,
                    valid,b[0]-a[2],c[0]-b[2],*(left[1:] if valid else ('',)*3),*(right[1:] if valid else ('',)*3)])
    table('junctions.tsv','page bifolio left id_left letter target id_q right side separates_qo pixel box1 box2 low1 mid1 high1 low2 mid2 high2',rows)
    table('junction_count.tsv','left side separates_qo total T1 measured',
      [(g,r,o,*(counts[g,r,o,j] for j in ('all','T1','measured'))) for g,r,o in sorted(set(k[:3] for k in counts))])
    table('junction_width.tsv','page bifolio id last previous stem q span gap extra',width)
    table('junction_sources.tsv','page path oid width height background sha256 url',sources)
    assert sum(1 for x in rows if x[4]=='y')==sum(t for (l,r,o,k),t in counts.items() if l=='y' and k=='T1')
    return rows,width


def displacements(width,scope,filter_name):
    z=defaultdict(list)
    exact=filter_name.startswith('exact')
    usey=filter_name.endswith('_y')
    for pg,b,tag,last,prev,stem,q,span,gap,extra in width:
        if usey and last!='y':continue
        z[pg,b,prev if exact else last,stem].append((q,span,gap,extra))
    for (pg,b,left,stem),vs in z.items():
        v0=[v for v in vs if not v[0]];v1=[v for v in vs if v[0]]
        if not v0 or not v1:continue
        def med(items,j):return median(v[j] for v in items)
        span_change=med(v1,1)-med(v0,1)
        gap_change=med(v1,2)-med(v0,2)
        yield (scope,filter_name,pg,b,left,stem,len(v0),len(v1),med(v0,1),med(v1,1),med(v1,3),span_change,gap_change)


def votes(v):return (sum(a>0 for a in v),sum(a==0 for a in v),sum(a<0 for a in v))


def results(rows,width):
    result=[];compare=[];groups=[]
    for scope in ('no77','all','noM'):
        def accept(r):
            return not ((scope=='no77' and r[0] in ('f77r','f77v')) or (scope=='noM' and META[r[0]]['quire']=='M'))
        for mode in ('y','other','y_inside'):
            for metric,i,j in [('box',11,12),('low',13,16),('mid',14,17),('high',15,18)]:
                take=[r for r in rows if (r[4]=='y')==(mode!='other') and accept(r)
                      and (mode!='y_inside' or r[8]=='inside') and (metric=='box' or r[10])]
                if not take:continue
                dist=[r[i]-r[j] for r in take]
                bi=defaultdict(list)
                for r in take:bi[r[1]].append(r[i]-r[j])
                result.append((scope,mode,metric,len(take),median(r[i] for r in take),
                          median(r[j] for r in take),sum(r[j]<=0 for r in take),
                          *votes(dist),*votes([median(v) for v in bi.values()])))
        for key in ('last','last_y','exact','exact_y'):
            d=list(displacements([r for r in width if accept(r)],scope,key))
            if not d:continue
            groups.extend(d)
            bi=defaultdict(list)
            for r in d:bi[r[3]].append(r[-2])
            compare.append((scope,key,len(d),sum(r[6]+r[7] for r in d),
                 *(median(r[i] for r in d) for i in range(8,13)),*votes([r[11] for r in d]),
                 *votes([median(v) for v in bi.values()])))
    table('junction_test.tsv','scope left metric n before_q after_q closed left_longer ties right_longer bif_left bif_tie bif_right',result)
    table('junction_pairs.tsv','scope matching page bifolio left stem n_o n_qo median_o median_qo extra change_span change_gap',groups)
    table('junction_change.tsv','scope matching strata positions median_o median_qo extra change_span change_gap positive ties negative bif_positive bif_tie bif_negative',compare)


if __name__=='__main__':results(*scan())
