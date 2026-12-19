from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,load,FILES
data={};common=load(D/'common.tsv')
for b in FILES:
 rows={r['id']:r for r in load(D/(b+'-tokens.tsv'))}
 pages={};marks={key for r in common for key in r[b].split() if key!='/'}
 for r in read(b):
  if r.kind!='P0':continue
  line=[]
  for j,w in enumerate(r.words):
   k=r.name+'.w'+str(j+1)
   if not w:line.append(['?',0,0,0,0,0]);continue
   v=rows[k];assert v['word']==w
   line.append([w,int(v['keep_complete']),int(v['keep_unexpected']),int(k in marks),round(float(v['complete']),2),round(float(v['unexpected']),2)])
  pages.setdefault(r.p,[]).append([r.line,line,r.cuts])
 data[b]=pages
 for m,name in [(1,'complete'),(2,'unexpected')]:
  with (D/(b+'-'+name+'.txt')).open('w') as f:
   for p,lines in pages.items():
    for i,words,cuts in lines:
     print(p+'.'+str(i),' '.join((w[0] if w[m] or w[0]=='?' else '·')+(' |' if j<len(cuts) and cuts[j]!='.' else '') for j,w in enumerate(words)),file=f)
html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Войнич · сокращённый текст</title>
<style>body{margin:auto;max-width:1060px;padding:2vw;background:#faf8f1;color:#293d3b;font:16px/1.6 system-ui}h1{font:36px Georgia;margin:14px 0}header{position:sticky;top:0;background:#faf8f1;padding:10px 0;border-bottom:1px solid #b5c5b9}select,button{font:inherit;background:white;color:#214a45;padding:5px;border:1px solid #cdd2c8;border-radius:5px;margin:3px;cursor:pointer}article{display:flex;border-bottom:1px solid #deddd3;padding:6px 0;align-items:baseline}small{min-width:42px;color:#72746d}span{font:17px/1.8 monospace;color:#848787}b{color:#006952;background:#dbede2;border-radius:3px;padding:2px}mark{background:#ffdf92;padding:2px}#links button{font:15px monospace}#links button.active{background:#ffdf92}#info{font-size:14px}main{padding-bottom:50vh}</style>
<h1>Войнич · сокращённый текст</h1>
Выберите пару, чтобы перейти к её первому появлению. Повторный щелчок покажет второе. Слова между ними в рукописи сохраняются.
<div id="links"></div>
<header><select id="book"><option>ZL</option><option>IT</option></select><select id="page"></select>
<select id="mode"><option value="2">Неожиданные в контексте</option><option value="1">Самые трудные для модели</option></select>
<label><input type="checkbox" id="hide" checked> Скрыть остальные</label>
<div id="info"></div></header>
<p><b>Отобрано</b> · <mark>Входит в одну из шести общих пар</mark> · ? не прочитано · | граница участка</p>
<main id="text"></main>
<script>const data=DATA,common=PAIRS;
const el=k=>document.getElementById(k),B=el('book'),P=el('page'),M=el('mode'),H=el('hide');let selected=-1,which=0;
function draw(){let m=+M.value,n=0,k=0;el('text').replaceChildren();for(let [l,words,cuts] of data[B.value][P.value]){
let a=document.createElement('article');a.id='l'+l;let s=document.createElement('span');a.innerHTML='<small>'+l+'</small>';a.append(s);
words.forEach((v,j)=>{if(v[0]!='?')n++;k+=v[m];let t=document.createElement(v[m]?(m===2&&v[3]?'mark':'b'):'span');t.textContent=v[m]||!H.checked||v[0]=='?'?v[0]:'·';t.title=P.value+'.'+l+'.w'+(j+1)+'  '+v[0]+'   '+v[4]+' бит, Δ '+v[5];s.append(t,cuts[j]&&cuts[j]!='.'?' | ':' ')});el('text').append(a)}
el('info').textContent=P.value+' · сохранено '+k+' из '+n+' читаемых слов. Номер и оценка доступны при наведении.'}
function jump(i,step){which=selected==i?(which+step)%2:0;selected=i;M.value='2';let [p,l]=common[i][B.value].split(' / ')[which].split('.');P.value=p;draw();el('l'+l).scrollIntoView({block:'center'});Array.from(el('links').children).forEach((b,j)=>b.classList.toggle('active',i==j))}
function pages(){let prev=P.value||'f31r';P.replaceChildren(...Object.keys(data[B.value]).map(p=>new Option(p,p)));P.value=prev in data[B.value]?prev:'f31r';if(selected>=0)jump(selected,0);else draw()}
common.forEach((v,i)=>{let b=document.createElement('button');b.textContent=v.text;b.onclick=()=>jump(i,1);el('links').append(b)})
B.onchange=pages;P.onchange=()=>{selected=-1;Array.from(el('links').children).forEach(b=>b.classList.remove('active'));draw();window.scrollTo(0,0)};M.onchange=H.onchange=draw;pages()</script></html>"""
(D/'reader.html').write_text(html.replace('=DATA,common=PAIRS','='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+',common='+json.dumps(common)))
