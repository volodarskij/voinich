"""Self-contained Russian atlas. Embeds local contact sheets and precomputed experiments."""
from corpus import *
from plates import folder,addresses,fingerprint
from ambiguity import titles,ABC
import json,base64,html
OUT=core.ROOT/'Два_ключа.html'
def content():
    size,slot=addresses()
    assert fingerprint()==(folder/'geometry.txt').read_text().strip()
    panels={p:[r['zodiac'],r['russian'],int(r['image'])+1006000,*[a.split()[SIG[p]].capitalize() for a in titles]]
            for r in core.read('calendar_readings.tsv') for p in (r['page'],)}
    dic=defaultdict(list)
    for r in read('literal_paths.tsv'):
        if r['set']=='agree':dic[r['id']].append([r[k] for k in ('prefix','suffix','reading','left_table','right_table')])
    mark={r['code']:[eva(r['left']),eva(r['right'])] for r in read('unique_cuts.tsv') if (r['set'],r['units'],r['model'])==('agree','glyphs','free')}
    agreed=groups()['agree'];one=groups()['one']
    windows={r['id']:[int(r[k]) for k in ('x','y','angle','width')] for r in read('zodiac_windows.tsv')}
    records={}
    for r in core.read('reading.tsv'):
        a=r['locus']
        if a not in windows:continue
        pieces=mark.get(glyphs(agreed.get(a,'')))
        records[a]=dict(z=r['ZL'],i=r['IT'],parts=pieces,one=a in one,literal=dic.get(a,[]),window=windows[a])
        if pieces:assert ''.join(pieces)==agreed[a]
    assert len(records)==299 and sum(bool(r['parts']) for r in records.values())==199
    choices={'ten':{},'twelve':{}}
    for r in read('assignments.tsv'):choices[r['demo']][r['panel']]=r['address']
    books={k:{'signs':[{},{}],'months':[{},{}]} for k in choices}
    for r in read('codes.tsv'):
        books[r['demo']][r['key']][int(r['position'])][r['output']]=[r['letter'],int(r['deck'])]
    test={}
    for r in read('unseen_summary.tsv'):
        if r['candidate']!='signs':continue
        test[r['id']]=dict(hidden=r['held'].split(','),train=r['train'],size=r['left'],examples={},given={})
    for r in read('unseen_readings.tsv'):
        test[r['id']]['examples'][r['address']]=[eva(r['left']),eva(r['right']),r['signs'],r['months'],r['in_training']=='1']
    for r in read('unseen_assignments.tsv'):
        test[r['id']]['given'][r['address']]=[eva(r['left']),eva(r['right'])]
    return dict(panels=panels,records=records,choices=choices,books=books,size=size,slot=slot,abc=ABC,test=test)
def render():
    model=content()
    css=(HERE/'atlas.css').read_text()
    for name in model['size']:
        raw=base64.b64encode((folder/(name+'.jpg')).read_bytes()).decode('ascii')
        css+='\n.s_'+name+'{background-image:url("data:image/jpeg;base64,'+raw+'")}'
    body=(HERE/'atlas.template').read_text()
    data=json.dumps(model,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
    body=body.replace('/*CSS*/',css).replace('/*RECORDS*/',data).replace('/*CODE*/',(HERE/'atlas.js').read_text()).replace('/*NOTICE*/',html.escape((HERE/'GRESHKO_LICENSE.md').read_text()))
    OUT.write_text(body,encoding='utf-8')
    print(OUT.name,len(body))
if __name__=='__main__':render()
