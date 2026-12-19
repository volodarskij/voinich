from lengths import *
import json
books={}
for b in FILES:
 c=defaultdict(Counter)
 for r in load(D/(b+'-words.tsv')):c[r['e']+r['i']][r['word']]+=1
 books[b]={k:v.most_common() for k,v in c.items()}
 for r in load(D/(b+'-matrix.tsv')):
  for j in range(5):assert sum(c[r['e']+str(j)].values())==int(r['i'+str(j)])
html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Войнич · серии e и i</title>
<style>body{margin:4vw auto;max-width:820px;padding:0 12px;color:#213b39;background:#faf9f4;font:16px/1.5 system-ui}h1{font:34px Georgia}table{width:100%;table-layout:fixed}button,select{font:inherit;border:0;border-radius:6px;cursor:pointer;color:inherit;padding:5px}button{width:100%;height:54px;font-variant-numeric:tabular-nums}button.active{outline:3px solid #ca6921;outline-offset:-3px}button:disabled{opacity:.5;cursor:default}#forms{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:5px}article{display:flex;justify-content:space-between;padding:6px 10px;background:white}code{font-size:16px}select{float:right}small{color:#576963}@media(max-width:500px){button{font-size:13px;padding:0}h1{font-size:25px}}</style>
<select id="b"><option>ZL</option><option>IT</option></select><h1>Войнич · серии e и i</h1>
Выберите ячейку, чтобы увидеть формы и число употреблений в основном тексте. Строки показывают длину серии e, столбцы — i. Если серий несколько, учитывается самая длинная.
<table id="grid"></table><small>Ноль означает отсутствие знака. Чем темнее ячейка, тем больше употреблений. Шкала логарифмическая.</small>
<h3 id="title"></h3><div id="forms"></div><button id="more">Ещё 60</button>
<script>const data=DATA,el=k=>document.getElementById(k);let key='11',a,n;
function more(){for(const [w,c] of a.slice(n,n+60)){let row=document.createElement('article');row.innerHTML='<code>'+w+'</code> <b>'+c+'</b>';el('forms').append(row)}n+=60;el('more').hidden=n>=a.length}
function draw(){let g=el('grid'),d=data[el('b').value];g.innerHTML='<tr><th>e / i</th>'+[0,1,2,3,4].map(i=>'<th>'+i+'</th>').join('')+'</tr>';for(let i=0;i<5;i++){let tr=document.createElement('tr');tr.innerHTML='<th>'+i+'</th>';for(let j=0;j<5;j++){let id=''+i+j,c=(d[id]||[]).reduce((s,r)=>s+r[1],0),cell=document.createElement('td'),b=document.createElement('button');b.textContent=c;b.disabled=!c;b.style.background='rgba(30,134,116,'+(.03+.55*Math.log1p(c)/10)+')';if(key===id)b.className='active';b.onclick=()=>{key=id;draw()};cell.append(b);tr.append(cell)}g.append(tr)}a=d[key]||[];n=0;el('forms').replaceChildren();el('title').textContent='e × '+key[0]+' · i × '+key[1]+' · разных форм '+a.length;more()}
el('b').onchange=draw;el('more').onclick=more;draw();</script></html>"""
(D/'matrix.html').write_text(html.replace('=DATA,','= '+json.dumps(books,separators=(',',':'))+','))
