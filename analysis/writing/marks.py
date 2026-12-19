"""Concordance for the WR examples and the two types of uncertain ZL correction tags."""
from pathlib import Path
from hashlib import sha256
from transfer import archive
from extract import readtab,write
from collections import Counter
import sys,re,json
def run(base):
    z=archive(base)
    clips={a['name']:a for a in readtab('clips.tsv')}
    panels={p['panel']:p for p in readtab('panels.tsv')}
    zl={l[1:l.index(',')]:l for l in (base/'ZL3b-n.txt').read_text().splitlines() if l.startswith('<f') and ',' in l.split('>')[0]}
    data=readtab('marks_source.tsv')
    for tag in ['corr?','erased?']:
        assert sorted(a['locus'] for a in data if a['flag']==tag)==sorted(k for k,v in zl.items() if '<!'+tag+'>' in v)
    assert sorted(a['clip'] for a in data if '_corr' in a['clip'])==sorted(k for k in clips if '_corr' in k)
    records=[];urls={}
    for k,c in clips.items():
        urls['yc_'+k+'.jpg']=c['roi'] if '_corr' in k else c['roi'].replace('/full/0/','/720,/0/')
    urls['yc_f82r.jpg']='https://collections.library.yale.edu/iiif/2/1006222/406,2018,270,120/full/0/default.jpg'
    for i,r in enumerate(data):
        addr=r['locus'];panel=addr.split('.')[0];p=panels[panel]
        d=json.loads(z.read('data/v1/folio/'+panel+'.json'))
        nums=list(map(int,r['words'].split('-')))
        first,last=nums[0],nums[-1]
        ids=[addr+'.w'+str(n) for n in range(first,last+1)]
        matches=[w for w in d['words'] if w[0] in ids]
        assert [w[0] for w in matches]==ids
        rect=[w[2] for w in matches if w[2]]
        c=r['clip']
        oid=d['service'].split('/')[-1];assert oid in p['oids'].split(',')
        url='';box=''
        if rect:
            x,y,r1,b=zip(*rect)
            x0=max(0,min(x)-52);y0=max(0,min(y)-35);x1=min(d['width'],max(r1)+52);y1=min(d['height'],max(b)+35)
            if r['flag']=='erased?':x1=min(d['width'],x1+354)
            box=f'{x0},{y0},{x1-x0},{y1-y0}'
            url=f"{d['service']}/{box}/full/0/default.jpg"
        filename='yc_'+c+'.jpg' if c else f'ym_{i+1:02}.jpg'
        if not c:urls[filename]=url
        if c and c in clips:
            a=clips[c]
            assert a['oid']==oid and a['panel']==panel
            if rect:assert min(r1)>int(a['x']) and max(x)<int(a['x'])+int(a['width']) and min(b)>int(a['y']) and max(y)<int(a['y'])+int(a['height']),(a['name'],a['x'],a['y'],rect)
        records.append(dict(id=f'M{i+1:02}',panel=panel,hand=p['hand'],locus=addr,word_ids=' '.join(ids),mark=r['flag'],
          note=r['observation'],refs=r['sources'],source_detail=clips.get(c,{}).get('source',''),
          image=filename,oid=oid,geometry=d['grade'],roi=urls.get(filename,url),coord_source='WR' if c in clips else 'T14+Y4' if c else 'VG',
          target=box,explorer='https://simoneresearch.com/research/voynich/explorer/'+panel+'/?w='+ids[0],
          interlinear=p['interlinear']))
    print(len(records),'marks',len(set(a['locus'] for a in records)),'loci',sum(not r['roi'] for r in records),'unlocalized')
    print(Counter(r['mark'] for r in records))
    write('marks.tsv',records)
    if all((base/fn).exists() for fn in urls):
        write('mark_images.tsv',[dict(filename=fn,url=url,sha256=sha256((base/fn).read_bytes()).hexdigest()) for fn,url in urls.items()])
    z.close()
if __name__=='__main__':run(Path(sys.argv[1]))
