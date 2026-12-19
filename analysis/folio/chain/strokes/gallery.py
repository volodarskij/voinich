from extract import *
from source import load
from base64 import b64encode
from io import BytesIO
import json
rows=load(out/'glyphs.tsv')
pics=np.load('/tmp/stroke-patches.npy')
assert len(rows)==len(pics)
items=[]
for i,r in enumerate(rows):
    if r['word'].split('.w')[0]!=r['line']:raise ValueError(r)
    state=r['states']
    kind={'111':'Разрыв','222':'Соединение','000':'Не найден'}.get(state,'Неясно') if int(r['clear']) else 'Неясно'
    buf=BytesIO()
    Image.fromarray(pics[i]).save(buf,format='PNG')
    x,y,u,v=[int(r[k]) for k in ('x','y','right','bottom')]
    f=fol(r['page'])
    x=max(0,x-45);y=max(0,y-70)
    url=f['service']+f'/{x},{y},{min(u+45,f["width"])-x},{min(v+35,f["height"])-y}/full/0/default.jpg'
    items.append([r['word'],r['form'],kind,int(r['loop']) if kind in ('Разрыв','Соединение') else 0,int(r['opening']),state,
                  round(float(r['height']),2),r['angle'],url,b64encode(buf.getvalue()).decode(),r['gi']])
html="""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Войнич · Верхний штрих</title>
<style>body{max-width:1160px;margin:auto;padding:20px;background:#f7f5ef;color:#242b28;font:16px/1.45 system-ui}h1{font:36px Georgia}p{max-width:850px}select,button,input{padding:9px;margin:3px;border:1px solid #b2b9ae;border-radius:6px;color:inherit;background:white;font-size:15px}button{cursor:pointer}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(166px,1fr));gap:10px}article{border-radius:8px;background:white;padding:10px;text-align:center}img{display:block;width:96px;margin:8px auto}a{color:#176550}small{display:block;color:#54635d}nav{margin:12px 0}button:disabled{opacity:.35}strong{color:#825326}</style>
<h1>Войнич · Верхний штрих</h1>
<p>10 141 фрагмент на 186 сторонах. Масштаб по ширине знака и высоте письма выровнен для измерений. По ссылке с адресом слова открывается цветной фрагмент Йельской библиотеки в исходных пропорциях. Для ссылок нужен интернет.</p>
<p>Три цифры показывают результат от строгого порога чернил к мягкому. 0 — элемент не выделен, 1 — разрыв, 2 — соединение. Если элемент касается края измерения или цифры различаются, результат неясен. «Не найден» допускает слабый или удалённый штрих.</p>
<div id="bar"><select id="form"><option>sh</option><option>ch</option></select><select id="kind"><option value="">Все результаты</option><option>Разрыв</option><option>Соединение</option><option>Неясно</option><option>Не найден</option></select>
<select id="op"><option value="">Все строки</option><option value="1">Первые строки</option><option value="0">Остальные</option></select>
<input type=search placeholder="Адрес, например f75v.3" id="loc"><label><input id="loop" type=checkbox>Только петли</label></div>
<nav><button id="prev">←</button><span id="status"></span><button id="next">→</button></nav><main id="cards"></main>
<script>const data=DATASET;
const el=id=>document.getElementById(id);let pos=0;
function render(){const a=data.filter(r=>r[1]==el('form').value&&(!el('kind').value||r[2]==el('kind').value)&&(!el('op').value||r[4]==el('op').value)&&r[0].includes(el('loc').value.trim())&&(!el('loop').checked||r[3]));
el('status').textContent=a.length?(pos+1)+'–'+Math.min(pos+36,a.length)+' из '+a.length:'Нет примеров';
el('prev').disabled=!pos;el('next').disabled=pos+36>=a.length;
el('cards').innerHTML=a.slice(pos,pos+36).map(r=>'<article><a target="_blank" rel="noopener" href="'+r[8]+'">'+r[0]+'</a><small>№ '+r[10]+' · '+(r[4]?'первая':'остальная')+'</small><img alt="'+r[1]+'" src="data:image/png;base64,'+r[9]+'"><b>'+r[2]+'</b> '+r[5]+(r[3]?' <strong>петля</strong>':'')+(['Разрыв','Соединение'].includes(r[2])?'<small>'+r[6]+' выс. · '+r[7]+'°</small>':'')+'</article>').join('')}
el('bar').oninput=()=>{pos=0;render()};el('prev').onclick=()=>{pos-=36;render()};el('next').onclick=()=>{pos+=36;render()};render()</script>"""
(out/'gallery.html').write_text(html.replace('DATASET',json.dumps(items,ensure_ascii=False,separators=(',',':'))))
