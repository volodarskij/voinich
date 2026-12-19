"""Concordance for all IVTFF loci. No changes to images, only coordinates."""
import zipfile,json,hashlib
from core import *
TRANS=B.parent/'stage61/out/manuscript.tsv'
ZFILE=B.parent/'stage30/refs/explorer.zip'
def clean(s):
    # Keep alternatives, ligatures, uncertainty and Extended EVA explicit.
    return re.sub(r'<![^>]*>|<[%$]>|<@H=[^>]+>','',s).replace('<->',' / ').replace('<~>',' // ').replace('.',' ').strip()
def find_image(d):
    code=d['service'].split('/')[-1];page=d['folio']
    for path in [
        f'stage38/numbers/ordinal/scans/{code}.jpg',
        f'vectors/scans/{code}.jpg',
        f'stage38/cache/{page}.jpg',
        f'editor5/input/full/{code}.jpg',
        f'stage34/hand/cache/{page}.jpg',
        f'stage32/radial/{page}.jpg',
        f'stage35/trace/scans/{page}.jpg',
        f'stage30/photos/{code}.jpg',
        f'stage27/anchors/scans/{code}.jpg']:
        p=B.parent/path
        if p.is_file():
            from PIL import Image
            with Image.open(p) as im:
                if im.size==(d['width'],d['height']):return '../'+path
    return None
def dimensions(box,record):
    if not box:return None
    x,y,r,b=box
    if not (0<=x<r<=record['width'] and 0<=y<b<=record['height']):return None
    return [int(round(v)) for v in box]
def extract():
    source=read(TRANS)
    pages=list(dict.fromkeys(r['page'] for r in source))
    byaddr={r['locus']:r for r in source}
    assert len(byaddr)==len(source)==5386
    refs={};photos={};folders={};details={};unpaired=[];meta=[];lost=[]
    with zipfile.ZipFile(ZFILE) as z:
        for pg in pages:
            d=json.loads(z.read('data/v1/folio/'+pg+'.json'))
            photo=d['service'].split('/')[-1]
            assert d['folio']==pg
            if photo not in photos or photos[photo][0] is None:photos[photo]=[find_image(d),d['width'],d['height'],d['service']]
            folders[pg]=photo
            candidates={item[0]:item for item in d['lines']}
            for loc,k,cont,box,_ in d['lines']:
                if loc not in byaddr:lost.append(loc);continue
                assert byaddr[loc]['page']==pg
                bounds=dimensions(box,d) if loc not in d['off_image_lines'] else None
                details[loc]=[bounds,[]]
            for w in d['words']:
                wi,idx,box,zl,it=w[:5]
                loc=d['lines'][idx][0]
                if loc not in details:continue
                assert wi.split('.w')[0]==loc
                # Avoid borrowing another edition's location for a different segmentation.
                rect=dimensions(box,d) if loc not in d['off_image_lines'] else None
                details[loc][1].append([zl,it,rect])
    assert not lost
    misses=[(p,folders[p]) for p in pages if not photos[folders[p]][0]]
    assert not misses,misses
    rows=[];pretty=[];counts=[];combined=[];manifest=[]
    for pic,(file,w,h,url) in photos.items():
        path=B/file
        manifest.append((pic,file,w,h,hashlib.sha256(path.read_bytes()).hexdigest(),url,' '.join(p for p in pages if folders[p]==pic)))
    for pg in pages:
        local=[r for r in source if r['page']==pg]
        pretty.extend(['',pg,''])
        boxn=wn=coord=0
        for r in local:
            a=r['locus'];z=clean(r['ZL']);t=clean(r['IT'])
            if a not in details:unpaired.append(a)
            box,ws=details.get(a,[None,[]])
            if box:boxn+=1
            wn+=len(ws);coord+=sum(w[2] is not None for w in ws)
            pretty.extend([a+'  ZL  '+(z or '—'),(' '*len(a))+'  IT  '+(t or '—'),''])
            rows.append([a,r['ZL_type'] or r['IT_type'],z,t,box,ws])
            combined.append((pg,a,r['ZL_type'],z,r['IT_type'],t,folders[pg],int(bool(box)),sum(w[2] is not None for w in ws)))
        counts.append((pg,folders[pg],len(local),sum(bool(r['ZL']) for r in local),sum(bool(r['IT']) for r in local),boxn,wn,coord))
    print(len(source),len(photos),len(pages),len(details),unpaired[:4],list(map(sum,zip(*(r[2:] for r in counts)))))
    obj={'files':photos,'pages':folders,'rows':rows}
    write('images.tsv','image path width height sha256 yale pages',manifest)
    write('pages.tsv','page image records ZL IT localized groups located_groups',counts)
    write('reading.tsv','page locus ZL_type ZL IT_type IT image has_line_box groups_with_box',combined)
    header='''Манускрипт Войнича · Beinecke MS 408 · Йельский университет
Параллельная транслитерация по адресам IVTFF. Значения слов не установлены.
ZL  René Zandbergen и Gabriel Landini, ZL3b
IT  Takeshi Takahashi, IT2a
EVA передаёт условные обозначения начертаний. Произношение неизвестно.
Пробел разделяет группы. Запятая отмечает неуверенный пробел. Через / показан разрыв рисунком, через // такой же разрыв со смещением строки.
? означает неразобранный знак. [a:b] показывает варианты, {…} — связанное начертание.
Знак @ с номером передаёт редкое начертание. Прочерк на месте всей записи означает отсутствие текста в данной версии.
Очищены служебные пометы. Исходные данные доступны на https://www.voynich.nu/transcr.html
'''
    (B/'reading.txt').write_text(header+'\n'.join(pretty),encoding='utf-8')
    (B/'concordance.json').write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
if __name__=='__main__':extract()
