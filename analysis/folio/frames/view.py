from catalog import *
import json
data={}
for b in FILES:
 g=defaultdict(list);pairs=load(D/(b+'-pairs.tsv'))
 keys={(r['left'],r['right']) for r in load(D/(b+'-catalog.tsv'))}
 for l,r,x,q,s,i in windows(b):
  if (l,r) in keys:g[l+' _ '+r].append([x,i,q,s])
 for pair in pairs:
  for f in pair['frames'].split(' | '):
   assert {pair['a'],pair['b']}<={v[0] for v in g[f]}
 data[b]=[g,[[p['a'],p['b'],p['frames'].split(' | ')] for p in pairs]]
html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Войнич · подстановки</title>
<style>body{margin:auto;max-width:1060px;padding:2vw;background:#f8f6ef;color:#243b38;font:16px/1.5 system-ui}h1{font:36px Georgia}select,input,button{background:white;border:1px solid #c9c7bc;color:inherit;padding:8px;font:inherit;border-radius:6px;max-width:100%;margin:3px}button{cursor:pointer}button:hover{background:#e8f4ec}article{background:white;border-radius:9px;padding:12px;margin:12px 0}article div{display:flex;flex-wrap:wrap;justify-content:space-between;border-top:1px solid #eee;padding:6px}code{font:17px/1.6 monospace}mark{background:#ffdf91}b{color:#006452}small{color:#586c67}#stat{padding:10px 0}</style>
<h1>Войнич · подстановки</h1>
<p>Выберите две формы или найдите слова на краях выражения. Подчёркивание обозначает промежуток длиной от одного до пяти слов. Справа указаны место, тетрадь и раздел.</p>
<select id="book"><option>ZL</option><option>IT</option></select>
<select id="pair"></select><br><input id="left" placeholder="Левое слово" size="14"><input id="right" placeholder="Правое слово" size="14"><button id="go">Найти</button><button id="example">sheol _ ykeedy</button><button id="clear">Все окружения</button>
<div id="stat"></div><main id="list"></main><button id="more">Ещё 30</button>
<script>const data=DATA;
const el=k=>document.getElementById(k),B=el('book'),P=el('pair'),L=el('left'),R=el('right');let G,A,keys,num,terms;
function show(){for(let f of keys.slice(num,num+30)){let block=document.createElement('article');block.innerHTML='<b>'+f+'</b>';let [l,r]=f.split(' _ ');for(let [x,i,q,s] of G[f]){let row=document.createElement('div');row.innerHTML='<code>'+l+' '+(terms.includes(x)?'<mark>'+x+'</mark>':'<b>'+x+'</b>')+' '+r+'</code><small>'+i+' · '+q+' · '+s+'</small>';block.append(row)}el('list').append(block)}num+=30;el('more').hidden=num>=keys.length}
function draw(){num=0;el('list').replaceChildren();el('stat').textContent='Найдено окружений — '+keys.length+' из '+Object.keys(G).length;show()}
function search(){P.value='';terms=[];keys=Object.keys(G).filter(f=>{let [a,b]=f.split(' _ ');return (!L.value.trim()||a==L.value.trim())&&(!R.value.trim()||b==R.value.trim())});draw()}
function pick(){L.value=R.value='';if(!P.value)return search();let [a,b,v]=A[+P.value];keys=v;terms=[a,b];draw()}
function init(){let old=P.value&&A?A[+P.value].slice(0,2).join(' '):'qokedy qokeedy';[G,A]=data[B.value];P.replaceChildren(new Option('Выбор пары',''),...A.map(([a,b,v],i)=>new Option(a+' / '+b+' · '+v.length,String(i))));let j=A.findIndex(([a,b])=>a+' '+b==old);if(L.value||R.value||j<0)search();else{P.value=String(j);pick()}}
B.onchange=init;P.onchange=pick;el('go').onclick=search;el('clear').onclick=()=>{L.value=R.value='';search()};el('example').onclick=()=>{L.value='sheol';R.value='ykeedy';search()};el('more').onclick=show;init();</script></html>"""
(D/'reader.html').write_text(html.replace('=DATA;','='+json.dumps(data,separators=(',',':'))+';'))
