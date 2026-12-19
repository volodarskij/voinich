import csv,json,base64
from pathlib import Path
root=Path(__file__).resolve().parent
def table(name):
    with (root/(name+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
pages=['f113r','f113v','f114r','f114v']
imgs={p:base64.b64encode((root.parent/'stage29/images'/f'{1006270+i}.jpg').read_bytes()).decode() for i,p in enumerate(pages)}
html="""<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Войнич · 113–114</title>
<style>body{margin:3vw auto;padding:0 3vw;max-width:1120px;background:#faf6ed;color:#262d32;font:17px/1.5 system-ui}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:15px}article{display:flex;position:relative;background:#efe8d9}img{width:72%;display:block;cursor:zoom-in}aside{width:28%;position:relative}button,select{cursor:pointer;background:white;border:1px solid #afa593;border-radius:4px;padding:5px;font:inherit}aside button{position:absolute;width:100%;left:0;transform:translateY(-50%);padding:0;font:10px/1 monospace;text-align:left;background:none;border:0;white-space:nowrap}aside button:hover,.active{background:#ffdf89}b{color:#ac3818}i{color:#116b76;font-style:normal}footer{position:sticky;bottom:0;background:#fffdf7;padding:12px;border-top:3px solid #304743}dialog{max-width:92vw;padding:4px}dialog img{width:100%;cursor:zoom-out}small{display:block}h1{margin-bottom:0}</style>
<h1>Войнич · листы 113 и 114</h1>
<p>Выберите строку возле скана. Каждый квадрат показывает начало слова после уверенного пробела внутри строки. <b>■ da…</b> или <i>■ a…</i>. Нажмите на скан для увеличения.</p>
Транскрипция <select id=book><option>ZL<option>IT</select> Примеры <button onclick="pick('f114v',21)">otcheodaiin</button> <button onclick="pick('f113v',37)">★ 36 → 38</button> <button onclick="pick('f113v',44)">★ 42 → 45</button>
<main></main><p>Доли под сканами показывают долю da… среди двух вариантов до строки 22 включительно и далее. Высота рассчитана по координатам строк Voynich Explorer. Приведены строки P0/P1. Знак ? отмечает неопределённое чтение.</p>
<footer></footer><dialog onclick="this.close()"><img alt="Увеличенный скан"></dialog>
<script>const [imgs,lines,events]=DATA;
const q=s=>document.querySelector(s),book=q('#book'),rows=()=>lines.filter(r=>r.book==book.value);
let page='f114v',num=21;
function pick(p,n){
 page=p;num=n;
 const row=rows().find(r=>r.page==p&&r.line==n);
 document.querySelectorAll('aside button').forEach(b=>b.classList.toggle('active',b.id==p+'-'+n));
 const e=events.filter(r=>r.book==book.value&&r.page==p&&r.line==n);
 q('footer').innerHTML='<strong>'+p+'.'+n+' · '+book.value+'</strong>　'+(row?.words||'—')+'<small>Выбор a / da　'+(e.map(r=>'№'+r.word+' '+(+r.actual?'d':'')+r.base+(r.actual==r.vertical?' ✓':' ×')).join('　')||'—')+'　·　✓ совпадает с правилом высоты, × исключение</small>';
}
function render(){
 q('main').innerHTML=Object.keys(imgs).map(p=>{
 const a=rows().filter(r=>r.page==p);
 const ratio=v=>{let s=a.filter(r=>(+r.line<=22)==v).map(r=>r.D).join('');return s.replaceAll('0','').length+'/'+s.length};
 return '<section><h3>'+p+'</h3><article><img alt="'+p+'" src="data:image/jpeg;base64,'+imgs[p]+'"><aside>'+a.map(r=>'<button id="'+p+'-'+r.line+'" style="top:'+100*r.height+'%" onclick="pick(\''+p+'\','+r.line+')">'+r.line.padStart(2,'0')+' '+[...r.D].map(d=>+d?'<b>■</b>':'<i>■</i>').join('')+'</button>').join('')+'</aside></article>'+ratio(true)+' → '+ratio(false)+'</section>'
 }).join('');
 document.querySelectorAll('article img').forEach(im=>im.onclick=()=>{q('dialog img').src=im.src;q('dialog').showModal()});
 pick(page,num)
}
book.onchange=render;render()</script></html>"""
(root/'report.html').write_text(html.replace('DATA',json.dumps([imgs,table('lines'),table('reading')])).replace("pick(''+p+'',","pick(&quot;'+p+'&quot;,"))
