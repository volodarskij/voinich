"""Assemble one standalone file. No remote resources load when it is opened."""
from dossier import *
from html import escape
from hashlib import sha256
import argparse,base64,json
import markdown

TABLES='panels scans sheets book thumbnails c14 c14_check fields elements mccrone_eds hands letters timm marks margins rare qmarks sights clips top_check top_panels order_outlines order_scores order_halves order_boundaries order_nesting order_paired order_edges order_view order_trials mates_top mates_summary evidence'.split()
def pack(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026').replace('\u2028','\\u2028').replace('\u2029','\\u2029')

def mkref(m):
    s=SOURCES[m[1]]
    return f'<a class="cit" href="{escape(s["url"],quote=True)}" target="_blank" rel="noopener noreferrer" title="{escape(s["work"],quote=True)}">{escape(s["label"])} <span aria-hidden="true">↗</span></a>'
def tagged(k):
    if k[1] not in PANELS:return k[0]
    return f'<a class="folio" href="#panel/{k[1]}">{k[0]}</a>'
def articles():
    out=[]
    for num,(title,part) in enumerate(PARTS):
        txt=REF.sub(mkref,part)
        value=markdown.markdown(txt,extensions=['tables','extra'])
        value=re.sub(r'<a href="(https?://)',r'<a target="_blank" rel="noopener noreferrer" href="\1',value)
        value=''.join(re.sub(r'\b(f(?:[0-9]+[vr][0-9]*|Ros))(\.\d+(?:–\d+)?)?(?!\w)',tagged,t)
                      if not t.startswith('<') else t for t in re.split(r'(<[^>]+>)',value))
        value=value.replace('<table>','<div class="scroll"><table>').replace('</table>','</table></div>')
        out.append(dict(id=num,title=title,html=value,refs=list(dict.fromkeys(REF.findall(part)))))
    return out

def image_list():
    regs=[row for table in sorted(HERE.glob('*_images.tsv')) for row in rows(table.stem)]
    assert len({x['filename'] for x in regs})==len(regs)
    return regs

def images_from_html(html):
    return json.loads(html.split('<script id="images" type="application/json">',1)[1].split('</script>',1)[0])
def imagery(folder):
    cached={}
    if folder.is_file():
        cached=images_from_html(folder.read_text(encoding='utf-8'))
    result={}
    for s in image_list():
        f=s['filename']
        b=base64.b64decode(cached[f],validate=True) if cached else (folder/f).read_bytes()
        assert sha256(b).hexdigest()==s['sha256'] and b.startswith(b'\xff\xd8') and b.endswith(b'\xff\xd9'),f
        result[f]=base64.b64encode(b).decode('ascii')
    return result

def data():
    ds={x:rows(x) for x in TABLES}
    ds['sources']=SOURCES
    ds['chapters']=articles()
    return ds

def build(source,output):
    output.mkdir(exist_ok=True,parents=True)
    imgs=imagery(source)
    raw=(HERE/'atlas.html').read_text(encoding='utf-8')
    for key,v in [('style',(HERE/'atlas.css').read_text(encoding='utf-8')),('code',(HERE/'atlas.js').read_text(encoding='utf-8')),
                  ('data',pack(data())),('images',pack(imgs))]:
        key='@@'+key+'@@'
        assert raw.count(key)==1
        raw=raw.replace(key,v)
    assert '@@' not in raw
    p=output/(NAME+'.html')
    p.write_text(raw,encoding='utf-8')
    print(write_md(output))
    print(p,len(imgs),p.stat().st_size)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('images',nargs='?',type=Path,default=ROOT/(NAME+'.html'),help='Directory of original IIIF details or existing HTML')
    parser.add_argument('--out',type=Path,default=ROOT)
    args=parser.parse_args()
    build(args.images,args.out)
