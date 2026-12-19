"""Build the portable f57v edition. Embed full photographs byte-for-byte."""
from pathlib import Path
import base64,hashlib,sys,json
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent))
from core import read,ROOT,B
def rows(s):return read('anchors/'+s+'.tsv')
def payload():
    symbols={k:[] for k in ('ZL','IT','U','V')}
    for r in rows('symbols'):
        if r['source'] in symbols:symbols[r['source']].append(r['symbol'])
    assert [len(v) for v in symbols.values()]==[68,69,68,68]
    calls=rows('hidden')
    frames={r['name']:[187,round(float(r['x']),2),round(float(r['y']),2),float(r['angle']),round(max(float(r['width']),float(r['height']))*1.52)] for r in rows('frames')}
    cards=[]
    refs={int(r['group']):r for r in rows('pointers') if r['locus']=='f57v.3'}
    for i,r in enumerate(rows('boxes57')):
        q=refs[i+1]
        span=max(int(q['width']),int(q['height']))
        cards.append(dict(pos=i+1,c=i%17+1,q=i//17+1,xy=[187,int(q['x']),int(q['y']),float(q['angle']),max(106,int(span*1.38))],
            left=float(r['start']),right=float(r['end']),mid=float(r['mid']),
            code=[v[i] for v in symbols.values()],guess=calls[i]['predicted'],answer=calls[i]['result']))
        assert int(calls[i]['index'])==i+1 and calls[i]['source']=='ZL' and calls[i]['symbol']==r['code']
    imgs={}
    for r in read('images.tsv'):
        im=int(r['image'])-1006000
        if im not in (187,186,106,245,192):continue
        buf=(B/r['path']).read_bytes()
        assert hashlib.sha256(buf).hexdigest()==r['sha256']
        imgs[im]=[int(r['width']),int(r['height']),r['yale']+'/full/full/0/default.jpg',base64.b64encode(buf).decode('ascii')]
    lines=[r for r in rows('fitted_circles') if r['ring'] in ('872','974')]
    center=[sum(float(z[k]) for z in lines)/2 for k in ('cx','cy')]
    a,b=[sum(float(z[k])/float(z['radius']) for z in lines)/2 for k in ('cos2','sin2')]
    geom=[*center,(1-a)/(1-a*a-b*b),-b/(1-a*a-b*b),(1+a)/(1-a*a-b*b)]
    runs=[r for r in rows('scale') if r['measure']=='pair' and (r['method'],r['position']) in [('double','14'),('double','10'),('equal','0')]]
    outputs={k:[r['prediction'] if r['ZL'] in k else '' for r in rows('net_'+k+'_outputs') if r['model']=='mean'] for k in ('km','kmfpt')}
    net={name:[outputs[k][i] for k in outputs] for i,name in enumerate(frames)}
    cols=[[int(r['image']),int(r['x']),int(r['y']),0,96] for r in rows('pointers') if r['locus'].startswith('f66r.')]
    assert len(cards)==68 and len(imgs)==5 and len(cols)==34 and len(runs)==3
    return dict(cards=cards,frames=frames,photos=imgs,cols=cols,geom=geom,grids=runs,net=net,
        texts=symbols,period=[r for r in rows('period_all') if r['mode']=='circle'],
        sim=[float(r['similarity']) for r in rows('photo_period') if r['floor']=='18'])
def build():
    raw=json.dumps(payload(),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=(H/'dial.template').read_text(encoding='utf-8')
    for key,body in [('CSS',(H/'dial.css').read_text()),('CODE',(H/'dial.js').read_text()),('DATA',raw)]:
        assert html.count('/*'+key+'*/')==1
        html=html.replace('/*'+key+'*/',body)
    out=ROOT/'Кольцо_57.html'
    out.write_text(html,encoding='utf-8')
    print(out.name,out.stat().st_size)
if __name__=='__main__':build()
