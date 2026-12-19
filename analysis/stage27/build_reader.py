from pathlib import Path
from html import escape
import re, json, csv, base64
from anchors.check import Book, FILES
BASE=Path(__file__).resolve().parent
def rows(path):
    with (BASE/path).open(encoding='utf-8') as f:return list(csv.DictReader(f,delimiter='\t'))
def data(img):
    b=(BASE/'anchors/scans'/(img+'.jpg')).read_bytes()
    return 'data:image/jpeg;base64,'+base64.b64encode(b).decode()
book=Book(FILES[0])
scans={}
for row in rows('anchors/yale.tsv'):
    for f in re.findall(r'\d+[rv]',row['label']):
        scans.setdefault('f'+f,[]).append(row['scan'])
labels=rows('masked/variants.tsv')
for r in labels:
    r['status']='?' if r['IT_same_line']=='-' else ('+' if r['choice']==r['IT_same_line'] else '−')
assert len(labels)==36 and sum(r['status']=='+' for r in labels)==24
example=[('1006090_line','f8r.16','kch[e:o]kchy','kchokchy','В середине снимка, второе слово строки. Среди других тетрадей группы A перед kc встречается 18 случаев o и один e.'),
         ('1006233_line','f88v.18','ch[o:e]tam','chotam','Последнее слово средней строки. Перед ta в том же опыте 13 случаев o и три e.')]
def fig(img,description):
    return f'<figure><a target="_blank" rel="noopener" href="https://collections.library.yale.edu/catalog/2002046?child_oid={img[:7]}"><img src="{data(img)}" alt="{escape(description)}"></a><figcaption>{escape(description)}</figcaption></figure>'
def show(x):
    return json.dumps(x,ensure_ascii=False).replace('<','\\u003c')
intro=''.join(f'<article>{fig(im,loc+" · Beinecke MS 408")}<h3><code>{a} → <strong>{b}</strong></code></h3><p>{d}</p></article>' for im,loc,a,b,d in example)
compare=''.join(fig(im,s) for im,s in [('1006159_detail','f43v.8 · chedy chody, вторая строка'),('1006274_line','f115r.15 · chedy qotain chody qotain, верхняя строка')])
front=fig('1006076','f1r · четыре абзаца')+fig('1006077','f1v · растение на обороте')
anchors=''.join(f'<article>{fig(a,c)}{fig(b,d)}</article>' for a,b,c,d in [
 ('1006247_detail','1006161_detail','f99v.2 · otoldy, между сосудом и корнем','f44v.1 · otoldy в конце первой строки'),
 ('1006249_detail','1006098_detail','f100v.3 · opchor справа у корня третьего растения','f13r.1 · opchor, седьмое слово')])
parts=[('1–6','ydaraishy'),('7–10','dain os teody'),('11–21','otol daiiin'),('22–28','dchaiin')]
endings=''.join(f'<tr><td>{a}</td><td><code>{b}</code></td></tr>' for a,b in parts)
text={k:[book.types[k],v] for k,v in book.raw.items()}
mapping={'EXAMPLES':intro,'PAIRS':anchors,'ENDINGS':endings,'COUNTER':compare,'FRONT':front,'DATA':show(labels),'TEXT':show(text),'SCANS':show(scans)}
html=(BASE/'reader.template').read_text(encoding='utf-8')
for key,value in mapping.items():html=html.replace('@@'+key+'@@',value)
assert '@@' not in html
(BASE.parents[1]/'Войнич_сверка.html').write_text(html,encoding='utf-8')
