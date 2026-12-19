"""Crosswalk of P and L in the two readings to earlier visual annotations."""
from pathlib import Path
import csv, sys
from collections import defaultdict, Counter

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.path.insert(0,str(BASE/'sha_meaning'))
from loci import corpus, info, single_labels

def read(path):
    with (BASE/path).open(encoding='utf8') as f:
        return list(csv.DictReader(f, delimiter='\t'))

def save(name,keys,rows):
    with (HERE/name).open('w',encoding='utf8') as f:
        writer=csv.writer(f, delimiter='\t',lineterminator='\n')
        writer.writerow(keys.split())
        writer.writerows(rows)

def indexed(path,field='id'):
    return {r[field]:r for r in read(path)}

def herbs():
    src='stage38/theme/'
    a,b,c=(indexed(src+d+'/labels.tsv') for d in ['observer','second','outside'])
    out={}
    for r in read(src+'scans.tsv')+read(src+'key.tsv'):
        i=r['id']; p=r['p']
        assert p not in out
        assert info(p)['bifolio']==r['sheet']
        out[p]={}
        for f in ('heads','sides','root','red','blue'):
            v=c[i][f] if i in c else (a[i][f] if a[i][f]==b[i][f] else '?')
            if v!='?':out[p][f]=int(v)
    return out

def objects():
    a,b=(indexed('stage30/annot_'+d+'.tsv','locus') for d in ('a','b'))
    out={}
    for k,r in a.items():
        s=b[k]
        if (r['row'],r['kind'])!=(s['row'],s['kind']):continue
        row=dict(kind=r['kind'],certain=all(x['confidence'] in 'HM' for x in (r,s)))
        for f in ('red','green','split'):
            if r[f]==s[f] and r[f] in ('0','1'):row[f]=int(r[f])
        out[k]=row
    return out

def annotate():
    plant=defaultdict(list); near=defaultdict(list)
    for p,r in herbs().items():
        if 'heads' in r:plant[p].append(('heads_none','heads_one','heads_many')[r['heads']])
        for f,tag in [('sides','leaf_levels'),('root','branched_root'),('red','red'),('blue','blue')]:
            if f in r:plant[p].append(tag if r[f] else 'no_'+tag)
    for k,r in objects().items():
        near[k].append(dict(J='jar',R='root_only',L='leaves',M='leaves_root',X='other_item')[r['kind']])
        if not r['certain']:near[k].append('weak_match')
        if r['kind'] in ('R','M') and 'split' in r:near[k].append(('simple_item','branched_item')[r['split']])
        for f in ['red','green']:
            if f in r:near[k].append(('no_' if not r[f] else '')+f+'_item')
    for r in read('stage35/views/pairs.tsv'):
        if r['book']=='ZL' and r['class'] in ('F','T'):near[r['id']].append('figure' if r['class']=='F' else 'pipe_or_object')
    for r in read('sha_meaning/stars_scores.tsv'):
        if r['assigned']!='1':continue
        tags=near[r['address']]
        tags.append('stars')
        if int(r['rays']):tags.append('rays_'+r['rays'])
        if int(r['vessel']):tags.append(('no_tub','tub')[int(r['vessel'])-1])
        if int(r['clothing']):tags.append(('no_garment','garment')[int(r['clothing'])-1])
        if int(r['color']):tags.append(('outline','center_filled','filled')[int(r['color'])-1])
    return plant,near

def count(items):
    return ','.join(f'{k}={v}' for k,v in sorted(Counter(items).items()))

def make():
    strict={k for p,k,t,w in single_labels(1,'')}
    plant,near=annotate()
    loc=[]; groups=defaultdict(list)
    for k,(kind,ws) in corpus('ZL').items():
        if kind[:1] not in ('P','L'):continue
        p=k.split('.')[0]; meta=info(p)
        tags=plant[p]+near[k]
        for j,w in enumerate(ws,1):
            if not w:continue
            row=(w,p,k,j,kind,meta['section'],meta['bifolio'],int(k in strict),','.join(tags))
            loc.append(row); groups[w].append(row)
    save('locations.tsv','word page line index kind section bifolio strict visual',loc)
    totals=[]
    for w,rs in sorted(groups.items()):
        ps=[r for r in rs if r[4][0]=='P']
        ls=[r for r in rs if r[4][0]=='L']
        totals.append((w,len(ps),len(ls),len(set(r[1] for r in ps)),len(set(r[1] for r in ls)),
                       count(r[5] for r in ps),count(r[4] for r in ls),count(r[4] for r in ls if r[7]),
                       count(x for r in rs for x in r[8].split(',') if x)))
    save('words.tsv','word P L P_pages L_pages P_sections L_types strict_labels visual',totals)
    print(len(groups),len(loc),sum(r[1] for r in totals),sum(r[2] for r in totals),sum(r[7] for r in loc))
    assert sum(r[7] for r in loc)==len(strict)
    print(Counter(x for r in loc for x in r[8].split(',') if x))

if __name__=='__main__':make()
