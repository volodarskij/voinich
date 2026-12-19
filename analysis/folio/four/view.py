from four import *
import json
books={}
for b in FILES:
 pages=defaultdict(list)
 for r in get(b):
  if r['prefix']=='qok':pages[r['page']].append([r['word'],r['id'],r['state']])
 books[b]=pages
html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Войнич · четыре формы</title>
<style>body{background:#f8f6ef;color:#143e3b;font:16px/1.5 system-ui;max-width:900px;margin:3vw auto;padding:10px}h1{font:36px Georgia}select{font:inherit;padding:5px;border:1px solid #aeb8af;background:white;border-radius:6px;margin:5px}nav,section{display:flex;flex-wrap:wrap;gap:6px;margin:16px 0}article{display:grid;min-width:118px;background:#d1ede0;padding:9px;border-radius:7px}article.i{background:#f9dfbc}code{font-size:18px}small{color:#365351}pre{padding:10px;background:white;white-space:pre-wrap;overflow-wrap:anywhere;font-size:19px}</style>
<h1>Четыре формы qok…</h1>
<select id="b"><option>ZL</option><option>IT</option></select><select id="p"></select><label>Кодировка<select id="c"></select></label>
<nav id="legend"></nav>
Показаны только четыре выбранные формы в порядке транскрипции. Между ними могут стоять другие слова. Цвет обозначает тип окончания и не зависит от кодировки.
<pre id="bits"></pre><section id="rows"></section>
<script>const d=DATA,codes=CODES,el=k=>document.getElementById(k),B=el('b'),P=el('p'),C=el('c');
C.replaceChildren(...codes.map((v,i)=>new Option(v.join(' · '),String(i))));
function render(){const a=d[B.value][P.value],c=codes[+C.value];function html(w,i,j){return '<article class="'+(j>1?'i':'')+'"><small>'+i+'</small><code>'+w+'</code><b>'+c[j]+'</b></article>'}
el('legend').innerHTML=['qokedy','qokeedy','qokain','qokaiin'].map((w,j)=>html(w,'',j)).join('');el('bits').textContent=a.map(r=>c[r[2]]).join(' ');el('rows').innerHTML=a.map(r=>html(...r)).join('')}
function init(){let p=P.value||'f75r';P.replaceChildren(...Object.keys(d[B.value]).map(v=>new Option(v,v)));P.value=p in d[B.value]?p:'f75r';render()}
B.onchange=init;P.onchange=C.onchange=render;init();</script></html>"""
(D/'reader.html').write_text(html.replace('=DATA,','= '+json.dumps(books)+',').replace('=CODES,','='+json.dumps([[format(i,'02b') for i in v] for v in codes])+','))
