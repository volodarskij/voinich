"""Rebuild the index offline, given the original public files listed in inputs.tsv.

Run python3 extract.py PATH_TO_SOURCE_DOWNLOADS. Public copies are not bundled.
A changed download is reported instead of silently mixing source versions.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from pathlib import Path
import csv
from hashlib import sha256
import html
import json
import re
import sys
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent
QU = [*range(1, 16), 17, 19, 20]
QBASE = 'https://www.voynich.nu/q{:02d}/index.html'
FOLDS = [8,8,8,8,8,8,8,10,2,2,2,2,10,2,4,2,4,2,4,14]
MISSING = {12,*range(59,65),74,91,92,97,98,109,110}
MSI = set('f1r f8r f17r f26r f47r f70v1 f71r f93r f102v1 f116v'.split())
CARBON = {8,26,47,68}
PARTS = {'H':'растения', 'B':'купальни', 'T':'текст', 'P':'аптечные рисунки',
         'S':'звёздочки', 'C':'космология', 'A':'астрономия', 'Z':'зодиак'}
DEFN = {'yale.json':'https://collections.library.yale.edu/manifests/2002046',
        'ZL3b-n.txt':'https://www.voynich.nu/data/ZL3b-n.txt',
        'IT2a-n.txt':'https://www.voynich.nu/data/IT2a-n.txt',
        **{('first.html' if q==1 else f'q{q:02d}.html'):QBASE.format(q) for q in QU}}
def readtab(filename):
    with (ROOT / filename).open(encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter='\t'))
def write(filename, rows):
    with (ROOT / filename).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def iv(path):
    ret = {}
    for row in path.read_text(encoding='utf8').splitlines():
        start=re.match(r'^<(f\w+)>\s+',row)
        if start:
            name=start[1]
            assert name not in ret
            ret[name]=(dict(re.findall(r'\$([A-Z])=([^\s>]+)',row)),Counter())
        elif row.startswith('<f'):
            m=re.match(r'^<(f\w+)\.[^,]+,.(\w)\w>',row)
            assert m and name==m[1] and m[2] in 'PLCR',row
            ret[name][1]['!' if ',!' in row.split('>')[0] else m[2]]+=1
    return ret

def page_data(path):
    panels={}
    for q in QU:
        source=path / ('first.html' if q==1 else f'q{q:02d}.html')
        raw=source.read_text(encoding='utf8',errors='replace')
        for data in re.split(r'(?i)<TH CLASS="Ph" ID="',raw)[1:]:
            page=data.split('"')[0]
            body=data.split('<TH CLASS="Fh"')[0]
            def pick(expr):
                m=re.search(expr,body,re.I)
                return html.unescape(m[1]).strip() if m else ''
            ids=re.findall(r'child_oid=(\d+)',body)
            assert ids and page not in panels, page
            site=QBASE.format(q)
            inter=pick(r'href="([^"]+_tr.txt)"')
            panels[page]=dict(quire=q,oids=ids,hand=pick(r'LFD hand:\s*([^<\n]+)'),
                 currier=pick(r'Currier language:\s*([^<\n]+)'),
                 rz=pick(r'RZ language:\s*([^<\n]+)'),
                 description=site+'#'+page,interlinear=urljoin(site,inter) if inter else '')
    return panels

def build(path):
    inputs=[dict(filename=f,url=url,sha256=sha256((path / f).read_bytes()).hexdigest()) for f,url in DEFN.items()]
    if (ROOT/'inputs.tsv').exists():
        stored={i['filename']:i['sha256'] for i in readtab('inputs.tsv')}
        diff=[i['filename'] for i in inputs if stored.get(i['filename'])!=i['sha256']]
        if diff:
            raise ValueError('Different source version(s): '+str(diff))
    else:
        write('inputs.tsv',inputs)
    fac=json.loads((path/'yale.json').read_text())
    scans={}
    for pos,c in enumerate(fac['items'],1):
        oid=c['id'].rsplit('/',1)[1]
        obj=c['items'][0]['items'][0]['body']
        scans[oid]=dict(position=pos,oid=oid,yale_label=next(iter(c['label'].values()))[0],
            panels=[],width=obj['width'],height=obj['height'],jpg=obj['id'],
            catalog='https://collections.library.yale.edu/catalog/2002046?child_oid='+oid)
    panels=page_data(path)
    zl=iv(path/'ZL3b-n.txt')
    it=iv(path/'IT2a-n.txt')
    assert list(panels)==list(zl) and set(it)<=set(zl)
    # Pairs and missing leaves follow Layfield & Davis (2026), table 5.
    sheets, leaf_map, first = [],{},1
    for q,depth in enumerate(FOLDS,1):
        for i in range(depth//2):
            a,b=first+i,first+depth-1-i
            n=len({a,b}-MISSING)
            record=dict(key=f'{a}/{b}',quire=q,outer_index=i+1,lower=a,higher=b,
                        leaves_left=n,missing=','.join(str(x) for x in [a,b] if x in MISSING))
            sheets.append(record)
            for leaf in (a,b):
                leaf_map[leaf]=record
        first+=depth
    eds=defaultdict(set)
    panel_samples=defaultdict(list)
    for r in (readtab('fields.tsv') if (ROOT/'fields.tsv').exists() else []):
        if r['panel']:panel_samples[r['panel']].append(r['sample'])
    for row in readtab('mccrone_eds.tsv'):
        eds[row['folio']].add(int(row['id']))
    atlas=[]
    for page,rec in panels.items():
        fields, counts=zl[page]
        if page=='fRos':
            f,side=85,'f85v+f86r'
        else:
            mo=re.match(r'^f(\d+)([rv])(\d?)$',page)
            f,side=int(mo[1]),'f'+mo[1]+mo[2]
        sheet=leaf_map[f]
        assert f not in MISSING
        assert sheet['quire']==rec['quire']==ord(fields['Q'])-64
        assert sheet['outer_index']==int(fields['B'])
        hand={'2 (first 12 lines), then 3 (remainder)':'2→3','3 (?)':'3?'}.get(rec['hand'],rec['hand'])
        assert hand in {'1','2','3','4','5','2→3','3?'}
        for oid in rec['oids']:
            scans[oid]['panels'].append(page)
        caution=[]
        if page=='f116v': caution.append('приписка, атрибуция неуверенна, для пробы нет микрофото')
        if page=='f115r': caution.append('строки 1–12 отнесены к руке 2, со строки 13 к руке 3')
        if page=='f90v2': caution.append('Йель подписал кадр 1006236 как 90r, указатель относит его к f90v2')
        if page=='fRos': caution.append('единая композиция на внутренних сторонах 85 и 86')
        if page=='f101v': caution.append('две съёмки частей одной стороны')
        if side in ('f86v','f70v'): caution.append('в таблице лаборатории указана сторона. По микрофото пробы отнесены к '+('f86v3' if side=='f86v' else 'f70v1'))
        if page=='f57v': caution.append('в указателе класс B, в ZL нет метки класса, в системе RZ по панели A−')
        if page=='f89v2': caution.append('IT содержит запись 26 со знаком !. Несуществующий текст исключён из it_present')
        if page=='f47r': caution.append('привязка поля 7А к краю листа растения вероятна, форма не уникальна')
        if page not in it: caution.append('нет заголовка в IT')
        atlas.append(dict(panel=page,side=side,sheet=sheet['key'],quire=rec['quire'],
                  theme=PARTS[fields['I']],hand=hand,currier=rec['currier'],zl_hand=fields['H'],
                  zl_lang=fields.get('L','-'),rz_class=rec['rz'],
                  zl_P=counts['P'],zl_L=counts['L'],zl_C=counts['C'],zl_R=counts['R'],
                  zl_all=sum(counts.values()),it_all=sum(it[page][1].values()) if page in it else '',
                  it_present=sum(it[page][1][k] for k in 'PLCR') if page in it else '',
                  msi=int(page in MSI),c14_leaf=int(f in CARBON),
                  samples_on_panel=','.join(panel_samples[page]),
                  mc_samples_on_side=','.join(map(str,sorted(eds[side]))),
                  oids=','.join(rec['oids']),scan=' '.join(scans[k]['jpg'] for k in rec['oids']),
                  page_notes=rec['description'],interlinear=rec['interlinear'],caution='. '.join(caution)))
    for scan in scans.values():
        scan['panels']=' '.join(scan['panels'])
    for sh in sheets:
        pp=[p for p in atlas if p['sheet']==sh['key']]
        sh['panels']=' '.join(p['panel'] for p in pp)
        sh['hands']=' '.join(sorted(set(p['hand'] for p in pp)))
        sh['currier']=' '.join(sorted(set(p['currier'] for p in pp)))
        sh['note']={0:'место по реконструкции',1:'сохранилась одна половина',2:''}[sh['leaves_left']]
        if sh['key']=='85/86': sh['note']='единый складной лист, две позиции фолиации'
        if sh['key']=='104/115': sh['note']='смена почерка на f115r по Дэвис'
        if sh['key']=='103/116': sh['note']='f116v со спорной припиской'
    assert len(atlas)==227 and sum(p['msi'] for p in atlas)==10
    assert len(scans)==213 and sum(bool(r['panels']) for r in scans.values())==204
    assert sum(s['leaves_left'] for s in sheets)==102
    write('panels.tsv',atlas); write('sheets.tsv',sheets); write('scans.tsv',list(scans.values()))
    for col in ['hand','currier','theme']:print(col,Counter(r[col] for r in atlas))
    print('Different labels:',[(p['panel'],p['hand'],p['zl_hand'],p['currier'],p['zl_lang']) for p in atlas if p['currier']!=p['zl_lang'] or p['hand']!=p['zl_hand']])
    print('Mixed attributions:',[(s['key'],s['hands']) for s in sheets if ' ' in s['hands']])
    print('Multi-image:',[p['panel'] for p in atlas if ',' in p['oids']])
    print('No IT:',set(zl)-set(it))
    print('No interlinear:',[p['panel'] for p in atlas if not p['interlinear']])
if __name__=='__main__':
    build(Path(sys.argv[1]))
