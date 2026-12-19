"""Read the publication data as text, without running SQL or archive contents."""
from collections import Counter,defaultdict
from pathlib import Path
import tarfile, re, sys, json
from hashlib import md5
from extract import readtab,write

def parse(path):
    assert md5(path.read_bytes()).hexdigest()=='9b19b4ebe0384bb78c440e64a23e90ff'
    with tarfile.open(path) as tar:
        sql=tar.extractfile('digipal_project/archetype.sql').read().decode('utf-8')
    db={}
    for name in ('image','graph','hand','allograph','annotation','graphcomponent','character','idiograph','component','feature','graphcomponent_features','scribe'):
        head,values=re.search('^COPY digipal_'+name+r' \((.*?)\) FROM stdin;\n(.*?)^\\\.',sql,re.S|re.M).groups()
        fields=[f.strip('"') for f in head.split(', ')]
        records=[dict(zip(fields,line.split('\t'),strict=True)) for line in values.splitlines()]
        db[name]={r['id']:r for r in records}
    return db

from ast import literal_eval
def associate(img,scans):
    # The archive has older names for some compound images and a width mismatch on 54v.
    lab='f'+img['locus'].lstrip('f')
    if lab=='f54v':return '1006181','ширина в архиве 2979, в Йеле 2999'
    specials={'f101v2':'1006250','f85v2':'1006231','f89v':'1006233'}
    if lab in specials:return specials[lab],'особая нумерация в архиве'
    same=[s for s in scans if (s['width'],s['height'])==(img['width'],img['height']) and lab in s['panels']]
    assert len(same)==1,(img,same)
    return same[0]['oid'],''
def run(base):
    db=parse(base/'tp.tar.gz')
    scans=[q for q in readtab('scans.tsv') if q['panels']]
    idx={s['oid']:s for s in scans}
    grouped=defaultdict(list)
    rows=[]
    for i in sorted(db['image'].values(),key=lambda i:int(i['id'])):
        oid,note=associate(i,scans)
        sc=idx[oid]
        if len(sc['panels'].split())>1:
            note=(note+' / ' if note else '')+'несколько панелей на кадре'
        entries=[]
        for a in db['annotation'].values():
            if a['image_id']!=i['id']: continue
            g=db['graph'][a['graph_id']]; h=db['hand'][g['hand_id']]
            idio=db['idiograph'][g['idiograph_id']]
            glyph=db['allograph'][idio['allograph_id']]['name']
            scribe=db['scribe'][h['scribe_id']]['name']
            assert idio['scribe_id']==h['scribe_id']
            geo=literal_eval(a['geo_json'])
            assert geo['geometry']['type']=='Polygon' and a['rotation']=='0'
            x,y=zip(*geo['geometry']['coordinates'][0])
            xx=round(min(x)); yy=round(float(i['height'])-max(y))
            w=round(max(x)-min(x));hh=round(max(y)-min(y))
            assert xx>=0 and yy>=0 and w>0 and hh>0
            url=f'https://collections.library.yale.edu/iiif/2/{oid}/{xx},{yy},{w},{hh}/full/0/default.jpg'
            entries.append(dict(annotation=a['id'],graph=g['id'],image=i['id'],label=i['locus'],oid=oid,
                panels_on_scan=sc['panels'],archive_hand=h['label'],archive_scribe=scribe,glyph=glyph,
                x=xx,y=yy,width=w,height=hh,roi=url,note=note))
        rows.extend(entries)
        grouped[oid]+=entries
    assert len(rows)==1684 and len(grouped)==203
    agg=[]
    for sc in scans:
        oid=sc['oid']
        if oid not in grouped: continue
        values=grouped[oid]
        c=Counter(g['glyph'] for g in values)
        agg.append(dict(oid=oid,panels_on_scan=sc['panels'],labels=' '.join(sorted(set(g['archive_scribe'] for g in values))),count=len(values),
             **{v:c[v] for v in ['iin','in','k','sh','weirdos']}))
    write('timm.tsv',rows);write('timm_overview.tsv',agg)
    print('scans',len(grouped),'annotated',sum(bool(x) for x in grouped.values()),'rectangles',len(rows),Counter(g['glyph'] for g in rows))
    print('No image',[(s['oid'],s['panels']) for s in scans if s['oid'] not in grouped])
    print('feature links',len(db['graphcomponent_features']))
if __name__=='__main__':run(Path(sys.argv[1]))
