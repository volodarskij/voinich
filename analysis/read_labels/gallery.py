"""Supply the photo index with ZL and IT readings and next-quire counts."""
from pathlib import Path
from hashlib import sha256
from math import degrees
import json,zipfile
from common import rows,group,write,HERE,META,OLD
from inventory import ARCHIVE, folio, NATIVE

def get_data():
    cards={r['address']:r for r in rows(OLD/'stars_cards.tsv')}
    ideas=group(rows(HERE/'candidates.tsv'),lambda r:r['id'])
    records=[]
    with zipfile.ZipFile(ARCHIVE) as ar:
        for r in rows(HERE/'breaks.tsv'):
            if r['set']!='L_joined' or r['n_dots']!='1':continue
            n=r['id'];p=n.split('.')[0];f=folio(ar,p)
            box=next(l[3] for l in f['lines'] if l[0]==n)
            manual=False
            if box:
                x,y=(box[0]+box[2])/2,(box[1]+box[3])/2
            else:
                assert n=='f101v.12'
                x,y=1760,770
                manual=True
            oid=f['service'].split('/')[-1]
            path=(HERE.parent/'stage38/numbers/ordinal/scans'/(oid+'.jpg') if n in cards else NATIVE/(p+'.jpg'))
            angle=degrees(float(cards.get(n,{}).get('angle',0)))
            if n in CORRECTIONS:
                x,y,angle=CORRECTIONS[n];manual=True
            blob=[[int(z['dots']),int(z['inside'])] for z in ideas[n]]
            records.append(dict(address=n,quire=r['quire'],zl=r['joined'],it=r['reading_IT'],
                            guess=r['predicted'],matches=r['credit'],scores=blob,
                            cx=x,cy=y,angle=round(angle,3),manual=manual,
                            url=f['service']+'/full/full/0/default.jpg',
                            path='../'+str(path.relative_to(HERE.parent))))
    return records

CORRECTIONS={'f70v2.11':(3088,1370,66),'f70v2.13':(3029,2172,108),'f71r.13':(1240,1182,3),'f72r2.31':(4777,1306,-76),'f89r2.4':(7226,605,3),'f89r2.21':(7520,2190,0),'f89v1.24':(2786,2791,-7)}
def main():
    cards=get_data()
    assert len(cards)==19
    table=[]
    for d in cards:
        path=HERE/d['path']
        table.append([d[k] for k in ('address','zl','it','guess','cx','cy','angle','manual','url','path')]+[sha256(path.read_bytes()).hexdigest()])
    write('scans.tsv','id ZL IT predicted x y rotation_deg custom url file sha256',table)
    html=(HERE/'gallery.template').read_text(encoding='utf8')
    (HERE/'index.html').write_text(html.replace('/*CASES*/',json.dumps(cards,ensure_ascii=False,separators=(',',':'))),encoding='utf8')

if __name__=='__main__':main()
