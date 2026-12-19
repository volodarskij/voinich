'use strict';
const D=JSON.parse(document.getElementById('data').textContent);
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const root=$('#content'), pageNames=Object.keys(D.pages), R=D.rows.slice();
const byId=new Map(R.map((r,j)=>[r[0],j]));
const pageOf=r=>r[0].split('.')[0];
const group=Object.fromEntries(pageNames.map(p=>[p,[]]));
const atlas='../../Два_ключа.html';
const dial='../../Кольцо_57.html';
const seven='../../Семь_подписей.html';
function toSeven(name,wi=-1){
 const [pg,row]=name.split('.'),n=+row;
 if(pg==='f67r2')return seven+(n<=71?'#page/'+name:'#rim');
 if(pg==='f67v1')return seven+'#rays/'+(n<=6?n+13:n<=12?n+15:n);
 if(pg==='f67r1'&&n>=8&&n<=19||pg==='f68r3'&&n<=22)return seven+'#stars/'+name+(wi>=0?'/'+(wi+1):'');
 if(['f73v.27','f72r2.9','f72r2.11','f72v1.16'].includes(name))return seven+'#test';
 return ''
}
for(let j=0;j<R.length;j++){
 const [id,kind,z,i,base,words]=R[j],extra=D.upright[id];
 if(extra)R[j]=[id,kind,z,i,extra[1],words.map(([a,b],k)=>[a,b,extra[2][k]])];
}
for(const [id,n,...box] of D.patch){
 const j=byId.get(id),[address,kind,z,i,base,words]=R[j];
 const fixes=words.map((v,k)=>k===n-1?[v[0],v[1],box]:v);
 R[j]=[address,kind,z,i,D.extents[id]||base,fixes];
}
R.forEach(r=>group[pageOf(r)].push(r));
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const num=n=>(+n).toLocaleString('ru-RU');
const pageId=address=>address.split('.')[0];
const choices=(labels,value,values=labels)=>labels.map((t,i)=>`<option value="${esc(values[i])}" ${String(values[i])===String(value)?'selected':''}>${esc(t)}</option>`).join('');
const go=(addr,label=addr)=>`<a class="locus" href="#text/${addr}">${esc(label)}</a>`;
const tagMap={C:'ch',S:'sh',K:'ckh',P:'cph',T:'cth',F:'cfh'};
const clk=(s,f)=>{const a=$(s);if(a)a.onclick=f};
const change=(s,f)=>{const a=$(s);if(a)a.onchange=f};
const bar=(id,records,value)=>`<div class="pills" id="${id}">${records.map(([k,label])=>`<button type="button" value="${esc(k)}" aria-pressed="${k===value}">${esc(label)}</button>`).join('')}</div>`;
const banner=(a,b)=>`<h2>${a}</h2><p class="lead">${b}</p>`;
const fpic=id=>D.ms[id]||D.files[+id<1000?1006000+(+id):+id];
const original=(id,label='Весь снимок')=>`<a href="${esc(fpic(id)[0])}" target="_blank" rel="noopener">${label} ↗</a>`;
function crop(c,alt,ratio=3,cls=''){
 const [id,x,y,angle,span]=c;
 const [path]=fpic(id);
 return `<div class="crop ${cls}" style="--ratio:${ratio}" data-width="${span}" data-x="${x}" data-y="${y}" data-angle="${angle}"><img width="${fpic(id)[1]}" alt="${esc(alt)}" src="${esc(path)}" draggable="false"></div>`;
}
function failed(el){
 const dest=el.parentElement;
 if(!dest||dest.querySelector('.err'))return;
 const warn=document.createElement('span');warn.className='err';warn.textContent='Снимок недоступен. Откройте страницу из полной папки с файлами.';dest.append(warn);
}
function initImages(){
 $$('.crop img,.page-img img').forEach(el=>{el.onerror=()=>failed(el);if(el.complete&&!el.naturalWidth)failed(el)});
 resizePics();
}
let zoomPage=null;
function resizePics(){
 $$('.crop').forEach(el=>{
  const c=el.dataset;
  el.querySelector('img').style.transform=`scale(${el.clientWidth/+c.width}) ${el.classList.contains('reflect')?'scaleX(-1) ':''}rotate(${c.angle}deg) translate(${-c.x}px,${-c.y}px)`;
 });
 if(zoomPage)zoomPage();
}
window.addEventListener('resize',resizePics);
window.addEventListener('beforeprint',resizePics);
window.addEventListener('afterprint',resizePics);
function switchBar(id,cb){$$('#'+id+' button').forEach(btn=>btn.onclick=()=>cb(btn.value))}
function setHash(next,replace=false,up=false){
 if(replace)history.replaceState(null,'','#'+next);
 else if(location.hash!=='#'+next)history.pushState(null,'','#'+next);
 draw(up);
}
function nextButton(label,cmd,disabled=false,extra=''){
 return `<button type="button" id="${cmd}" ${disabled?'disabled':''} ${extra}>${label}</button>`;
}
function trace(codes,key,other=''){
 return `<div class="graphemic">${[...codes].map((c,i)=>{
    const y=key[c]??'?';
    return `<span class="chip ${!y?'mute':''} ${other&&other[i]!==c?'diff':''}"><i>${esc(tagMap[c]||c)}</i><b>${esc(y.toUpperCase()||'·')}</b></span>`;
 }).join('')}</div>`;
}
const instructions=`<details><summary>Как читать условные знаки</summary><p class="small">EVA обозначает начертания. Звучание букв и смысл слов неизвестны. Пробел разделяет группы. Запятая обозначает сомнительный пробел, косая черта передаёт разрыв у рисунка, две черты — разрыв со смещением строки. Знак <code>?</code> отмечает неразобранное место, <code>[a:b]</code> показывает варианты, а <code>{…}</code> указывает на связанные начертания. Знак <code>@</code> с номером обозначает редкую форму. Редакторские комментарии убраны.</p><p class="small">ZL — Рене Зандберген и Габриэль Ландини. IT — Такэси Такахаси. Обе версии описывают один и тот же оригинал. <a href="#about">Подробнее о разметке</a></p></details>`;
const authors={U:'Хорхе Столфи',V:'Джон Гроув',F:'Первая исследовательская группа Фридмана',C:'Кёрриер и дополнения',G:'Второй вариант F',T:'Джон Тилтман',L:'Дон Латам',R:'Майк Роу',K:'Карл Клюге по копиям Петерсена',J:'Джим Ридс',D:'Второй вариант C',I:'Второй вариант J',Q:'Второй вариант K',Z:'Рене Зандберген',N:'Габриэль Ландини',P:'Теодор Петерсен',X:'Денис Мардл',RF:'Сводная запись по ZL и GC',CD:'Кёрриер и Д’Империо · алфавит Currier',GC:'Глен Кластон · алфавит v101'};
let historyOpen=false;
function collation(name,cur){
 const [both,more]=D.stable[name],alt=D.history[name]||[],shift=D.shift[name];
 const texts=alt.filter(([k])=>k.length===1),auto=alt.filter(([k])=>k.length>1);
 const note=shift?({rotation:'Старая нумерация начинает обход круга с другого места.',renumbered:'Старый номер '+shift[0]+'. Место выверено по записи Такахаси.',address:'Старый адрес сопоставлен по номеру. Строки H для сверки нет.',modified:'В старой версии различается и строка Такахаси. Номер сопоставлен по адресу.'}[shift[1]]):'';
 function line([k,s]){return '<div class="arch"><span class="tiny"><b>'+esc(k)+'</b> · '+esc(authors[k]||k)+'</span><div class="eva">'+esc(s)+'</div></div>'}
 return '<details id="more" '+(historyOpen?'open':'')+'><summary>Совпадения и другие чтения</summary><div class="column">'+
 '<div><span class="small strong">Что совпало в ZL и IT</span><div class="eva agreed">'+(cur[2]&&cur[3]?esc(both):'Сверка недоступна')+'</div></div>'+
 (more?'<div><span class="small strong">После сверки со Столфи или Гроувом</span><div class="eva agreed">'+esc(more)+'</div></div>':'')+
 '<p class="tiny">Точка заменяет группу ZL, для которой нет однозначного совпадения. Это не число потерянных букв. Для дополнительной сверки учтены все доступные здесь чтения U и V с проверенной привязкой. <a href="agreed.txt">Скачать совпадения</a></p>'+
 (texts.length?'<div><h4>Архив Ландини и Столфи</h4><p class="tiny">'+esc(note)+' Исходная версия H вошла в IT. Пробелы показаны для удобства чтения.</p>'+texts.map(line).join('')+'</div>':'')+
 (auto.length?'<div><h4>Другие системы записи</h4>'+auto.map(line).join('')+'</div>':'')+
 '<p class="tiny">В разных системах одинаковые латинские буквы могут означать разные начертания. RF создан автоматически. У ряда версий общие источники. <a href="#about">Как устроена сверка</a></p></div></details>';
}

let lookup='',results=[],selected=-1,viewMode='line';
function getText(r){return (r[2]+' '+r[3]).toLowerCase()}
function enterText(token,wn){
 const requested=token||'f1r.1';
 const ix=byId.has(requested)?byId.get(requested):byId.get(group[requested]?.[0]?.[0]||'f1r.1');
 const cur=R[ix],name=cur[0],pg=pageOf(cur),numPage=pageNames.indexOf(pg);
 const upright=D.upright[name];
 const picId=D.pages[pg],[path,W,H,svc]=fpic(picId),coords=cur[4],words=cur[5];
 let wi=(+wn>=1&&words[+wn-1]?.[2])?+wn-1:-1;
 if(wi>=0)viewMode='word';
 else if(viewMode==='word')viewMode='line';
 if(!coords&&wi<0)viewMode='full';
 let active=wi<0?coords:words[wi][2];
 let zoom=1,shift=[0,0],screen={};
 let place=results.indexOf(ix);selected=place;
 root.innerHTML=`<div class="spread"><div><strong>Две транслитерации</strong><span class="small"> · Буквы EVA передают форму знаков. Подтверждённого перевода основного письма нет.</span></div><a href="#months/f70v2" class="small">Что удалось прочитать →</a></div>
 <form id="searchbar" role="search" class="controls searchline">
 <select aria-label="Страница рукописи" id="page">${choices(pageNames,pg)}</select>
 <select aria-label="Адрес записи" id="line">${choices(group[pg].map(r=>r[0]),name)}</select>
 <input type="search" id="query" placeholder="Например, daiin или f73v.5" aria-label="Фрагмент EVA или адрес" value="${esc(lookup)}">
 <button class="primary" type="submit">Найти</button>
 <div class="search-nav" id="found" ${lookup?'':'hidden'}><span id="status" role="status" class="small">${results.length?(place<0?'Записей '+num(results.length):num(place+1)+' из '+num(results.length)):'Совпадений нет'}</span>
 ${nextButton('↑','prevRes',!results.length,'aria-label="Предыдущий результат"')}${nextButton('↓','nextRes',!results.length,'aria-label="Следующий результат"')}${nextButton('Сброс','clear')}</div></form>
 <div class="folio">
 <div class="column sticky">
 <figure><div id="scan" class="page-img" aria-label="Выберите ближайший фрагмент на снимке"><img alt="Оригинал MS 408, ${pg}" width="${W}" height="${H}" draggable="false" src="${esc(path)}"><span class="focusrect" id="rect"></span></div>
 <figcaption class="spread"><span>${go(name)} <span id="what"></span></span><span>${original(picId)} · <a target="_blank" rel="noopener" href="${svc}/full/full/0/default.jpg">Йель ↗</a></span></figcaption></figure>
 <div class="row">${nextButton('Лист','wholePage')}${nextButton('Запись','thisLine',!coords)}${nextButton('−','zoomOut',false,'aria-label="Уменьшить"')}${nextButton('+','zoomIn',false,'aria-label="Увеличить"')}<span id="zoomReadout" class="tiny"></span></div>
 <p class="tiny">${coords?'Нажмите на текст на пергамене или выберите группу в списке. Рамка показывает примерное место по разметке.':'Для этой записи нет надёжной рамки. Показан лист целиком.'} Снимок № ${picId}.</p>
 </div>
 <div class="column">
 <article class="paper chosen" id="text-panel">
 <div class="spread"><div class="cap">${name} · ${esc(kind(cur[1]))}</div><div class="row">${nextButton('←','back',ix===0,'aria-label="Предыдущая запись"')}${nextButton('→','forward',ix===R.length-1,'aria-label="Следующая запись"')}</div></div>
 ${upright?`<figure class="labelpic">${crop(upright[0],'Подпись '+name+' под углом для чтения',2.5)}<figcaption class="tiny">Поворот для чтения · <a href="${atlas}#label/${name}">В атласе 299 подписей ↗</a></figcaption></figure>`:''}
 <figure id="reading-window" class="labelpic" hidden></figure>
 <div class="lines">${lineOutput('ZL',cur[2])}${lineOutput('IT',cur[3])}</div>
 <div class="rule"></div>
 <div class="spread"><span class="small strong">Группы по ZL</span><span class="tiny" id="selectedWord"></span></div>
 <div class="tags">${words.map(([z,it,box],j)=>box?`<button type="button" data-word="${j}" aria-label="Группа ${j+1}, ${esc(z)}">${esc(z||'?')}</button>`:`<span title="Нет координат">${esc(z||'?')}</span>`).join('')||'<span>Разметки для групп нет</span>'}</div>
 <p class="tiny">В списке показан один нормализованный вариант ZL. Разночтения сохранены выше.${upright?' Положение подписи уточнено по фотографии. Границы групп приблизительны.':''}</p>
 ${pg==='f57v'?`<a href="${dial}${name==='f57v.3'?'#sign/'+(wi+1||9):''}">Четыре ряда и снимки всех знаков f57v ↗</a>`:''}
 ${toSeven(name)?`<a id="seven-place" class="small" href="${toSeven(name,wi)}">Открыть в атласе «Семь подписей» ↗</a>`:''}
 ${name==='f57v.3'||pg==='f66r'&&+name.split('.')[1]<=44||['f15v.1','f32r.2'].includes(name)?`<a class="small" href="#traces${name==='f15v.1'?'/cards/S97/yes':name==='f32r.2'?'/cards/S47/yes':''}">Сравнить развилку →</a>`:''}
 ${D.quires.some(r=>r.folio===pg)?`<a class="small" href="#numbers/${pg}">Посмотреть номер тетради →</a>`:''}
 <div class="row small" id="formLinks">${formLinks(name)}</div>
 ${collation(name,cur)}
 <a class="small" href="#work/${name}">Применить таблицу подстановки к этой записи →</a>
 ${instructions}</article>
 <div class="spread"><h3>${pg}</h3><span class="small">${numPage+1} из ${pageNames.length} · ${group[pg].length} зап.</span></div>
 <div class="list" aria-label="Записи листа" id="rowlist">${group[pg].map(r=>`<a href="#text/${r[0]}" class="${r===cur?'current':''}" ${r===cur?'aria-current="true"':''}><span class="locus">${r[0]}</span><span class="eva">${marked(r[2]||r[3])}</span></a>`).join('')}</div>
 <div class="spread small">${numPage>0?go(group[pageNames[numPage-1]][0][0],'← '+pageNames[numPage-1]):'<span></span>'}${numPage<pageNames.length-1?go(group[pageNames[numPage+1]][0][0],pageNames[numPage+1]+' →'):''}</div>
 <div class="taglist"><span class="tiny">Перейти к</span>${['f1r.1','f57v.3','f67r1.8','f69v.14','f71v.13','f73v.5','fRos.1','f116v.1'].filter(a=>byId.has(a)).map(a=>go(a)).join(' ')}</div>
 </div></div>`;
 function marked(text){
  if(!lookup||!text)return esc(text);
  let b=0,pos,out='',s=text.toLowerCase(),q=lookup.toLowerCase();
  while((pos=s.indexOf(q,b))!==-1){
   out+=esc(text.slice(b,pos))+'<mark>'+esc(text.slice(pos,pos+q.length))+'</mark>';b=pos+q.length;
  }
  return out+esc(text.slice(b));
 }
 function lineOutput(title,val){return `<div class="line ${title==='IT'?'alt':''}"><b>${title}</b><span class="eva">${val?marked(val):'—'}</span></div>`}
 const archive=$('#more');archive.ontoggle=()=>{if(archive.isConnected)historyOpen=archive.open};
 const stage=$('#scan'),img=$('#scan img'),rect=$('#rect');
 function show(){
  const m=active&&viewMode!=='full'?active:[0,0,W,H];
  const w=stage.clientWidth,h=stage.clientHeight;
  const f=viewMode==='full'?1:viewMode==='word'?1.85:1.13;
  let scale=Math.min(w/Math.max(1,m[2]-m[0])/f,h/Math.max(1,m[3]-m[1])/f)*zoom;
  if(viewMode==='word')scale=Math.min(3.2*zoom,scale);
  let left=w/2-(m[0]+m[2])*scale/2+shift[0],top=h/2-(m[1]+m[3])*scale/2+shift[1];
  if(!shift[0])left=scale*W>=w?Math.min(0,Math.max(w-scale*W,left)):left;
  if(!shift[1])top=scale*H>=h?Math.min(0,Math.max(h-scale*H,top)):top;
  img.style.transform=`translate(${left}px,${top}px) scale(${scale})`;
  screen={scale,left,top};rect.hidden=!active;
  rect.classList.toggle('word',wi>=0);
  if(active)Object.assign(rect.style,{left:(left+active[0]*scale-3)+'px',top:(top+active[1]*scale-3)+'px',width:((active[2]-active[0])*scale+6)+'px',height:((active[3]-active[1])*scale+6)+'px'});
  $('#zoomReadout').textContent=Math.round(100*scale)+' %';
  $('#what').textContent=wi>=0?' · группа '+(wi+1):coords?' · вся запись':' · без координат';
  $('#wholePage').setAttribute('aria-pressed',String(viewMode==='full'));
  $('#thisLine').setAttribute('aria-pressed',String(viewMode==='line'));
  $$('.tags button').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.word===wi)));
  $('#selectedWord').textContent=wi<0?'':`${wi+1} / ${words.length} · ${words[wi][0]}`;
 }
 zoomPage=show;
 function showWindow(){
  const place=$('#reading-window');
  if($('#seven-place'))$('#seven-place').setAttribute('href',toSeven(name,wi));
  const one=wi<0?null:D.fragments[name+'/'+(wi+1)];
  const view=one||D.windows[name];
  if(!view){place.hidden=true;place.innerHTML='';return}
  const [id,x,y,angle,width,height]=view;
  const span=Math.max(width*1.14,height*1.95,110);
  const aspect=Math.min(5,span/(height*1.14));
  const fragment=one?'Группа '+(wi+1):'Вся надпись';
  place.hidden=false;
  place.innerHTML=crop([id,x,y,angle,span],fragment+' на фото '+name,aspect)+'<figcaption class="tiny">'+fragment+' · '+(angle?'поворот для чтения':'увеличение')+'</figcaption>';
  place.querySelector('img').onerror=e=>failed(e.target);
  resizePics();
 }
 showWindow();
 function focus(i,mode){
  wi=i;active=wi<0?coords:words[wi][2];zoom=1;shift=[0,0];viewMode=mode;
  history.replaceState(null,'','#text/'+name+(wi>=0?'/'+(wi+1):''));show();showWindow();
 }
 $$('.tags button').forEach(b=>b.onclick=()=>focus(+b.dataset.word,'word'));
 clk('#wholePage',()=>focus(-1,'full'));clk('#thisLine',()=>focus(-1,'line'));
 clk('#zoomIn',()=>{zoom=Math.min(14,zoom*1.35);show()});clk('#zoomOut',()=>{zoom=Math.max(.08,zoom/1.35);show()});
 const toLine=i=>{if(R[i])setHash('text/'+R[i][0],false,false)};
 clk('#back',()=>toLine(ix-1));clk('#forward',()=>toLine(ix+1));
 change('#page',e=>setHash('text/'+group[e.target.value][0][0]));
 change('#line',e=>setHash('text/'+e.target.value));
 function find(){
    lookup=$('#query').value.trim();results=[];
    if(!lookup)return setHash('text/'+name,true);
    let addr=lookup.toLowerCase().replace(/^([0-9])/,'f$1').replace(/^fros/,'fRos');
    if(byId.has(addr)||group[addr]){lookup='';return setHash('text/'+addr)}
    const q=lookup.toLowerCase();R.forEach((r,j)=>{if(r[2].toLowerCase().includes(q)||r[3].toLowerCase().includes(q))results.push(j)});
    setHash('text/'+(results.length?R[results[0]][0]:name),!results.length);
    if(!results.length)$('#query').focus();
 }
 $('#searchbar').onsubmit=e=>{e.preventDefault();find()};
 $('#query').onsearch=e=>{if(!e.target.value && lookup)find()};
 clk('#clear',()=>{$('#query').value='';find()});
 clk('#prevRes',()=>toLine(results[place<0?results.length-1:(place+results.length-1)%results.length]));
 clk('#nextRes',()=>toLine(results[(place+1)%results.length]));
 const inner=$('#rowlist'),act=inner.querySelector('.current');
 inner.scrollTop=Math.max(0,act.getBoundingClientRect().top-inner.getBoundingClientRect().top-inner.clientHeight*.3);
 if(wi>=0){const t=$('.tags'),u=t.querySelector(`[data-word="${wi}"]`);if(u)t.scrollTop+=u.getBoundingClientRect().top-t.getBoundingClientRect().top-4}
 const hit=ev=>{
  let b=stage.getBoundingClientRect(),x=(ev.clientX-b.left-screen.left)/screen.scale,y=(ev.clientY-b.top-screen.top)/screen.scale;
  const close=(box)=>{const [l,t,r,d]=box;return Math.hypot(Math.max(0,l-x,x-r),Math.max(0,t-y,y-d))+.0002*(r-l)*(d-t)};
  let best=Infinity,dest=null,word;
  for(let page of pageNames)if(D.pages[page]===picId)for(let r of group[page]){
   for(let j=0;j<r[5].length;j++){
    const box=r[5][j][2];if(!box)continue;
    let score=close(box);if(score<best){best=score;dest=r;word=j}
   }
  }
  if(!dest||best>Math.max(80,16/screen.scale))return;
  if(dest===cur)focus(word,'word');
  else setHash('text/'+dest[0]+'/'+(word+1));
 };
 let drag=null;
 stage.onpointerdown=e=>{if(e.pointerType==='touch'||e.button!==0)return;drag=[e.clientX,e.clientY,...shift];stage.setPointerCapture(e.pointerId)};
 stage.onpointermove=e=>{if(drag){shift=[drag[2]+e.clientX-drag[0],drag[3]+e.clientY-drag[1]];show()}};
 stage.onpointercancel=()=>{drag=null};
 stage.onpointerup=e=>{const a=drag;drag=null;if(!a||Math.hypot(a[0]-e.clientX,a[1]-e.clientY)<4)hit(e)};
}
function kind(k){return ({C:'круговая строка',L:'подпись',R:'радиальная запись',P:'строка текста'})[k[1]]||'запись'}


function months(token){
 const which=Math.max(0,D.cal.findIndex(a=>a[0]===token)),a=D.cal[which],pg=a[0];
 const [p,sign,txt,ru,id,x,y,width,nx,ny,nwidth,note]=a;
 const idx=D.sig[which];
 const context=`На ${pg} изображён знак «${sign}»`;
 const adj=i=>D.cal[(i+12)%12][0];
 root.innerHTML=`${banner('Двенадцать приписок','На зодиакальных рисунках кто-то позднее подписал месяцы латинскими буквами. Десять названий идут от марта до декабря. Овен и Телец изображены дважды.')}
 <div class="gallery">
  <div class="month-ul">${D.cal.map(([page,s,h,m])=>`<a href="#months/${page}" ${pg===page?'aria-current="true"':''}><span class="locus">${page}</span><b>${s}</b><span>${m}</span></a>`).join('')}</div>
  <figure>${crop([id,x,y,0,width],context,1)}
  <figcaption class="spread">${go(group[p][0][0],p+' · к записям')} ${original(id)}</figcaption></figure>
  <div class="column">
   <div class="spread"><h3>${sign} · ${ru}</h3><span class="small">${which+1} / 12</span></div>
   <div class="inscription" lang="fr">${txt}</div>
   ${crop([id,nx,ny,0,nwidth],'Помета на '+pg,2.1)}
   <p>${note}</p>
   <a class="small" href="${atlas}#panel/${pg}">Посмотреть подписи у звёзд этого рисунка ↗</a>
   <div class="spread galctl"><a class="button action" href="#months/${adj(which-1)}">← Назад</a><a class="button action" href="#months/${adj(which+1)}">Вперёд →</a></div>
  </div>
 </div>
 ${[1,2].includes(which)?aprilNotes():''}
 <div class="section-head"><h3>Что значат эти подписи</h3></div>
 <div class="duo"><p>Чтения приведены по <a href="https://www.voynich.nu/writing.html" target="_blank" rel="noopener">таблице Рене Зандбергена</a>. Скобки передают предполагаемое раскрытие сокращений. Язык помет обсуждается. По ним нельзя установить язык более раннего текста.</p>
 <div class="hint">Можно ли найти те же месяцы в основном письме? Для этой проверки взяли упрощённую запись <code>${D.targets[idx]}</code>. <a href="#key/0/IT/${pg}">Посмотреть на ${pg} →</a></div></div>`;
}
const who={IT:'Такахаси',ZL:'Зандберген и Ландини'};
const headMonths=['мар','апр','май','июн','июл','авг','сен','окт','ноя','дек'];
const filterTag=id=>Number.isInteger(+id)&&+id>=0&&+id<28?+id:0;
const decorate=s=>esc(s).replace(/\[([^\]]+)\]/g,'<mark>$1</mark>').replaceAll('.',' · ');
function checkKey(t,v,pg,label){
 const id=filterTag(t),ed=v==='ZL'?'ZL':'IT',i=D.cal.findIndex(a=>a[0]===pg),ix=i>=0?i:2;
 pg=D.cal[ix][0];const ixMonth=D.sig[ix],key=D.table[id];
 const r=D.score.find(x=>+x.table===id&&x.ed===ed);
 const hits=D.hits.filter(x=>x[0]===id&&x[1]===ed);
 const expected=D.targets[ixMonth],here=hits.filter(x=>x[2]===pg);
 const target=label&&D.targets.includes(label)?label:expected;
 const selected=here.filter(x=>x[3]===target);
 const url=(page,tg='',kn=id,edit=ed)=>`key/${kn}/${edit}/${page}/${tg}`;
 const report=`<div class="wide"><table class="heat"><thead><tr><th>Лист</th><th>Рисунок</th>${headMonths.map(t=>`<th>${t}</th>`).join('')}</tr></thead><tbody>${D.cal.map(([p,s],j)=>`<tr class="${j===ix?'selected':''}"><td><a href="#${url(p)}" class="locus">${p}</a></td><td>${s}</td>${D.targets.map((a,ii)=>{
    const correct=ii===D.sig[j],n=hits.filter(x=>x[2]===p&&x[3]===a).length;
    return `<td class="${correct?(n?'yes':'required'):(n?'no':'empty')}"><a href="#${url(p,a)}" aria-label="${s}, ${headMonths[ii]}, совпадений ${n}" title="${p} · ${a}">${n||'·'}</a></td>`;
 }).join('')}</tr>`).join('')}</tbody></table></div>`;
 const pict=D.examples[ixMonth];
 const pictOk=pg===pageId(pict.locus)&&target===expected;
 const demo=key=>Object.keys(key).map(c=>`<span class="chip"><i>${esc(tagMap[c]||c)}</i><b>${key[c]}</b></span>`).join('');
 root.innerHTML=`${banner('Десять названий под одним ключом','Подберём одно правило для всей серии. Каждый знак EVA передаёт одну или две буквы. Границы слов можно пересекать, а границу между разными записями на листе — нельзя. Получившиеся варианты не дают надёжного перевода.')}
 <div class="spread"><div class="row"><label for="keyset" class="small">Подстановка</label>
 <select id="keyset">${choices(D.table.map((k,i)=>'Таблица '+(i+1)+' из 28'),id,D.table.map((_,i)=>i))}</select>
 ${bar('edition',[['IT','IT'],['ZL','ZL']],ed)}</div><a href="#key/0/IT/f71r">Первый пример</a></div>
 <div class="section-head"><h3>${pg} · ${D.cal[ix][1]} · ${D.cal[ix][3]}</h3><div class="row">
 <select aria-label="Рисунок" id="diagram">${choices(D.cal.map(a=>a[0]+' · '+a[1]),pg,D.cal.map(a=>a[0]))}</select>
 <select aria-label="Какое слово искать" id="target">${choices(D.targets,target)}</select></div></div>
 <div class="duo">
  <div class="column">
  ${pictOk?`<figure>${crop(D.cr[ixMonth],pict.locus+' · участок, выбранный для первой таблицы',3,'tight')}<figcaption class="spread"><span>Пример таблицы 1 по IT · ${go(pict.locus)}</span>${original(D.cr[ixMonth][0])}</figcaption></figure>
  <p class="eva">${decorate(pict.context)}</p>
  <p class="small">На снимке показано место из первого опыта. При смене таблицы или транслитерации найденные фрагменты могут меняться.</p>`:
  `<div class="pair"><figure>${crop([D.cal[ix][4],D.cal[ix][5],D.cal[ix][6],0,D.cal[ix][7]],'Рисунок '+pg,1)}</figure><div class="column">${crop([D.cal[ix][4],D.cal[ix][8],D.cal[ix][9],0,D.cal[ix][10]],'Помета',2)}<p class="inscription">${D.cal[ix][2]}</p><a href="#months/${pg}">Проверить приписку</a></div></div>`}
  </div>
  <div class="column">
   <div class="paper column">
    <div class="spread"><div class="cap">${ed} · таблица ${id+1}</div><span class="small">Поиск по всему рисунку</span></div>
    ${selected.length?`<div><div class="result">${target.toUpperCase()} ${target===expected?'':'· другой месяц'}</div><div class="small">Совпадений в основном письме · ${selected.length}</div></div>
    ${selected.slice(0,4).map(x=>`<div class="column"><div class="spread">${go(x[4])} <span class="eva">${decorate(x[5])}</span></div>${trace(x[7],key)}</div>`).join('')}${selected.length>4?'<span class="tiny">Показаны первые четыре места.</span>':''}`:
    `<p>Запись <b class="note">${target.toUpperCase()}</b> не получилась. Проверены и подписи, и строки на кругах.</p>`}
    <p class="small">Месяц с рисунка в принятой записи · <b>${expected.toUpperCase()}</b>. <a href="#months/${pg}">К самой надписи</a></p>
    <div class="taglist"><span class="tiny">Все находки на ${pg}</span>${D.targets.filter(x=>here.some(y=>y[3]===x)).map(x=>`<a class="${x===expected?'':'note'}" href="#${url(pg,x)}">${x}</a>`).join('')||'нет'}</div>
   </div>
   <div class="small">${ixMonth===1&&pg==='f71r'?'Здесь апрель зависит от последнего знака в <code>ockhe</code>. В ZL на этом месте <code>ockhh</code>.':ixMonth===2&&pg==='f71v'?'Для таблицы 1 май получается из середины <code>ofacfom</code>. В ZL это <code>ofaifom</code>.':'Две транслитерации могут по-разному делить или опознавать один и тот же штрих.'}</div>
  </div>
 </div>
 <details class="paper" style="margin-top:16px"><summary>Все замены этой таблицы</summary><div class="graphemic">${demo(key)}</div>
 <p class="small" style="margin-top:10px">Сверху единица EVA, снизу условное чтение. Внутри группы сочетания <code>ch sh ckh cth cph cfh</code> считаются цельными. В списке месяцев <code>j</code> приведено к <code>i</code>, <code>v</code> к <code>u</code>. Сентябрь задан как <code>septebr</code>, без <code>m</code>, с конечным <code>r</code>.</p></details>
 <div class="section-head"><h3>На всех двенадцати рисунках</h3><span class="small">${who[ed]} · таблица ${id+1}</span></div>
 <div class="thirds">${[[r.correct_pages+' / 12','рисунков с нужным месяцем'],[r.correct_spans,'совпадений с нужным месяцем'],[r.wrong_spans,'совпадений с чужим месяцем']].map(([n,k])=>`<div><span class="stats">${n}</span><p class="small">${k}</p></div>`).join('')}</div>
 <p class="small" style="margin:15px 0 7px">Цифры показывают число мест. Зелёный фон означает верный месяц, рыжий — другой. Пунктир показывает пропуск ожидаемого названия. Выберите ячейку, чтобы увидеть запись выше.</p>${report}
 <div class="section-head"><h3>Почему такой ключ приходится отвергнуть</h3></div>
 <div class="duo">
 <div class="column"><p>Для подбора достаточно одного из двух Овнов и одного из двух Тельцов. Четыре таблицы из 28 дают май дважды. Ни одна не даёт апрель на обоих Овнах. В удачных чтениях хотя бы один край названия проходит внутри группы знаков.</p><p>При перестановке десяти рисунков группы Овна и Тельца сохраняли целиком. В 36 из 199 перестановок та же процедура нашла все десять названий по IT.</p></div>
 <div class="finding"><strong>Один проверяемый изъян</strong><p>Для всех 28 таблиц <code>q</code> и <code>t</code> означают <code>br</code>. В основном тексте вне зодиака в IT они встречаются 10 522 раза. Даже по две выходные буквы на каждый знак дают не менее 33,68 сочетания <code>br</code> на тысячу букв. В <a href="https://universaldependencies.org/treebanks/fro_profiterole/index.html">старофранцузском корпусе</a> их 0,84.</p></div>
 </div>
 <details class="paper" style="margin-top:16px"><summary>Что меняют сокращения и стык круга</summary>
 <p>В этом разделе показаны все 28 таблиц, полученных при <code>septebr</code> за сентябрь. С разными раскрытиями скобок в сентябре, октябре и ноябре возможны 16 списков. Для каждого проверены обе транскрипции, два направления, два способа деления знаков и два варианта перехода через начало круга.</p>
 <p>Укоротив сентябрь до <code>septeb</code>, можно найти уже 260 таблиц по ZL. Разрешение перейти через начало кольца добавляет ещё четыре. Ни одна из них не воспроизводит все десять месяцев в IT. Во всех вариантах терпит неудачу проверка на двенадцати рисунках. Фиксированная замена <code>q</code> и <code>t</code> на <code>br</code> относится только к подбору с <code>septebr</code>.</p>
 <p class="small"><a href="spellings_lists.tsv">Написания</a> · <a href="spellings.tsv">Все постановки</a> · <a href="extra_maps.tsv">Таблицы ZL</a> · <a href="extra_summary.tsv">Сравнение версий</a></p></details>
 <div class="section-head"><h3>Проба на первой строке</h3>${go('f1r.1')}</div>
 ${crop([76,1475,485,0,2030],'Первая строка рукописи',6.9)}
 <div class="cardrow"><div class="small">Таблица ${id+1} · ${ed} · механический результат. Вопросительный знак означает неопределённое место.</div>
 <div class="eva">${esc(firstLine(key,ed))}</div><span class="note small">Прочесть связную фразу не удалось.</span><a class="small" href="#work/f1r.1/${id}">Открыть эту таблицу на другом отрывке →</a></div>`;
 change('#keyset',e=>setHash(url(pg,target,+e.target.value)));
 switchBar('edition',value=>setHash(url(pg,target,id,value)));
 change('#diagram',e=>setHash(url(e.target.value)));change('#target',e=>setHash(url(pg,e.target.value)));
}
function firstLine(key,ed){
 const s=R[0][ed==='IT'?3:2].replace(/\[[^\]]+\]/g,'?').replace(/ch|sh|c[kptf]h/g,m=>Object.keys(tagMap).find(k=>tagMap[k]===m));
 return [...s].map(c=>c===' '?' ':key[c]||'?').join('');
}


function leaf(v){
 const ed=v==='IT'?'IT':'ZL',oth=ed==='IT'?'ZL':'IT',key=D.paired.ZL;
 const rows=D.blocks.filter(r=>r.fitted==='ZL'&&r.test===ed),peers=D.blocks.filter(r=>r.fitted==='ZL'&&r.test===oth);
 const sample=(i)=>{
   const r=rows[i],other=peers[i],s=[...r.eva_forward].reverse().join(''),ref=[...other.eva_forward].reverse().join('');
   return `<article class="column"><div class="spread"><h3>${i?'Стрелец':'Скорпион'}</h3>${go(r.locus)}</div>
   <figure>${crop(D.figs[i],r.locus+' · оригинал',3.3)}<figcaption class="spread"><span>${ed} · <code>${r.eva_forward}</code></span>${original(D.figs[i][0])}</figcaption></figure>
   <div class="paper column"><div class="cap">Справа налево</div>
   ${trace(s,key,ref)}
   <div class="result">${r.output.toUpperCase()}</div>
   <div class="small">${i?'В слове <code>okegal</code> (ZL) или <code>okedal</code> (IT) спорный знак даёт G или R.':'В группе <code>qocheey</code> (ZL) или <code>qoiheey</code> (IT) на границе выбранного участка стоит <code>c</code> или <code>i</code>.'}</div>
   </div></article>`};
 root.innerHTML=`${banner('Скорпион и Стрелец','На обеих сторонах листа 73 можно получить два имени одной таблицей. Это пример подбора по известным рисункам. Переключите транслитерацию, сохранив каждую замену.')}
 <div class="spread"><div>${bar('var',[['ZL','ZL · Зандберген и Ландини'],['IT','IT · Такахаси']],ed)}</div><span class="tiny">Рыжим выделен спорный знак. Точка означает пропуск.</span></div>
 <div class="duo" style="margin-top:20px">${sample(0)}${sample(1)}</div>
 <div class="section-head"><h3>Откуда взялись эти написания</h3></div>
 <div class="duo">
 <div class="column"><p>В описании австрийской схемы около 1425 года <a href="https://ica.themorgan.org/manuscript/page/7/128487">MS M.722, f. 18r</a> указаны <code>SCORPIUS</code> и <code>SAGITARIUS</code> с одной <code>T</code>. Это исторический пример орфографии. Родство двух книг не установлено.</p>
 <p>Здесь каждый символ EVA берём отдельно, в том числе <code>c</code> и <code>h</code>. Читаем выбранные отрезки с конца. Знаки <code>a i o</code> пропускаем везде.</p>
 <div class="graphemic">${Object.keys(key).map(c=>`<span class="chip"><i>${c}</i><b>${key[c]||'·'}</b></span>`).join('')}</div></div>
 <div class="finding"><strong>Не получилось ни одного из восьми других названий</strong><p>Даже если разрешить подобрать все свободные значения заново, на рисунке Весов нет <code>LIBRA</code>. Остальные семь попыток также не удались.</p>
 <p style="margin-top:10px">При узком правиле с ZL в обратном порядке пара выпала только в нужном месте. Если заново выбирать разделение, направление и версию для каждого размещения, два исторических имени получаются в 21 из 90 размещений, включая правильное. Эти варианты отбирались в ходе поиска.</p></div>
 </div>
 <div class="section-head"><h3>Если написать две «Т»</h3>${go('f73v.5')}</div>
 <div class="duo"><figure>${crop(D.figs[2],'Два возможных y на f73v.5',3)}<figcaption>Другое место на том же круге. Слабый штрих перед чётким знаком допускает разные трактовки.</figcaption></figure>
 <div class="column"><p>Отдельная подстановка слева направо превращает <code>ikchyytedar</code> в <code>SAGITTARIUS</code>, а <code>ikchytedar</code> в <code>SAGITARIUS</code>. Здесь показано ещё одно правило.</p>
 ${trace(ed==='ZL'?'ikchyytedar':'ikchytedar',Object.fromEntries([...'ikchyytedar'].map((c,i)=>[c,'sagittarius'[i]])))}
 <p class="small">Совместить форму с двумя T и <code>SCORPIO</code> на противоположной стороне не удалось даже при возможности постоянно пропускать отдельные знаки.</p></div></div>`;
 switchBar('var',s=>setHash('leaf/'+s));
}
const ringData=[[1,1,'otaldy','f67r1.8','f70v2.17','Рыбы'],[6,9,'oteey dar','f67r1.13','f73r.22','Скорпион'],[9,10,'ykeeody','f67r1.16','f73v.18','Стрелец']];
function ringSVG(ph,dr){
 const mapped=i=>(ph+dr*(i-1)+12)%12+1;
 const xy=(k,r)=>[200+r*Math.sin((k-1)*Math.PI/6),200-r*Math.cos((k-1)*Math.PI/6)];
 const names=['Рыбы','Овен','Телец','Близнецы','Рак','Лев','Дева','Весы','Скорпион','Стрелец','—','—'];
 const points=(a,b,color,width)=>`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="${color}" stroke-width="${width}"/>`;
 let svg='<svg class="diagram" viewBox="0 0 400 400" role="img" aria-label="Считывание номеров радиальных надписей относительно зодиака"><circle cx="200" cy="200" r="141" fill="#faf8ef" stroke="#a49372"/><circle cx="200" cy="200" r="94" fill="none" stroke="#bfa986"/>';
 for(let a=1;a<=12;a++){
  const [x,y]=xy(a,168);
  const [u,v]=xy(mapped(a),113),w=ringData.some(r=>r[0]===a),ok=ringData.some(r=>r[0]===a&&r[1]===mapped(a));
  svg+=points(xy(a+.5,94),xy(a+.5,141),'#c4b498',1);
  svg+=`<text x="${x}" y="${y+4}" text-anchor="middle" class="${[1,9,10].includes(a)?'pick':''}">${names[a-1]}</text>`;
  if(w)svg+=`<circle cx="${u}" cy="${v}" r="16" stroke="${ok?'#0c6d63':'#ac5335'}" fill="${ok?'#bce3d6':'#ffebd4'}"/>`;
  svg+=`<text x="${u}" y="${v+5}" text-anchor="middle">${a}</text>`;
 }
 const matches=ringData.filter(r=>mapped(r[0])===r[1]).length;
 svg+=`<text text-anchor="middle" x="200" y="188" style="font:38px Georgia;fill:#8d3f25">${matches} / 3</text><text x="200" y="217" text-anchor="middle">совпало</text><text x="200" y="238" text-anchor="middle">${dr===1?'по часовой':'против часовой'}</text></svg>`;
 return svg;
}
function circle(rotation,sign){
 const ph=(+rotation>=0&&+rotation<12?Math.floor(+rotation):0),dr=sign==='rev'?-1:1;
 root.innerHTML=`${banner('Три повтора на разных листах','Три подписи из двенадцати на f67r1 целиком встречаются в зодиаке. Оба издания подтверждают совпадения после удаления пробелов. Можно ли по ним расположить знаки в календарном порядке?')}
 <div class="thirds">${ringData.map(([i,j,s,a,b,sign],k)=>`<article class="paper column">
  <div class="spread"><span class="cap">Луч ${i}</span>${go(a)}</div>
  ${crop(D.rays[k][0],a,2.45)}
  <div class="spread"><b class="eva">${s}</b><span>${sign}</span></div>
  ${crop(D.rays[k][1],b,2.7)}
  <div class="spread">${go(b)}<span class="tiny">${k===1?'Начало круговой строки':'Подпись'}</span></div></article>`).join('')}</div>
 <div class="section-head"><h3>Поверните круг</h3><span class="small">12 положений · 2 направления</span></div>
 <div class="duo"><div>${ringSVG(ph,dr)}</div><div class="column">
  <p>Числа обозначают места на f67r1 в порядке издания. Снаружи стоят знаки зодиака. Пропущены две позиции. Для одновременного совпадения нужны луч 1 напротив Рыб, луч 6 напротив Скорпиона и луч 9 напротив Стрельца.</p>
  <div class="row">${nextButton('← Поворот','left')}${nextButton('Поворот →','right')}${nextButton('Отразить','flip')}</div>
  <table><thead><tr><th>От луча до луча</th><th>По f67r1</th><th>По зодиаку</th></tr></thead><tbody><tr><td>1 и 6</td><td>5</td><td>4</td></tr><tr><td>1 и 9</td><td>4</td><td>3</td></tr><tr><td>6 и 9</td><td>3</td><td>1</td></tr></tbody></table>
  <p class="hint">Поворот и отражение сохраняют кратчайшее расстояние между двумя местами. У каждой пары оно разное на двух схемах. Поэтому совпадёт максимум одна подпись из трёх.</p>
  <p class="small">Схема проверяет равные деления и порядок записей. Она не воспроизводит углы рисунка с точностью до градуса.</p>
 </div></div>
 <div class="section-head"><h3>28 надписей на f69v</h3>${go('f69v.4','К началу ряда')}</div>
 <div class="lenses">${D.pipes.map((p,j)=>{
   const [a,v,n]=D.optics[j],pos=+a.split('.')[1]-3;
   return `<figure><div class="spread">${go(a)}<span class="tiny">${pos} / 28</span></div>
    ${crop(p,'Подпись '+a,2.38)}
    <figcaption class="eva">${pos===24?'oke[o:a]d':D.rad[pos-1].IT}</figcaption>
    <div class="detail">${crop(v,'Четвёртый знак '+a,1)}<span class="tiny"><b>${n} / 81</b><br>ответов «o»</span></div>
   </figure>`}).join('')}</div>
 <div class="duo" style="margin:14px 0">
 <p>У ${go('f69v.14')} и ${go('f69v.18')} одни и те же знаки. На местах 2 и 26 повторяется <code>okeody</code> при снятии пробелов. В обеих парах расстояние по короткой дуге составляет четыре шага. При непрерывном семидневном счёте это разные дни недели.</p>
 <p>На ${go('f69v.27')} у Такахаси, Гроува, Зандбергена и Ландини стоит <code>okeod</code>. Столфи прочёл <code>okead</code>. Кластон также отличил этот знак от двух других. Если считать все три надписи одинаковыми, их не удастся поместить в одну четверть длиной семь мест.</p></div>
 <div class="hint"><b>Что видно в четвёртом знаке</b><p>На исходной рамке три метода выбрали <code>o</code>. Под снимками показано, сколько раз основной метод сохранил этот ответ при 81 варианте рамки. Эти числа показывают чувствительность к координатам. Вероятность правильного чтения остаётся неизвестной.</p></div>
 <details><summary>Как проверены буквы a и o</summary>
 <p>Линейный классификатор обучен на 24 694 образцах других почерков без подсказки следующей буквы. На 316 согласованно размеченных знаках четвёртого почерка он узнал 82 из 108 букв <code>a</code> и 194 из 208 букв <code>o</code>. Среднее двух долей составило 84,6% при пороге 85%. Перед <code>d</code> есть 30 контрольных <code>o</code> и ни одной <code>a</code>.</p>
 <p>На 23 дополнительных буквах из радиальных записей f69v ошибок не было. Выбор этих мест сделан вручную при известных чтениях. Другой вариант классификатора, обученный только на четвёртом почерке, дал четыре ошибки и выбрал <code>a</code> на ${go('f69v.27')}, а также на ${go('f69v.14')} и ${go('f69v.18')}. Оба чтения сохранены.</p>
 <div class="duo">${D.optics.slice(5).map(([a,v,n],j)=>`<div class="pair"><div>${crop(v,'Спорный знак '+a,1.3)}</div><div>${go(a)}<p class="eva">${j?'oke[a:o]l':'yt[o:a]ry'}</p><p class="tiny">«a» в ${81-n} из 81 положения. ${j?'Даже на исходной рамке методы расходятся.':'На исходной рамке все пять методов выбирают «a».'}</p></div></div>`).join('')}</div>
 <p class="small"><a href="stroke_scores.tsv">Контроль по почеркам</a> · <a href="local_predictions.tsv">Локальная проверка</a> · <a href="local_sensitivity.tsv">Сдвиги рамки</a> · <a href="calendar.tsv">Четверти и недели</a>.</p></details>

 <details><summary>Посмотреть все 28 позиций</summary><div class="wide"><table><thead><tr><th>Место</th><th>Адрес</th><th>ZL</th><th>IT</th><th>Старый № GC</th><th>GC</th></tr></thead><tbody>${D.rad.map(r=>`<tr class="${[2,26,11,15,24].includes(+r.position)?'note':''}"><td>${r.position}</td><td>${go(r.locus)}</td><td>${r.ZL}</td><td>${r.IT}</td><td>${r.GC_number}</td><td>${esc(r.GC)}</td></tr>`).join('')}</tbody></table></div><p class="small">GC использует свой алфавит и обратную нумерацию с другим началом.</p></details>`;
 const turn=(d,flip=false)=>setHash('circle/'+((ph+d+12)%12)+'/'+((flip?-dr:dr)===1?'fwd':'rev'));
 clk('#left',()=>turn(-1));clk('#right',()=>turn(1));clk('#flip',()=>turn(0,true));
}


function about(){
 root.innerHTML=`<article class="prose">${banner('Что можно прочитать','В основной письменности надёжно восстановлены многие последовательности знаков. Проверенного ключа для перевода связного текста здесь нет.')}
 <h3>С чего начать</h3>
 <p>Откройте ${go('f1r.1','первую строку')}. Сверху в каждой паре идёт ZL, ниже IT. Выберите группу, чтобы приблизить её на странице. Кнопка «Лист» покажет рамку в контексте всего снимка. Нажатие на фрагмент находит ближайшую размеченную группу. Снимок можно перетащить мышью.</p>
 <p>Введите в поле поиска адрес, например <code>f73v.5</code>, или последовательность <code>okeodaly</code>. Поиск сравнивает с видимым текстом обеих версий без учёта регистра. Переходы по результатам считают записи, даже если на одной строке фрагмент повторяется. Номер после точки соответствует адресу IVTFF. Для большого складного листа используется обозначение <code>fRos</code>.</p>
 <p>Здесь собраны все 5 386 адресов двух изданий, в том числе 5 385 с записью ZL и 5 215 с IT. Совпадающий адрес указывает, как редакторы соотнесли места. Пробелы, деление на строки и направление чтения могут обсуждаться. Такой указатель не охватывает все черты рисунков и все приписки другой рукой.</p>
 <div style="margin-top:14px">${instructions}</div>
 <p>На снимках уточнены места 299 зодиакальных подписей, четырёх рядов f57v, букв на полях f66r и надписей на четырёх других кругах. <a href="study/zodiac_groups.tsv">Зодиак</a> · <a href="anchors/pointers.tsv">f57v и f66r</a> · <a href="rim/pointers.tsv">f67r2</a> · <a href="near/pointers.tsv">f67r1 и f67v1</a> · <a href="near/r3_all.tsv">f68r3</a>. <a href="#numbers/f8v">Чтение 17 номеров тетрадей</a>.</p>
 <h3>Как сопоставлены чтения</h3>
 <p>Под каждой парой есть раздел «Совпадения и другие чтения». В строках с двумя версиями сопоставлены группы ZL и IT. Программа проверила все способы выравнивания с минимальным числом вставок, замен и пропусков. Совпадение должно сохраняться и при удвоенной цене замены. Сомнительные пробелы, неопознанные буквы и альтернативные чтения исключены из подтверждённых групп.</p>
 <p>По обоим критериям совпадают 29 533 группы. Для 12 934 из них возможно сравнение с дополнительным чтением Столфи или Гроува в архиве Ландини и Столфи. У 11 321 совпали все доступные варианты из этой пары. Согласие редакторов не устанавливает произношение. Возможны общие ошибки. В старом своде шесть адресов изменены по контрольной строке H, в 14 местах круг начинается иначе. Эти различия обозначены в просмотрщике.</p>
 <p><a href="agreed.txt">Текст с пропусками</a> · <a href="aligned_words.tsv">Номера групп</a> · <a href="lsi_addresses.tsv">Старые и новые адреса</a> · <a href="historical.tsv">Все дополнительные версии</a>.</p>
 <h3>Что подтверждает смысл</h3>
 <p>На <a href="#months/f70v2">двенадцати медальонах</a> есть приписки с названиями месяцев. Судя по почерку, их добавили позднее. У этих надписей есть чтение латинскими буквами и понятный контекст. Автоматически приписывать те же значения окружающим знакам оснований нет.</p>
 <p>В разделе <a href="#notes">«Приписки»</a> показаны цифры, возможная подсказка о краске и переход между двумя видами письма на последнем листе. В разделе <a href="#key">«Ключ месяца»</a> можно применить подобранную таблицу и увидеть все названия, которые та же таблица создаёт вне нужного рисунка. В разделе <a href="#leaf">«Лист 73»</a> показаны две разные подстановки для Стрельца. Они противоречат друг другу. В разделе <a href="#circle">«Круги и повторы»</a> можно сравнить начертания без каких-либо латинских замен.</p>
 <p>На <a href="#margin">правом поле f1r</a> сохранились три столбца. Там можно проверить, что даёт подвижный алфавит, и рассмотреть имя владельца в нижнем поле.</p>
 <p class="tiny">${msCredit('f1r, f70v1, f71r и f116v')} · <a href="inputs/RIT/sources.tsv">Адреса дополнительных снимков</a> · <a href="../stage34/originals.tsv">Снимки f116v</a></p>
 <h3>Оригинал и разметка</h3>
 <p>Снимки хранятся локально. <a href="https://collections.library.yale.edu/catalog/2002046">Beinecke Rare Book and Manuscript Library, Yale University, MS 408</a>. Фотографии представлены в исходном виде. В отдельных окнах изменены масштаб и поворот для сопоставления.</p>
 <p>Условная азбука EVA и <a href="https://www.voynich.nu/transcr.html">файлы IVTFF</a> · ZL3b, René Zandbergen и Gabriel Landini, и IT2a, Takeshi Takahashi. Другая система записи использована у Glen Claston. Полные исходные строки с редакторскими комментариями даны в <a href="../stage61/out/manuscript.tsv">исходной сводной таблице</a>. Названия месяцев и варианты сокращений приведены по <a href="https://www.voynich.nu/writing.html">Рене Зандбергену</a>.</p>
 <p>Приблизительные координаты взяты из <a href="https://simoneresearch.com/research/voynich/explorer/limitations/">Voynich Explorer</a> (Simone Systems Research, выпуск 1.3.1). Ryan Allen, Voynich glyph map, <a href="https://ryanallen.com/voynich/glyph-map.html">ryanallen.com/voynich</a>. Выборка и адаптированные координаты доступны по <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Также использованы данные The Voynichese Project. <a href="../stage30/refs/NOTICE.md">Атрибуция исходной разметки</a>.</p>
 <p>В исходной разметке есть рамки для 5 058 записей и 37 875 групп. Отдельный слой с 853 уточнениями доводит охват до 5 088 из 5 386 записей и 37 976 из 39 020 групп. Он включает <a href="${atlas}">299 подписей у звёзд</a>. Рамки приблизительны. На круговых строках они часто захватывают весь круг. Выберите отдельную группу для приближения и сверяйте её с оригиналом.</p>
 <h3>Проверочные данные</h3>
 <p><a href="calendar_readings.tsv">Месяцы</a> · <a href="ten_maps.tsv">28 таблиц</a> · <a href="tables_hits.tsv">Подстановки и их контекст</a> · <a href="exchange_summary.tsv">Сравнение пар</a> · <a href="rays_distance.tsv">Длины дуг</a> · <a href="calendar.tsv">Повторы f69v</a> · <a href="latin_scores.tsv">Проверка латыни</a> · <a href="pages.tsv">Покрытие по листам</a>.</p>
 </article>`;
}
function draw(up=true){
 if($('#more'))historyOpen=$('#more').open;
 const items=location.hash.slice(1).split('/'),tab=items.shift()||'text';
 if(tab==='content'){root.tabIndex=-1;root.focus();return}
 zoomPage=null;
 const route={text:enterText,margin,months,notes,numbers,traces,forms,key:checkKey,leaf,circle,work,about};
 const id=Object.hasOwn(route,tab)?tab:'text';
 $$('nav a').forEach(a=>{if(a.dataset.tab===id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
 const current=$('nav a[aria-current]');
 if(current){$('nav').scrollLeft=Math.max(0,current.offsetLeft-$('nav').offsetLeft-12)}
 route[id](...items);
 document.title=`${id==='text'?(items[0]||'f1r.1'):current.textContent} · Читаем Войнича`;
 initImages();
 if(up)window.scrollTo({top:0,behavior:'instant'});
}
window.addEventListener('hashchange',()=>draw(true));
window.addEventListener('keydown',e=>{
 if(e.altKey||e.metaKey||e.ctrlKey||e.shiftKey||/INPUT|SELECT|TEXTAREA|BUTTON|SUMMARY/.test(document.activeElement.tagName))return;
 const prev=$('#back'),next=$('#forward');
 if(e.key==='ArrowRight'&&next){e.preventDefault();next.click()}
 if(e.key==='ArrowLeft'&&prev){e.preventDefault();prev.click()}
 if(e.key==='/'&&$('#query')){e.preventDefault();$('#query').focus()}
});


function notes(){
 const show=(k,text)=>{const a=D.additions[k];return crop(a.slice(0,5),text,a[5])};
 root.innerHTML=`${banner('Слова на полях','На отдельных страницах встречаются цифры и буквы знакомых алфавитов. Самое интересное место — последняя строка на обороте листа 116. Здесь два вида письма стоят рядом.')}
 <figure>${show('end','Последняя строка f116v')}<figcaption class="spread"><b>${go('f116v.1')} · нижняя строка</b>${original(277)}</figcaption></figure>
 <div class="duo" style="margin:18px 0">
   <div class="column">${show('last','Знаки Войнича на f116v')}
   <div class="cap">Слева · условная запись EVA</div>
   <div class="result" style="text-transform:none">[a:o]ror sheey</div>
   <p>В ZL и у Столфи стоит <code>oror sheey</code>. Первая круглая буква внизу раздваивается и допускает <code>a</code>. У второй нижний контур заметно ровнее. Такахаси эту строку не записал. Значение двух групп неизвестно.</p></div>
   <div class="column">${show('nim','Предполагаемая немецкая приписка на f116v')}
   <div class="cap">Справа · возможное немецкое чтение</div>
   <div class="result" style="text-transform:none">so nim</div>
   <p>Возможный смысл — «тогда возьми». В старом прочтении Рихарда Саломона следующие слова означают «козье молоко». Написание спорное. За <code>nim</code> читают также <code>gas mich</code>. Связь между двумя половинами строки неизвестна.</p>
   <details><summary>Видна ли буква l?</summary>
 <p>По снимку безопаснее записать <code>mich</code>. Букву <code>l</code> в <code>mi(l)ch</code> восстанавливают. Над промежутком от конца <code>m</code> до начала <code>c</code> нет высокого штриха, сравнимого с шестью образцами из этой же записи. Результат одинаков во всех пяти каналах и девяти положениях окна. Слабый след или сокращение возможны.</p>
 <p class="tiny">При моделировании двух высоких штрихов на этом месте метод различал их при 75–85% исходного контраста. <a href="ascender_report.tsv">Измерения</a> · <a href="ascender_blocks.tsv">Сравниваемые участки</a> · <a href="ASCENDER.md">Условия</a></p></details>
 <p class="tiny"><a href="https://www.voynich.nu/q20/index.html">Описание f116v и чтение Саломона</a> · <a href="https://www.voynich.ninja/printthread.php?page=11&amp;tid=4364">Другой разбор по снимкам</a></p></div>
 </div>
 <details><summary>Посмотреть расположение строк и результаты проверки формы</summary>
 ${show('outside','Верхняя часть последнего листа вместе с полями')}
 <div class="duo"><p>Для сравнения взяты две съёмки. В первой обычный снимок Йеля. Во второй пять спектральных кадров 2014 года. В качестве проверки взяли те же каналы первого листа. Символы страницы 1, страницы 116v и весь третий почерк исключены из обучения модели. На 1 358 размеченных буквах перед <code>r</code> из отложенной группы модель получила в среднем 96,3% по двум классам.</p>
 <p>На f1r в четырёх каналах правильно прочитаны все 30 контрольных букв, в пятом — 28 из 30. Все они стоят перед <code>r</code>. На последнем листе оценка первой буквы меняет знак. Для второй ответ <code>o</code> сохраняется при всех 81 положениях на каждом снимке. Проверки относятся к различению двух форм. Датировка и авторство из этого опыта не следуют.</p></div>
 <div class="wide"><table><thead><tr><th>Источник</th><th>Буква 1 в центре</th><th>«a» из 81</th><th>Буква 2 в центре</th><th>«o» из 81</th></tr></thead><tbody>${D.bands.map(([src,c,na,d,no])=>`<tr><td>${src}</td><td>${c}</td><td>${na}</td><td>${d}</td><td>${no}</td></tr>`).join('')}</tbody></table></div>
 <p class="tiny">Показано среднее пяти обученных моделей. Повторные съёмки относятся к одной записи. Первое и второе место в таблице — две круглые буквы перед <code>r</code>. Углы, сдвиги и размеры рамки менялись относительно одной и той же исходной разметки.</p>
 <p class="tiny"><a href="https://manuscriptroadtrip.wordpress.com/2024/09/08/multispectral-imaging-and-the-voynich-manuscript/">The Lazarus Project and The Chester F. Carlson Center for Imaging Science at Rochester Institute of Technology</a> · Beinecke Rare Book &amp; Manuscript Library MS 408, f1r и f116v. Здесь показаны обычные снимки Йеля. Спектральные кадры использованы в расчёте. <a href="cnn_scores.tsv">Контроль</a> · <a href="cnn_answers.tsv">Ответы</a> · <a href="end_predictions.tsv">Другие методы</a></p>
 </details>
 <details id="msi" style="margin-top:12px"><summary>Сравнить участки на двух обработках спектрального снимка</summary>
 <p class="tiny" style="margin:10px 0">Beinecke Rare Book &amp; Manuscript Library MS 408, f116v · The Lazarus Project and The Chester F. Carlson Center for Imaging Science at Rochester Institute of Technology. <a href="https://manuscriptroadtrip.wordpress.com/2024/09/08/multispectral-imaging-and-the-voynich-manuscript/">Об этой съёмке</a></p><div id="spectralBoard"></div></details>
 ${raisedMark()}
 <div class="section-head"><h3>Четыре похожих отрывка</h3></div>
 <div class="duo">${[['same','f104r.28','aror,sheey','В обычном порядке. В IT нет пробела перед sheey.'],['other','f79v.39','sheey or or','Обе транскрипции. Здесь два отдельных or.'],['second','f76r.55','sheey or [a:o]r','В ZL стоит ar, в IT на том же месте or.'],['third','f112v.3','sheey or ar','Обе транскрипции совпадают. В v101 первая круглая буква записана как A.']].map(([k,a,s,t])=>`<figure>${show(k,a)}<figcaption class="spread">${go(a)} <b class="eva">${s}</b></figcaption><p class="small">${t}</p></figure>`).join('')}</div>
 <div class="hint" style="margin:18px 0"><b>Стоит ли менять порядок чтения?</b><p>Чтобы получить обратный порядок, надо разделить первую группу f116v надвое и переставить три части. На трёх страницах примеры кажутся убедительными. Но у цепочки <code>sheeyor</code> есть два других продолжения — ${go('f43v.11','air')} и ${go('f86v3.13','sheey')}. Сравнение допускает снятие пробелов. Предсказать ещё одно <code>or</code> или <code>ar</code> не удалось.</p>
 <p class="small">На f79v и f112v из всех групп на <code>y</code>, за которыми следуют <code>or</code> и ещё одна ясная группа, в выборку попала только <code>sheey</code>. На f76r есть два варианта. При случайном выборе из этих возможностей совпадение всех трёх получается в половине случаев. <a href="reverse_pages.tsv">Выборки по листам</a> · <a href="reverse_check.tsv">Другие продолжения</a>.</p></div>
 ${bilingual(show)}
 <div class="section-head"><h3>Стебель и цифры</h3></div>
 <div class="duo">
  <article class="paper column"><div class="spread"><b>f4r · rot</b>${original(82)}</div>
  <div class="pair">${show('rot','Вертикальная приписка на стебле')}
   <div class="column"><p>Три буквы идут сверху вниз. Зандберген предлагает прочесть немецкое <em>rot</em>, «красный».</p><p class="small">Под буквами пергамен светлый. Возможно, кто-то подсказал художнику цвет. Нельзя уверенно сказать, какой детали касалась помета.</p></div></div></article>
  <article class="paper column"><div class="spread"><b>f49v · 1–5</b>${original(171)}</div>
  <div class="shortnote">${['left','middle','right'].map((k,j)=>`<figure>${show(k,'Фрагмент столбца '+(j+1))}<figcaption>${go(['f49v.3','f49v.19','f49v.33'][j])}</figcaption></figure>`).join('')}</div>
  <p>Цифры есть только у первой пятёрки. Похожий ряд повторяется ниже ещё дважды. Можно указать место в этом списке. Значение «один» для всех <code>o</code> в книге отсюда не следует.</p></article>
 </div>
 <p class="small" style="margin-top:12px"><a href="https://www.voynich.nu/writing.html">Реестр дополнительных записей Зандбергена</a> · <a href="#months/f70v2">Приписки с названиями месяцев</a></p>`;
 testBilingual();
 const ms=$('#msi');ms.ontoggle=()=>{if(ms.open&&ms.isConnected&&!$('#camera'))spectralBoard(0)};
}


let sandboxKey={mode:'joined',back:false,number:0,raw:'',loaded:false,keyword:''};
function work(token,preset){
 const state=sandboxKey, tables=[...D.table,...D.morekeys];
 const id=byId.has(token)?byId.get(token):0,current=R[id],name=current[0],pg=pageOf(current);
 const ids=tables.map((_,j)=>j),names=tables.map((_,j)=>j<28?'IT · '+(j+1)+' · septebr':'ZL · '+(j-27)+' · septeb'+(j>=288?' · стык':''));
 const format=k=>Object.entries(k).map(([c,v])=>(tagMap[c]||c)+'='+v).join(' ');
 if(!state.loaded||preset!==undefined&&ids.includes(+preset)){
   state.number=ids.includes(+preset)?+preset:0;state.raw=format(tables[state.number]);state.mode='joined';state.back=false;state.loaded=true;
 }
 root.innerHTML=`${banner('Свой ключ','Проверьте правило на любом адресе. Для начала загружена подстановка, подобранная по месяцам. Её результаты на других фразах показывают, насколько далеко можно перенести догадку.')}
 <div class="duo"><article class="paper column">
  <div class="spread"><label for="loadTable"><b>Таблица</b></label><select id="loadTable">${choices(names,state.number,ids)}<option value="-1" ${state.number<0?'selected':''}>Своя таблица</option></select></div>
  <div class="row"><label for="unitChoice">Единицы</label><select id="unitChoice">${choices(['С объединением','Отдельные буквы'],state.mode,['joined','simple'])}</select>
   <label for="rev"><input type="checkbox" id="rev" ${state.back?'checked':''}> Справа налево</label></div>
  <label for="replaceMap" class="small">Замены через пробел</label><textarea class="entry" id="replaceMap" spellcheck="false">${esc(state.raw)}</textarea>
  <div class="spread"><div class="row">${nextButton('Очистить','eraseMap')}${nextButton('Исходная','resetMap')}</div><span class="tiny" id="ruleCount"></span></div>
  <p class="tiny">Пример <code>o=о sh=ш y=-</code>. Слева пишите EVA латиницей. Дефис справа пропускает знак. Незаданные знаки и сложные разночтения дают <code>?</code>. При объединении <code>ch sh ckh cth cph cfh</code> — отдельные единицы внутри группы. При обратном чтении меняется порядок всех единиц записи, пробелы сохраняются.</p>
 </article>
 <div class="column">
  <div class="row"><select aria-label="Лист" id="tryPage">${choices(pageNames,pg)}</select><select id="tryLine" aria-label="Запись">${choices(group[pg].map(r=>r[0]),name)}</select>${nextButton('←','back',id===0,'aria-label="Предыдущая запись"')}${nextButton('→','forward',id===R.length-1,'aria-label="Следующая запись"')}</div>
  <div class="spread"><span class="cap" id="readingHeader">Подстановка · ${name}</span>${go(name,'На снимке')}</div>
  <div id="output" aria-live="polite"></div>
  <div class="hint small">Совпадение бывает случайным. Полезно выбрать следующий рисунок заранее и проверить ту же таблицу без правок. У рукописи пока нет подтверждённого перевода основного текста.</div>
  <p class="tiny">Изменения хранятся до перезагрузки. Скопируйте текст замен, чтобы вернуться к нему позже. Все операции выполняются локально.</p>
 </div></div>
 <div class="section-head"><h3>Поиск в результате подстановки</h3></div>
 <form id="transformed" class="row"><input type="search" aria-label="Найти после подстановки" id="whatWord" value="${esc(state.keyword)}" placeholder="Например, aberil">
 <select id="which" aria-label="Транслитерация">${choices(['IT','ZL'],state.which||'IT')}</select><button type="submit" class="primary">Искать</button></form>
 <p class="tiny" style="margin-top:8px">Сравнение в пределах одной записи, без учёта пробелов, запятых и регистра. Края совпадения должны приходиться на границы единиц EVA. Выводятся первые 40 адресов.</p>
 <div id="trials"></div>`;
 const chars=Object.fromEntries(Object.entries(tagMap).map(([u,s])=>[s,u]));
 function tokenize(s){
   s=s.replace(/\[[^\]]+\]|@\d+;/g,'?').replace(/[{}]/g,'').replace(/ \/{1,2} /g,' ').replace(/[^a-z ,?]/g,'?');
   if(state.mode==='joined')s=s.replace(/c[kptf]h|ch|sh/g,u=>chars[u]);
   return state.back?[...s].reverse().join(''):s;
 }
 function parse(){
    const k=Object.create(null);
    for(const entry of state.raw.split(/\s+/).filter(Boolean)){
      const m=/^([a-z]+)=([а-яёa-z0-9]+|-)$/iu.exec(entry);
      if(!m||!/^[a-z]+$/.test(m[1]))throw new Error('Проверьте запись «'+entry+'». Нужен формат o=а.');
      const lhs=m[1],t=tokenize(lhs);
      if(t.length!==1)throw new Error('«'+lhs+'» не является одной единицей при этом делении.');
      if(t in k)throw new Error('Знак «'+lhs+'» встречается слева дважды.');
      k[t]=m[2]==='-'?'':m[2];
    }
    return k;
 }
 const expand=(s,k)=>[...tokenize(s)].map(a=>a===' '||a===','?a:k[a]??'?');
 function refresh(){
   $('#trials').innerHTML='';$('#ruleCount').textContent='';
   try{
    const k=parse();$('#ruleCount').textContent='Замен · '+Object.keys(k).length;
    $('#output').innerHTML=[['ZL',current[2]],['IT',current[3]]].map(([label,v])=>`<div class="try"><b class="tiny">${label}</b><p class="eva">${esc(v||'—')}</p>${v?`<p style="color:var(--rust)" class="eva">${esc(expand(v,k).join('')||'Все знаки пропущены')}</p>`:''}</div>`).join('');
    return k
   }catch(e){$('#output').innerHTML='<p class="note">'+esc(e.message)+'</p>';return null}
 }
 const choose=j=>setHash('work/'+name+'/'+j,true);
 function custom(){state.number=-1;$('#loadTable').value='-1';history.replaceState(null,'','#work/'+name);refresh()}
 change('#loadTable',e=>{if(+e.target.value>=0)choose(+e.target.value);else custom()});
 change('#rev',e=>{state.back=e.target.checked;custom()});
 change('#unitChoice',e=>{state.mode=e.target.value;custom()});
 $('#replaceMap').oninput=e=>{state.raw=e.target.value;custom()};
 clk('#resetMap',()=>choose(0));clk('#eraseMap',()=>{state.raw='';$('#replaceMap').value='';custom();$('#replaceMap').focus()});
 const addr=a=>setHash('work/'+a);
 change('#tryPage',e=>addr(group[e.target.value][0][0]));change('#tryLine',e=>addr(e.target.value));
 clk('#back',()=>{if(id)addr(R[id-1][0])});clk('#forward',()=>{if(id<R.length-1)addr(R[id+1][0])});
 $('#transformed').onsubmit=e=>{
   e.preventDefault();const k=refresh();if(!k)return;
   state.which=$('#which').value;
   state.keyword=$('#whatWord').value;
   const pattern=state.keyword.toLowerCase().replace(/[\s,]/g,'');
   if(!/^[a-zа-яё0-9]+$/.test(pattern)){$('#trials').textContent='Введите буквы или цифры для поиска.';return}
   const picks=[];
   for(const r of R){
     const x=expand(r[state.which==='IT'?3:2],k).filter(s=>s!==' '&&s!==','&&s!=='');
     const flat=x.join('').toLowerCase();
     if(!flat.includes(pattern))continue;
     let hi=0;const breaks=new Set([0]);for(const s of x){hi+=s.length;breaks.add(hi)}
     let start=-1;
     while((start=flat.indexOf(pattern,start+1))!==-1){
       if(!breaks.has(start)||!breaks.has(start+pattern.length))continue;
       picks.push([r[0],esc(flat.slice(Math.max(start-19,0),start))+'<mark>'+esc(pattern)+'</mark>'+esc(flat.slice(start+pattern.length,start+pattern.length+19))]);break;
     }
   }
   $('#trials').innerHTML='<p id="trialCount" class="strong" style="margin:15px 0">Подходящих записей · '+num(picks.length)+'</p><div class="stack">'+picks.slice(0,40).map(([a,s])=>`<div class="try"><a class="locus" href="#work/${a}">${a}</a> <span class="eva">${s}</span></div>`).join('')+'</div>';
 };
 refresh();
}



function spectralBoard(i){
 const loc=$('#spectralBoard');if(!loc)return;
 const photo=3000000+i;
 const spots=[['Верхний ряд · l',3144,1005],['Нижний ряд · l',3193,1320],['После m · проверка',4246,1322],['Справа · h',4318,1322]];
 loc.innerHTML=`<div class="spread">${bar('camera',[['0','RIT · PSC'],['1','RIT · PCA']],String(i))}${original(photo,'Оригинал обработки')}</div>
  <div style="margin-top:9px">${crop([photo,3488,1319,0,2110],'Строка на спектральной съёмке',7.9)}</div>
  <div class="msarea">${spots.map(([s,x,y])=>{
     const span=185;
     return `<figure>${crop([photo,x,y-5,0,span],s,1).replace('</div>',`<div class="msbox" style="left:${(span/2-39)/span*100}%;top:${(span/2-50)/span*100}%;width:${78/span*100}%;height:${45/span*100}%"></div></div>`)}<figcaption>${s}</figcaption></figure>`
  }).join('')}</div>
  <p class="small">Рамки показывают места над низкими буквами. В каждом окне измерялось затемнение в девяти горизонтальных полосах. Для высокого штриха ожидалось потемнение хотя бы в семи. На зелёном канале показатель промежутка составил 0,218. Самый слабый из шести высоких образцов дал 0,465, самый сильный из трёх низких — 0,248.</p>
  <p class="tiny">Показаны две опубликованные обработки съёмки. Каждая может усиливать пятна или следы с оборота. Для расчёта взяты отдельные измерения в пяти каналах. <a href="${esc(D.ms[photo][3])}">Источник снимка</a> · <a href="ascender_blocks.tsv">Числовые признаки</a> · <a href="ascender_report.tsv">Результаты</a></p>`;
 switchBar('camera',n=>spectralBoard(+n));initImages()
}



function msCredit(folios){
 return `Beinecke Rare Book &amp; Manuscript Library MS 408, ${esc(folios)} · <a href="https://manuscriptroadtrip.wordpress.com/2024/09/08/multispectral-imaging-and-the-voynich-manuscript/">The Lazarus Project and The Chester F. Carlson Center for Imaging Science at Rochester Institute of Technology</a>`
}
function aprilNotes(){
 return `<details style="margin-top:16px"><summary>Два написания апреля на спектральных снимках</summary>
 <div class="duo" style="margin-top:12px">${['april1','april2'].map((k,i)=>`<figure>${crop(D.owner[k],'Апрель, надпись '+(i+1),2.22)}<figcaption class="spread">${go(group[D.cal[i+1][0]][0][0],D.cal[i+1][0])} ${original(D.owner[k][0],'Полный снимок RIT')}</figcaption></figure>`).join('')}</div>
 <p>В обоих словах между высокой петлёй и концом виден маленький поднятый знак. Традиционное чтение с раскрытием — <i>aberil</i>. Снимки повёрнуты по наклону надписей.</p>
 <p class="tiny">${msCredit('f70v1 и f71r')}</p></details>`;
}
function raisedMark(){
 return `<div class="section-head"><h3>Видно ли здесь имя Мария?</h3></div>
 <figure>${crop(D.cross.line,'Строка над немецкими словами',8.4)}<figcaption>Предпоследняя строка f116v · условное деление в конце — … <code>+ morix + vix + abta + ma⁺ria(?) +</code></figcaption></figure>
 <div class="duo" style="margin:12px 0">${[['ma','Йель'],['rit','RIT · PSC']].map(([k,n])=>`<figure>${crop(D.cross[k],n+' · поднятое перекрестие',3.24)}<figcaption class="spread">${n} ${original(D.cross[k][0])}</figcaption></figure>`).join('')}</div>
 <p>Знак сразу после <code>ma</code> стоит выше остальных. Так его описал <a href="inputs/LSI_ivtff_0d.txt">Жоржи Столфи</a>. В <a href="https://simoneresearch.com/research/voynich/claims/ledger/page/f116v/">другом разборе</a> получились формы вроде <code>matira</code>. Видно перекрестие, нижнее плечо которого заканчивается над серединой строки. Оно само по себе не устанавливает ни имени, ни назначения всей записи.</p>
 <details style="margin-top:12px"><summary>Как проверены перекрестие и пара букв</summary>
 <div class="msarea">${[['one','marix (?)'],['two','morix (?)'],['three','ma⁺ria (?)'],['rival','Похожий участок выше']].map(([k,n])=>`<figure>${crop(D.cross[k],n,1.87)}<figcaption>${n}</figcaption></figure>`).join('')}</div>
 <p>Сначала я сравнил темноту четырёх плеч. Метод ошибочно нашёл крест и в петле <code>o</code>. Тогда проверил, отделены ли четыре луча светлыми промежутками. Из 22 радиусов в основном варианте на снимке Йеля условие выполняется 16 раз подряд, у пяти соседних букв максимум четыре. На двух обработках RIT получается 19 и 4. Результат зависит от обработки. Смещение центра вверх составляет 65–68 пикселей в масштабе RIT по сравнению с линией между соседними разделителями.</p>
 <p>Фрагменты, которые в первых двух словах читают как <code>ri</code>, лучше всего совпали друг с другом. Участок в третьем слове занял только 3-е, 5-е и 129-е места при поиске по трём строкам на снимке Йеля, PSC и PCA соответственно. Справа показан ближайший конкурент на снимке Йеля. Это сравнение начертаний после осмотра, без независимой проверки значения.</p>
 <p class="tiny"><a href="cross_diagnostic.tsv">Радиусы</a> · <a href="cross_path.tsv">Нижний штрих</a> · <a href="ligature.tsv">Сравнение букв</a> · <a href="https://herculeaf.wordpress.com/2023/08/28/f116v-most-likely-readings-based-on-glyph-shapes/">Другие чтения</a></p></details>
 <p class="tiny" style="margin-top:10px">${msCredit('f116v')}</p>`;
}
const letters23='abcdefghiklmnopqrstuxyz';
const marginKey={d:'a',a:'b',r:'c',an:'d',o:'e',in:'f',n:'g',c:'h',ch:'i',y:'k',l:'l',f:'o',s:'p',p:'s',t:'x'};
const latinSet=new Set(D.lexicon);
function margin(){
 root.innerHTML=`${banner('Что стёрто на первом листе','Под последней строкой проступает имя владельца. Справа от основного письма видны три столбца. Две записи можно рассмотреть на снимках 2014 года.')}
 <div class="split">
 <div class="column"><div id="ownerView"></div><p class="tiny">${msCredit('f1r')}</p></div>
 <div class="column">
  <div class="cap">Нижнее поле · f1r</div><h3 lang="la"><i>Jacobj à Tepenecz</i></h3>
  <p>«[Книга] Якуба из Тепенца». Слово в квадратных скобках добавлено по смыслу. На обычной фотографии Йеля надпись почти не видна. Переключите снимок, чтобы сравнить с усиленными изображениями.</p>
  <p class="small"><a href="https://pre1600ms.beinecke.library.yale.edu/docs/pre1600.ms408.HTM">Каталог Йеля</a> приводит <i>Jacobi de Tepenecz</i>. У <a href="https://voynich.nu/extra/sinapius_books.html">Зандбергена</a> в строке V6 — <i>Jacobj à Tepenecz</i>. На снимке между именем и фамилией видна короткая помета с косым штрихом наверху. Ниже предположительно стоит номер 19. Авторство основного текста по этой записи установить нельзя.</p>
 </div></div>
 <div class="section-head"><h3>Два алфавита и знаки между ними</h3></div>
 <div class="margin-flex"><div class="strip">${crop(D.owner.first,'Начало столбцов, f1r',.57)}<a class="small" href="${D.ms[3000004][0]}">Весь снимок</a></div>
 <div class="column">
 <p>На правом поле стоят латинские буквы и знаки, похожие на письмо книги. Латинские столбцы сдвинуты на одну позицию. Их <a href="https://manuscriptroadtrip.wordpress.com/2024/09/08/multispectral-imaging-and-the-voynich-manuscript/">предварительное чтение</a> опубликовала Лиза Фейгин Дэвис. Автор таблицы мог сам пытаться разгадать запись.</p>
 <p class="small">Ниже — рабочая версия соответствий. Курсивом выделены особенно спорные формы. Прочерк означает, что соответствие для проверки не взято. Мы приняли на десятом месте <code>k</code>, опустили <code>j</code> и объединили <code>u</code> с <code>v</code>.</p>
 <div class="wide rows23"><table>${[['Слева',[...letters23]],['Знаки EVA',[...letters23].map(c=>Object.keys(marginKey).find(s=>marginKey[s]===c)||'–')],['Справа',[...letters23.slice(1)+'a']]].map(([label,cells],r)=>`<tr><th>${label}</th>${cells.map((c,j)=>`<td>${r===1&&[3,5,9,13,17].includes(j)?`<i>${c}</i>`:c}</td>`).join('')}</tr>`).join('')}</table></div>
 <p class="small">Используем строки со счётом от нуля и условно замыкаем алфавит после z. Слева от <code>a</code> письма Войнича стоит латинская <code>b</code>, от <code>r</code> — латинская <code>c</code>. Если просто выбирать между левой и правой колонками, третья группа ${go('f1r.1')} даст только <code>bc</code>, <code>bd</code>, <code>cc</code> или <code>cd</code>.</p>
 </div></div>
 <details style="margin:12px 0"><summary>Показать всё правое поле по частям</summary><div class="msarea">${[2090,3440,4790,6140].map((y,i)=>`<figure>${crop([3000004,4150,y,0,596],'Правое поле, фрагмент '+(i+1),.403)}<figcaption>Фрагмент ${i+1} из 4</figcaption></figure>`).join('')}</div><p class="tiny">Просвечивающий лист растения с оборота особенно мешает прочитать середину. ${msCredit('f1r')}</p></details>
 <div class="section-head"><h3>Как одно слово получает два смысла</h3></div>
 <p>Возьмём начало ${go('f1r.1')}. Каждую следующую единицу можно читать с новым смещением. Попробуйте два варианта для первой клетки. Затем проверьте, получается ли прочесть ещё хотя бы одно слово.</p>
 <div class="paper column" style="margin:16px 0">
 ${bar('firstSetup',[['base','Как в таблице'],['a','Вариант apium'],['o','Вариант opium'],['open','Пропустить f']],'base')}
 <div class="wheelform">
   <label>Строка знака f<select id="rowF">${choices(['o · таблица','x · занято t','l · занято l','? · любая'],'o',['o','x','l','?'])}</select></label>
   <label>Начало<select id="offset">${choices(Array.from({length:23},(_,i)=>i),3)}</select></label>
   <label>Шаг<select id="increment">${choices(Array.from({length:23},(_,i)=>i),10)}</select></label>
   <label>Счёт<select id="carry">${choices(['Заново в слове','По всей строке'],'word',['word','line'])}</select></label>
   <label>Направление<select id="wdir">${choices(['Прямое','Обратное в слове'],'0',['0','1'])}</select></label>
 </div>
 <div id="wheeldemo" aria-live="polite"></div></div>
 <div class="duo">
  <div class="column"><p>При исходном соответствии <code>f → o</code> ни одно из 1 058 сочетаний начала, шага и направления не превращает <code>fachys</code> в словоформу из словаря. Правило разрешает все 23 начала, все 23 шага и два направления.</p>
  <p>Если освободить первую клетку, появятся 17 разных слов. При старте 3 и шаге 10 выйдет <code>?pium</code>. Подойдут и <i>apium</i>, и <i>opium</i>. Оба есть в <a href="https://la.wikisource.org/wiki/De_viribus_herbarum">одном и том же травнике</a>. Для них приходится поставить <code>f</code> в строку, занятую другим знаком.</p></div>
  <div class="column"><p>Вторая группа станет <code>n?bx</code> со сбросом или <code>r?fb</code> без него. Ни один вариант не даёт слова из словаря даже при свободном выборе пропущенной буквы. Назвать растение по такому совпадению нельзя.</p>
 <p class="small">В словаре ${num(D.lexicon.length)} словоформ из 36 латинских текстов или их частей. Редкий термин мог не попасть в словарь. Опыт проверяет только предложенное деление на слова, таблицу и этот словарь.</p></div></div>
 <div class="hint" style="margin:15px 0"><b>Проверка на остальных страницах</b>
 <p>Настройка, выбранная по f1r, позволила подобрать словарное совпадение для 1 764 из 9 923 групп ZL на других страницах. Даже при выборе начальной позиции заново для каждой группы. При случайном порядке строк не хуже оказались 36 из 199 попыток. Для IT получилось 1 855 из 10 341 и 40 из 199. В 48 искусственных испытаниях на латыни с известными номерами строк и такими же пропусками удалось каждый раз найти шаг и направление.</p>
 <p class="small">Брались группы длины 4–12 с четырьмя или более читаемыми позициями. Настройка, выбранная по обоим изданиям на f1r, — обратный порядок внутри группы и шаг 0. Для каждого издания подбор проводился отдельно.</p></div>
 <p class="tiny"><a href="ALPHABET.md">Условия</a> · <a href="wheel_fachys.tsv">Все 1 058 чтений</a> · <a href="wheel_relaxed.tsv">Ослабленные соответствия</a> · <a href="twin_first.tsv">Продолжения</a> · <a href="wheel_compare.tsv">Контроль</a> · <a href="../stage61/out/sources.tsv">Словарь</a> · <a href="https://creativecommons.org/licenses/by-sa/4.0/">Нормализованный словарь по Wikisource, CC BY-SA</a></p>`;
 function show(view){
   const rec=D.owner[view];
   $('#ownerView').innerHTML=`<div class="spread">${bar('editionOwner',[['bottom','RIT · I'],['colour','RIT · II'],['yale','Йель'],['number','№ 19']],view)} ${original(rec[0])}</div><div style="margin-top:12px">${crop(rec,'Владельческая запись на f1r',view==='number'?2.1:4.85)}</div>`;
   switchBar('editionOwner',show);initImages()
 }
 show('bottom');
 const tokens=R[0][3].split(' ');
 function refresh(){
  const init=+$('#offset').value, step=+$('#increment').value, word=$('#carry').value==='word', back=$('#wdir').value==='1';
  const tab={...marginKey,f:$('#rowF').value};let carried=init;
  const rows=tokens.map((w,j)=>{
   const units=w.match(/c[ktfp]h|sh|ch|an|in|./g);
   if(back)units.reverse();
   const bits=units.map(s=>{const a=tab[s]||'?',b=carried,c=a==='?'?'?':letters23[(letters23.indexOf(a)+b)%23];carried=(b+step)%23;return [s,a,b,c]});
   if(word)carried=init;
   const val=bits.map(x=>x[3]).join('');
   const finds=val.includes('?')?D.lexicon.filter(q=>q.length===val.length&&[...val].every((c,i)=>c==='?'||c===q[i])):latinSet.has(val)?[val]:[];
   return {w,bits,val,finds}
  });
  const first=rows[0];
  $('#wheeldemo').innerHTML=`<div class="wsteps">${first.bits.map(([v,a,b,c])=>`<div class="chip"><span>${v}</span><small>${a} + ${b}</small><b>${c}</b></div>`).join('')}<span>→</span><strong id="wresult" class="eva">${first.val}</strong></div>
   <p class="small" style="margin-top:10px">Словарь для первой группы · <b id="matchesFirst">${first.finds.join(', ')||'совпадений нет'}</b></p>
  <p class="cap" style="margin-top:16px">Первая строка · IT</p>
  <div class="wfacts">${rows.map(({w,val,finds})=>`<div class="wordpair"><span class="eva">${w}</span><b class="eva">${val}</b><span>${finds.length?('в словаре · '+finds.length):'нет'}</span></div>`).join('')}</div> <p class="tiny" style="margin-top:8px">Знак вопроса допускает одну любую букву. Совпадения могут включать сокращения и отдельные буквы.</p>`;
  $$('#firstSetup button').forEach(b=>b.setAttribute('aria-pressed',String(init===3&&step===10&&!back&&word&&tab.f===({base:'o',a:'x',o:'l',open:'?'})[b.value])));
 }
 switchBar('firstSetup',v=>{
    $('#rowF').value=({base:'o',a:'x',o:'l',open:'?'})[v];
    $('#increment').value=10;$('#offset').value=3;$('#carry').value='word';$('#wdir').value='0';refresh()
 });
 $$('.wheelform select').forEach(el=>el.onchange=refresh);refresh();
}
draw();


function bilingual(show){
 return `<div class="section-head"><h3>Могла ли приписка быть переводом?</h3>${original(192)}</div>
 <div class="duo" style="align-items:start">
  <figure>${show('caption','Подпись и латинские буквы у фигуры внизу f66r')}<figcaption>${go('f66r.82')} · Над фигурой — письмо Войнича, слева — другие буквы.</figcaption></figure>
  <div class="column"><div class="duo"><figure>${show('german','Три спорные группы латиницей')}<figcaption>der musdel (?)</figcaption></figure><figure>${show('daiin','Отсутствующее в IT место')}<figcaption>daiin (?)</figcaption></figure></div>
  <p>У левого края <a href="https://www.voynich.nu/q08/index.html">читают по-разному</a> — <i>der musdel</i> у Саломона и <i>der musmel</i> у Зандбергена. Что именно здесь имели в виду, неизвестно.</p></div>
 </div>
 <article class="paper column" style="margin:18px 0">${show('line66','Полная строка над фигурой f66r.82')}
 <div class="duo"><div><div class="cap">Зандберген и Ландини</div><code>otcheo,<mark>daiin</mark> chty ykees,cheg</code></div>
 <div><div class="cap">Такахаси</div><code>otcheo chty ykchscheg</code></div></div>
 <p>В IT после <code>otcheo</code> пропущена группа. Между нею и <code>chty</code> на снимке видны штрихи. Обозначение <code>daiin</code> есть и у Карриера, Гроува и Столфи. Посмотрим, что меняется при таком пропуске.</p>
 <p><b>Проверяем предположение.</b> Две группы внизу f116v могут означать «тогда возьми», и тот же ключ может читать f66r. Сохраним пробел между двумя группами f116v. Буквам разрешим давать любые постоянные замены, в том числе пустые. Для <code>oror</code> это невозможно сразу. После замены <code>or</code> повторится дважды, <i>so</i> так не делится. Возьмём <code>aror</code>.</p>
 <div class="row"><label for="brIns">После otcheo</label><select id="brIns">${choices(['сохраним daiin','вернём только a','пропустим всю группу'],'daiin',['daiin','a','none'])}</select><label for="brName">Пробное чтение</label><select id="brName">${choices(['der musdel','der musmel','der mussdel'],'dermusdel',['dermusdel','dermusmel','dermussdel'])}</select></div>
 <div class="row"><label for="brK">Длина замены k</label><select id="brK"></select><label for="brS">Длина замены s</label><select id="brS"></select></div>
 <div class="hint column" id="brOut" aria-live="polite"></div>
 <p class="small">Заменим <code>a</code> на <i>so</i>, <code>sh</code> на <i>nim</i>. Распределим текст пометы между <code>k</code>, <code>s</code> и <code>g</code>, разрешая пропуски. Считаем <code>ch</code> и <code>sh</code> отдельными знаками, прочие знаки молчат. Поменяйте длины и проверьте, определены ли замены однозначно. Остальная часть строки взята из IT.</p>
 <p>Проблема остаётся при любой длине замен. В <code>aror</code> оба <code>r</code> должны молчать, ведь в <i>so</i> повторов нет. Латинскую <i>o</i> тогда даёт <code>a</code> или <code>o</code>. Обе встречаются в полной подписи, а латинской <i>o</i> в предложенных немецких чтениях нет.</p>
 <p class="tiny"><a href="BRIDGE.md">Условия</a> · <a href="bridge_omit.tsv">С одним изменением</a> · <a href="bridge.tsv">864 варианта с разными ограничениями</a>. На f116v до <i>so nim</i> видны и другие буквы. Соседство двух записей ещё не устанавливает их связь.</p>
 </article>`;
}
function testBilingual(){
 const left=$('#brK'),mid=$('#brS');
 const alphabet=n=>Array.from({length:n+1},(_,i)=>String(i));
 function render(){
    const t=$('#brName').value,n=t.length,extra=$('#brIns').value;
    const k=left.value===''?3:Math.min(+left.value,n);
    const m=mid.value===''?3:Math.min(+mid.value,n-k);
    left.innerHTML=choices(alphabet(n),k);mid.innerHTML=choices(alphabet(n-k),m);
    const src='otcheo'+(extra==='none'?'':extra)+'chtyykchscheg';
    const dict={a:'so',S:'nim',k:t.slice(0,k),s:t.slice(k,k+m),g:t.slice(k+m)};
    const apply=s=>[...s.replaceAll('ch','C').replaceAll('sh','S')].map(c=>dict[c]||'').join('');
    const output=apply(src),total=(n+1)*(n+2)/2;
    $('#brOut').innerHTML=`<div>${['k','s','g'].map(c=>'<code>'+c+' → '+(dict[c]||'∅')+'</code>').join(' &nbsp; · &nbsp; ')}</div>
    <div><small>f116v</small> &nbsp; <code>aror sheey → ${apply('aror')} ${apply('sheey')}</code><br><small>f66r</small> &nbsp; <code>${src} → ${output}</code></div>
    <div id="brCount">${output===t?'Совпадение. Строку можно разделить между тремя знаками '+total+' способами.':'Не совпало. Лишнее so появляется из-за a. Подходящих делений — 0.'}</div>`;
 }
 for(const s of ['#brIns','#brName','#brK','#brS'])change(s,render);
 render();
}

function numbers(page='f8v'){
 const rows=D.quires,ix=Math.max(0,rows.findIndex(r=>r.folio===page)),now=rows[ix];
 const n=+now.number;
 const sibling={1:7,2:3,3:2,4:14,5:6,6:5,7:1,8:9,9:8,10:11,11:10,13:14,14:4,15:5,17:7,19:20,20:19};
 const other=rows.find(r=>+r.number===sibling[n]);
 const ext=(url,label)=>`<a href="${esc(url)}" target="_blank" rel="noopener">${esc(label)} ↗</a>`;
 const view=(r,main)=>`<article class="column paper qpair">
  <div class="spread"><div><div class="cap">${main?'Выбрано':'Для сравнения'} · ${r.folio}</div>
  <h3>${+r.number<19?'Тетрадь '+r.ordinal:'Тетрадь '+r.number}</h3></div>
  ${main?'':`<button type="button" id="compareQ">Выбрать ${r.number}</button>`}</div>
  <figure>${crop([+r.image,+r.x,+r.y,0,+r.width],'Помета на '+r.folio,1.76)}
  <figcaption class="spread">${original(+r.image,'Снимок 2014')} ${ext(r.voyager,'Снимок 2004')} ${ext(r.reference,'Описание')}</figcaption></figure>
  <div class="entryq"><b>${r.signs}</b> <span>${r.expansion?`<i lang="la">${r.expansion}</i>`:esc(r.ordinal)}</span></div>
  <p>${r.note}</p></article>`;
 const choicesQ=rows.map(r=>`<button type="button" data-quire="${r.folio}" aria-label="Тетрадь ${r.number}, ${r.folio}" aria-pressed="${now===r}">${r.number}</button>`).join('');
 root.innerHTML=`${banner('Счёт тетрадей','Тетрадь — несколько листов, вложенных друг в друга. Внизу остались 17 помет переплётного ряда. Их можно прочитать по порядку, написанию чисел и латинским окончаниям.')}
 <div class="spread qnav"><div id="qlist">${choicesQ}</div>
 <div class="controls">${nextButton('←','back',ix===0,'aria-label="Предыдущий номер"')}${nextButton('→','forward',ix===rows.length-1,'aria-label="Следующий номер"')}</div></div>
 <div class="duo">${view(now,true)}${view(other,false)}</div>
 <p class="note small">Запись упрощена. В конце ранних номеров знак, похожий на <b>9</b>, обычно сокращает <i lang="la">us</i>. Угловатую цифру 7 видно на <a href="#numbers/f56v">f56v</a>. Скобки указывают на восстановленные детали. У <a href="#numbers/f102v1">19</a> и <a href="#numbers/f103r">20</a> обычного окончания нет.</p>
 <div class="section-head"><h3>Ошибки при чтении в отрыве от книги</h3>${ext(D.isolated[0].report,'Пять помет в карточке 7144b6fa7d3d')}</div>
 <p>При сверке отдельных снимков для трёх подписей предположили другие чтения. Все три места совпадают с известными номерами тетрадей. В исходной проверке предлагалось сверить их с описаниями.</p>
 <div class="thirds qstrip">${D.isolated.slice(0,3).map(z=>{
  const r=rows.find(y=>y.number===z.number);
  return `<a href="#numbers/${z.folio}"><b>${z.folio}</b> · <code>${z.isolated}</code> → <i lang="la">${r.expansion}</i></a>`}).join('')}</div>
 <div class="duo">
 ${[['f1v',[77,978,1364,0,186],[76,2050,1374,0,344],'Знак на зелёном листе','В описании фигурирует буква g. Другие варианты — 5 и S. На лицевой стороне напротив неё промежуток между строками. Цвет растения сам по себе не доказывает, что это указание художнику.'],
 ['f66v',[193,1095,3090,0,960],[192,1840,3075,0,960],'Отдельный росчерк слева','Восемь отмечено справа. Слева видны угловатые и округлые линии. Передавать их буквами пока не удаётся. На встречной стороне нет соответствующей тёмной строки.']].map(([f,p,q,title,story])=>{
 const r=D.isolated.find(z=>z.folio===f);
 return `<div class="paper column"><div class="cap">${f} · оборот</div><h3>${title}</h3>
 ${crop(p,title,1.94)}<div class="spread small">${original(p[0],'Снимок 2014')} ${ext(r.voyager,'Снимок 2004')} ${ext(r.reference,'Описание')}</div>
 <p>${story}</p><details class="backq"><summary>Что напротив на ${f.slice(0,-1)}r</summary>
 <p>Снимок в исходной ориентации. При перевороте левая и правая стороны меняются местами. Увеличение и видимая площадь могут различаться.</p>${crop(q,'Место на лицевой стороне',1.94)}<p>${original(q[0])}</p></details></div>`
 }).join('')}
 </div>
 <details class="qintro"><summary>Как совмещены стороны и в чём остаётся сомнение</summary>
 <p>Совмещение каждой пары оценивалось по общим деталям вне спорного участка. В ближайших отложенных окнах среднее сходство превысило все 664 сдвинутых сравнения. Отдельные привязки ошибались более чем на 10 пикселей. Мы проверяли расстояние до штрихов на другой стороне при разных порогах.</p>
 <p>Для достаточно длинных и тёмных линий результат не подтверждает простое просвечивание целой пометы. У f66v отдельные слабые штрихи совпали чаще обычного при одном мягком критерии. Возможны частичное наложение и следы материала.</p>
 <p class="small"><a href="anchors/local_summary.tsv">Привязка</a> · <a href="anchors/shaped.tsv">Расстояния</a> · <a href="anchors/weak.tsv">Слабые следы</a></p></details>
 <div class="section-head"><h3>Ещё одна семёрка?</h3>${ext(dial+'#mark','Кольцо на f57v')}</div>
 <div class="duo"><div class="pair">
 <figure>${crop([187,2510,3360,0,370],'Отметка на f57v',1.55)}<figcaption>f57v · спорный знак</figcaption></figure>
 <figure>${crop([245,2540,3494,0,334],'Номер тетради 17',1.55)}<figcaption>f96v · <a href="#numbers/f96v">номер 17</a></figcaption></figure>
 </div><div class="column"><p>У знака на f57v нет трёх отчётливых частей, как у номера 17. Предлагали также букву G и запись ij. В соседнем кольце действительно есть повтор через 17 мест. Значения углового знака он не доказывает.</p>
 <div class="small">${ext('https://www.voynich.nu/writing.html','Обзор помет')} · ${ext('https://voynichanalysis.wordpress.com/2012/04/06/about-the-mark-on-f57v/','Другие чтения')}</div></div></div>
 <div class="section-head"><h3>Почему пропущены три числа</h3></div>
 <p>У тетради 12 не сохранился конец с ожидаемым номером. Тетрадей 16 и 18 в дошедшей до нас книге нет. Здесь показаны только сохранившиеся номера. Этот порядок относится к переплёту. По нему нельзя автоматически устанавливать авторский порядок работы над рисунками.</p>
 <p class="note small"><a href="anchors/marks.tsv">Все 17 помет</a> · <a href="anchors/claims.tsv">Пять сверяемых мест</a> · ${ext('https://www.voynich.nu/extra/sp_origin.html','Состав рукописи')} · ${ext('https://www.voynich.nu/folios.html','Реестр листов')} · ${ext('https://www.voynich.nu/gallery.html','Две съёмки')}</p>`;
 const move=target=>setHash('numbers/'+target.folio,false,true);
 $$('#qlist button').forEach(b=>b.onclick=()=>move(rows.find(r=>r.folio===b.dataset.quire)));
 clk('#back',()=>{if(ix>0)move(rows[ix-1])});
 clk('#forward',()=>{if(ix+1<rows.length)move(rows[ix+1])});
 clk('#compareQ',()=>move(other));
 $$('.backq').forEach(el=>el.ontoggle=()=>{if(el.open)resizePics()});
}


function traces(view='pair',id='',reveal='',subset=''){
 const data=D.traces;
 const page=r=>1006000+(+r.page);
 const coord=(r,full=false)=>[page(r),+r.x,+r.y,full?0:+r.angle,full?Math.max(+r.width*2.7,452):+r.width];
 const panel=['cards','arc'].includes(view)?view:'pair';
 const link=(where,text)=>`<a href="#traces/${where}" class="button action" ${where.split('/')[0]===panel?'aria-current="page"':''}>${text}</a>`;
 const title=`<div class="spread t-head"><h2>Развилка</h2><div class="row">${link('pair','Два ряда')}${link('cards','Проверить находки')}${link('arc/14','Верхняя дуга')}</div></div>`;
 const source=`<p class="small t-foot"><a href="find/README.md">Поиск по контурам</a> · <a href="spot/README.md">Поиск по окнам</a> · <a href="spot/inspected.tsv">Совпадения выше порога</a> · <a href="find/arcs.tsv">Измерения 61 штриха</a> · <a href="${dial}#sign/17">Кольцо f57v</a></p>`;
 const controls=(ix,n)=>`<div class="row">${nextButton('←','back',ix===0,'aria-label="Предыдущий пример"')}<span class="num">${ix+1} / ${n}</span>${nextButton('→','forward',ix>=n-1,'aria-label="Следующий пример"')}</div>`;
 if(panel==='pair'){
   const pic=(i)=>{const a=D.fragments['f57v.3/'+i],b=D.fragments['f57v.3/'+(i-1)],c=D.fragments['f57v.3/'+(i%68+1)];
    return [187,(b[1]+c[1])/2,(b[2]+c[2])/2,a[3],i===68?342:280]};
   root.innerHTML=title+`<p class="lead">На кольце маленький знак с двумя ветвями повторяется через 17 мест. На другой половине сложенного листа он стоит в столбике. Проверьте, как далеко можно читать по сходству.</p>
   <div class="t-pairs"><div class="t-quads">${[34,51,17,68].map(i=>`<figure>
    ${crop(pic(i),'Центр тройки — форма '+i,2.13)}<figcaption class="spread"><a class="locus" href="#text/f57v.3/${i}">f57v · ${i-1} – ${i%68+1}</a><span>${i===17?'I или c':i===51?'слабый штрих':i===68?'через разрыв':'отчётливая пара'}</span></figcaption></figure>`).join('')}</div>
    <div class="t-vert"><figure>${crop([192,346,1873,0,131],'Три знака на левом поле f66r',.57)}<figcaption>${go('f66r.38','f66r · 37–39')}</figcaption></figure><figure>${crop([192,349,2129,0,131],'Следующая тройка в том же столбце',.57)}<figcaption>${go('f66r.42','f66r · 41–43')}</figcaption></figure></div></div>
   <div class="duo t-desc"><article class="column"><h3>Два знака подряд</h3>
   <p>В каждой тройке на кольце смотрите на средний знак. Перед ним обычно <code>c</code>. После него при движении по часовой стрелке идёт <code>o</code>. Разбиение дано по ZL. Между 68 и 1 самый широкий пробел.</p>
   <p>В столбике читаем сверху вниз. В левой тройке после похожей пары стоит <code>x</code>. В правой первый знак замкнут, а третий похож на <code>l</code>. Этого достаточно, чтобы отвергнуть буквальное повторение всех трёх позиций.</p>
   <p class="hint">В ZL у формы № 38 код <code>@172;</code>, как на кольце. В IT там <code>r</code>. <a href="#traces/arc/16">Сравните со знаком № 44 в том же столбце</a>.</p></article>
   <article class="column"><h3>Где ещё встречается пара</h3>
   <p>Запрос составлен по кольцу. На f66r он находит левую тройку по первым двум знакам. На остальных 202 снимках две лучшие находки собраны из соседних строк.</p>
   <div class="t-mini">${[97,47].map(k=>{const r=data.S[k-1];return `<a href="#traces/cards/S${k}/yes">${crop(coord(r,true),r.address,1.66)}<span>${r.address} · раскрыть</span></a>`}).join('')}</div>
   <p class="small">Из 240 проб с численной добавкой знаков строгий поиск прошёл 39. На светлом фоне и среди чернил чувствительность различается. Уникальность пары не установлена.</p>
   <a href="#traces/cards/S1">Попробовать без номеров листов →</a></article></div>`+source;
   return
 }
 if(panel==='cards'){
   const all=[...data.S.map(r=>'S'+r.id),...data.F.map(r=>'F'+r.id)];
   const rec=k=>data[k[0]][+k.slice(1)-1];
   const options={all:['Обе серии',all],s:['Окна',all.filter(k=>k[0]==='S')],f:['Контуры',all.filter(k=>k[0]==='F')],
      discuss:['Со вторым просмотром',all.filter(k=>rec(k).decision==='review')],
      hits:['Выше порога · окна',Array.from(new Set(data.hits.map(r=>'S'+r.card)))],
      pilots:['Примеры с двух листов',all.filter(k=>['pilot','positive','negative'].includes(rec(k).source))]};
   if(!Object.hasOwn(options,subset))subset='all';
   const list=options[subset][1],ix=Math.max(0,list.indexOf(id)),k=list[ix],r=rec(k),open=reveal==='yes';
   const what={R:'Два знака рядом',D:'Два знака один под другим',Q:'Составной знак',Y:'Одна развилка'}[r.kind];
   const ref={R:coord(data.S[107]),D:coord(data.S[106]),Q:coord(data.F[23]),Y:coord(data.F[83])}[r.kind];
   const refresh=(key,show=false,set=subset)=>setHash('traces/cards/'+key+'/'+(show?'yes':'no')+'/'+set,true,false);
   const name=D.rows.find(v=>+D.pages[pageOf(v)]===page(r))?.[0];
   const dest=byId.has(r.address)?r.address:(group[pageId(r.address)]?.[0]?.[0]||name);
   const labels=({pilot:'Известное место',positive:'Известная пара',negative:'Известное ложное совпадение',repeat:'Повторная карточка',other:'Среди остальных снимков'})[r.source];
   const answer=r.note||(['pilot','positive'].includes(r.source)?'Одно из мест на двух исходных снимках.':r.decision==='match'?'Известная пара.':'При осмотре сходство не подтвердилось.');
   root.innerHTML=title+`<p class="lead">Сравните форму с образцом слева. Решите, целые ли это знаки. Откройте более широкое поле и проверьте, относятся ли они к одной записи.</p>
    <div class="spread t-select"><label>Серия <select id="trSet">${choices(Object.values(options).map(([v,y])=>v+' · '+y.length),subset,Object.keys(options))}</select></label>
    <select id="trId" aria-label="Номер карточки">${choices(list.map(v=>'№ '+v),k,list)}</select>${controls(ix,list.length)}</div>
    <div class="t-cards"><section class="column"><div class="spread"><h3>${what}</h3><span class="cap">${k[0]==='S'?'Окна':'Контуры'}</span></div>
    <div class="t-mini"><figure>${crop(ref,'Образец для сравнения',1)}<figcaption>Образец</figcaption></figure>
    <figure>${crop(coord(r),'Проверяемая форма',1,r.mirror==='1'?'reflect':'')}<figcaption>Карточка ${k}</figcaption></figure></div>
    <div class="spread"><button type="button" class="primary" id="trOpen" aria-expanded="${open}">${open?'Скрыть контекст':'Показать контекст'}</button>
    ${ix<list.length-1?'<button type="button" id="trNext">Дальше →</button>':''}</div>
    <p class="small">Некоторые примеры повёрнуты или отражены. Контекст всегда в исходном виде. На следующей карточке ответ снова скрыт. Значки S и F различают два опыта. В обоих встречаются повторы.</p></section>
    ${open?`<section class="column" id="trContext"><div class="spread"><h3>${dest?go(dest,r.address||pageId(dest)):''} ${esc(labels)}</h3>${original(page(r))}</div>
    ${crop(coord(r,true),'Поле вокруг кандидата',1.57)}
    <p>${esc(answer)}</p><p class="small">${r.mirror==='1'?'В запросе было отражение. ':''}Поворот ${Math.round(+r.angle)}°. ${r.decision==='review'?'Потребовался широкий вид. ':''}Ранг и метод в таблице <a href="${k[0]==='S'?'spot':'find'}/judgments.tsv"><code>${esc(r.rank)}</code></a>.${+r.duplicate?' Похожее окно на карточке S'+r.duplicate+'.':''}</p>
    </section>`:`<section class="column t-instr"><h3>На что смотреть</h3><p>Если две нижние ветви соединяются с дугой сверху, перед вами может быть обычная <code>r</code>. У <code>ch</code> спрятать можно правую половину знака. Встречаются и штрихи на листьях растений.</p>
    <p>Для пары по строке справа ожидаем <code>o</code>. Для столбца внизу — <code>x</code>. Сами обозначения условны.</p>
    <p class="small">В проверке участвовал один наблюдатель. Снимки одних и тех же мест могут встретиться дважды. Ответы показывают его оценку.</p></section>`}</div>`+source;
   change('#trSet',()=>{let set=$('#trSet').value;refresh(options[set][1][0],false,set)});
   change('#trId',()=>refresh($('#trId').value));
   clk('#back',()=>refresh(list[ix-1]));clk('#forward',()=>refresh(list[ix+1]));clk('#trNext',()=>refresh(list[ix+1]));
   clk('#trOpen',()=>{refresh(k,!open);if(!open&&innerWidth<790)$('#trContext').scrollIntoView({block:'start'})});
   return
 }

 const ix=Math.max(0,Math.min(60,(Math.floor(+id)||14)-1)),sel=data.A[ix];
 const num2=n=>(+n).toLocaleString('ru-RU',{minimumFractionDigits:2,maximumFractionDigits:2});
 const render=(r,mode)=>{
   const key=r.locus.replace('.w','.'),[f,p,w]=key.split('.');
   const fix=mode==='fix'?data.turn[3]:null;
   const angle=+(fix||r).angle,value=fix?fix.main:r.score;
   const shift=16,t=angle*Math.PI/180;
   const c=[page(r),+(fix||r).x-shift*Math.sin(t),+(fix||r).y-shift*Math.cos(t),angle,129];
   const text=({ring_r:'Обычное r на кольце',ring_Y:'Вилка на кольце',extra:'Другая строка на f57v',column:'Форма в столбике',local_r:'Ближайшее r',candidate_r:'Пограничная форма',test_r:'Проверочное r'})[r.kind];
   return `<article class="column t-hook"><div class="spread"><a class="locus" href="#text/${f}.${p}${w?'/'+w:''}">${esc(key)}</a><b>${num2(value)}</b></div>
   ${crop(c,key,1.21)}<div><div class="t-meter" role="img" aria-label="Сила следа ${num2(value)}"><i style="width:${Math.min(100,+value/90*100)}%"></i></div></div>
   <div><b>${fix?'Поворот и новый центр':text}</b><p class="small">При сдвиге центра от ${num2(fix?fix.low:r.min_shift)} до ${num2(fix?fix.high:r.max_shift)} · ${original(page(r))}</p></div></article>`;
 };
 const move=i=>setHash('traces/arc/'+(i+1),true,false);
 root.innerHTML=title+`<p class="lead">У обычного <code>r</code> от вершины развилки вверх уходит чернильная дуга. У формы № 38 в столбике след дуги слабее. Проверьте это на соседнем <code>r</code> и других примерах.</p>
 <div class="spread t-select"><label>Сравнить <select id="trArc">${choices(data.A.map(r=>r.id+' · '+r.locus.replace('.w','.')),sel.id,data.A.map(r=>r.id))}</select></label>
 ${controls(ix,data.A.length)}</div>
 <div class="thirds t-hooks">${render(sel)}${render(ix===13?data.A[5]:data.A[13])}${sel.revised?render(sel,'fix'):render(ix===15?data.A[0]:data.A[15])}</div>
 ${sel.revised?`<p class="hint">Эта строка идёт справа налево на снимке. Если только развернуть запрос на 180°, получаем ${num2(data.turn[1].main)}. Если только перенести центр к развилке, получаем ${num2(data.turn[2].main)}. Правая карточка совмещает обе поправки. В зачёт вошли исходные 4,81. <a href="find/turn.tsv">Все четыре измерения</a>.</p>`:''}
 <div class="section-head"><h3>Как читать числа</h3><div class="row"><a href="#traces/arc/17">Бледное r</a> <a href="#traces/arc/29">Ошибка ориентации</a></div></div>
 <div class="duo"><p>У развилки перебираем 1 260 дуг. Для каждой делим штрих на пять частей и замеряем контраст самой слабой из них. Оставляем лучший результат. Длина полоски показывает контраст в уровнях зелёного канала. Проверяем также сдвиги точки отсчёта на три пикселя.</p>
 <p>У 40 из 41 дополнительного <code>r</code> значение выше, чем на f66r.38. Единственный промах — перевёрнутый пример на f85r2. Для него показано и исправленное чтение. Числа описывают то, что видно сейчас. Стёртая дуга или особое начертание остаются возможными.</p></div>`+source;
 change('#trArc',()=>move(+$('#trArc').value-1));clk('#back',()=>move(ix-1));clk('#forward',()=>move(ix+1));
}

