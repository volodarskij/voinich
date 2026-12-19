from tests import *
import json
def rows(name):
 with open(P/(name+'.tsv')) as f:return list(csv.DictReader(f,delimiter='\t'))
data={r['line']:[int(r['length']),int(r['first']),int(r['star']),int(r['fill']),[]] for r in M}
for r in rows('residuals'):
 data[r['line']][4].append([int(r['position']),r['actual'],r['forecast'],int(r['rank']),round(float(r['residual']),3)])
html='''<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Войнич · карта остатков</title>
<style>body{max-width:1110px;margin:2vw auto;padding:0 2vw;background:#fcf8ee;color:#233940;font:16px/1.45 system-ui}section{overflow:auto;max-height:64vh}article{min-width:920px;display:flex;align-items:center;border-bottom:1px solid #ddd4c5}article:hover{background:#f5e8c3}b{width:122px;font:14px monospace}button{background:#fffdf7;border:1px solid #c9c4b6;border-radius:4px;cursor:pointer;padding:6px}i{display:inline-block;width:13px;height:17px;cursor:pointer;box-sizing:border-box;border:1px solid #fcf8ee}i:hover{border:2px solid black}footer{padding:12px;background:#e5efea;margin-top:10px}select{padding:6px}h1{margin-bottom:4px}</style>
<h1>Карта остатков · листы 113 и 114</h1>
<p>Каждая клетка соответствует позиции глифа. Наведите указатель или нажмите, чтобы увидеть прогноз. ★ и ☆ обозначают заполненные и пустые звёзды, ¶ — начало абзаца. Пропущенные позиции серые.</p>
<select id=page><option>f113r<option>f113v<option>f114r<option>f114v</select>
<select id=metric><option value=0>Остаток, бит</option>MODS</select> <button id=jump>Показать соседа через 6</button>
<p id=legend></p><section></section><footer>Выберите клетку.</footer>
<script>const data=DATA;const q=s=>document.querySelector(s);let jump=false;
function render(){
 const p=q('#page').value,m=+q('#metric').value;
 q('#legend').textContent=m?'Ранг по модулю '+m+'. Первый вариант имеет ранг 0. Цвет показывает фазу остатка.':'Терракотовый — неожиданнее прогноза, сине-зелёный — предсказуемее. Насыщенность ограничена на ±4 битах.';
 const host=q('section');host.innerHTML='';
 for(const l of Object.keys(data).filter(l=>l.startsWith(p+'.')).sort((a,b)=>+a.split('.')[1]-b.split('.')[1])){
 const [n,first,star,fill,vals]=data[l],r=document.createElement('article');r.innerHTML='<b>'+l+' '+(star==1?(fill?'★':'☆'):star<0?'?':'·')+' '+(first?'¶':'')+'</b>';
 const d=Object.fromEntries(vals.map(v=>[v[0],v]));
 function describe(v){return v?'№'+v[0]+'　'+v[1]+'　прогноз '+v[2]+'　ранг '+v[3]+'　остаток '+(m?v[3]%m:v[4]+' бита'):'нет данных'}
 for(let j=1;j<=n;j++){
 const c=document.createElement('i'),v=d[j];c.style.background=!v?'#ccc':m?'hsl('+((v[3]%m)*360/m+170)+' 55% 53%)':'rgba('+(v[4]>0?'180,55,20':'0,97,109')+','+Math.min(1,.06+Math.abs(v[4])/4)+')';
 c.onclick=c.onmouseenter=()=>{q('footer').textContent=l+'　'+describe(v)+(jump?'　|　'+describe(d[j+6]):'')};r.append(c)}
 host.append(r)}
}
q('#jump').onclick=()=>{jump=!jump;q('#jump').textContent=jump?'Скрыть соседа через 6':'Показать соседа через 6'};q('#page').onchange=q('#metric').onchange=render;render()</script></html>'''
(P/'map.html').write_text(html.replace('MODS',''.join(f'<option value={k}>Ранг mod {k}</option>' for k in mods)).replace('DATA',json.dumps(data)))
