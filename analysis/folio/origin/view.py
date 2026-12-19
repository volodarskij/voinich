from graph import *
import json,numpy as np
data={}
for b in FILES:
 rows=load(D/(b+'-residual.tsv'));pages={};cost=0
 for r in rows:
  d=pages.setdefault(r['page'],[])
  g=int(r['gap']);assert not g or d[-g][1]==r['source']
  d.append([r['id'].split('.',1)[1],r['word'],g,int(r['distance']),r['ops'],round(float(r['complete']),2),round(float(r['context'])-float(r['complete']),2)])
 data[b]=pages
 q=np.array([r['q'] for r in rows]);u=np.unique(q)
 gain=np.array([float(r['edit'])-float(r['complete']) for r in rows])
 a=np.array([gain[q==x].sum() for x in u])
 signs=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1)
 print(b,len(pages),gain.mean(),sum(a>0),np.mean(signs@a>=a.sum()-1e-8))
html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Войнич · связи слов</title>
<style>body{background:#f8f6ef;color:#212e35;font:16px/1.5 system-ui;max-width:1060px;margin:auto;padding:2vw}h1{font:36px Georgia;margin:12px 0}header{position:sticky;top:0;background:#f8f6ef;z-index:2;border-bottom:1px solid #ccbfa8;padding:8px 0}select,input,button{font:inherit;border:1px solid #bcb7aa;border-radius:5px;background:white;padding:4px 8px;cursor:pointer;margin:2px;color:inherit}button{font:16px monospace}small{color:#596064}#detail{padding:10px;background:#fff;border-left:4px solid #206a60;margin:6px 0}.d0{background:#c9e6db}.d1{background:#ffe5af}.chosen{background:#193b50;color:white}.link{outline:2px solid #bb5947}article{padding:5px 0;border-bottom:1px solid #e8e3d8}article small{display:inline-block;width:36px}b{color:#126456}button:hover{border-color:#222}#sheet{padding-bottom:60vh}</style>
<h1>Войнич · связи слов</h1>
Выберите слово, чтобы увидеть его ближайший более ранний аналог. Это гипотеза по сходству записи. Показаны читаемые слова основного текста P0. Пропуски опущены.
<header><select id="book"><option>ZL</option><option>IT</option></select><select id="page"></select><input id="find" placeholder="Найти слово" size="13"><button id="next">Далее</button>
<div id="detail"></div><small><span class="d0"> Точный повтор </span> · <span class="d1"> Одна правка </span> · красная рамка у аналога</small></header>
<div id="sheet"></div>
<script>const data=DATA;
const el=id=>document.getElementById(id),book=el('book'),page=el('page'),sheet=el('sheet'),detail=el('detail');let words,buttons,current;
function pages(){let prev=page.value||'f81r';page.replaceChildren(...Object.keys(data[book.value]).map(p=>new Option(p,p)));page.value=prev in data[book.value]?prev:page.options[0].value;draw()}
function pick(i,scroll=false){buttons.forEach(b=>b.classList.remove('link','chosen'));current=i;let [id,w,g,d,ops,bits,gain]=words[i];buttons[i].classList.add('chosen');if(g)buttons[i-g].classList.add('link');
detail.innerHTML='<b>'+page.value+'.'+id+'</b> · '+(g?words[i-g][1]+' → '+w+' · шагов назад '+g+' · правок '+d+' '+ops:'Начало страницы')+'<br>Стоимость '+bits+' бит · выигрыш от правок '+gain+' бит ';
if(g){let b=document.createElement('button');b.textContent='К аналогу ↑';b.onclick=()=>pick(i-g,true);detail.append(b)}
if(scroll)buttons[i].scrollIntoView({block:'center'})}
function draw(){words=data[book.value][page.value];sheet.replaceChildren();let last='',row;buttons=words.map(([id,w,g,d],i)=>{let l=id.split('.')[0];if(l!==last){row=document.createElement('article');row.innerHTML='<small>'+l+'</small>';sheet.append(row);last=l}let b=document.createElement('button');b.textContent=w;b.className='d'+d;b.onclick=()=>pick(i);row.append(b);return b});let i=words.findIndex(a=>a[0]=='15.w4');pick(page.value=='f81r'&&i>=0?i:0,true)}
book.onchange=pages;page.onchange=draw;el('next').onclick=()=>{for(let k=1;k<=words.length;k++){let j=(current+k)%words.length;if(words[j][1]==el('find').value.trim()){pick(j,true);return}}detail.textContent='Такого слова на странице нет'};pages()</script></html>"""
(D/'map.html').write_text(html.replace('=DATA;','='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';'))
