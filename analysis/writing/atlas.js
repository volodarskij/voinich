"use strict";
const $=q=>document.querySelector(q);
const D=JSON.parse($('#data').textContent), IM=JSON.parse($('#images').textContent);
$('#images').remove();$('#data').remove();
const main=$('#content'),dialog=$('#viewer'),S=D.sources;
const indexBy=(arr,key)=>Object.fromEntries(arr.map(x=>[x[key],x]));
const P=indexBy(D.panels,'panel'),SC=indexBy(D.scans,'oid'),BO=indexBy(D.sheets,'key'),TH=indexBy(D.thumbnails,'oid');
const unique=a=>[...new Set(a)];
const list=s=>(s||'').trim().split(/[\s,]+/).filter(Boolean);
const norm=s=>String(s??'').toLocaleLowerCase('ru').replaceAll('ё','е').trim();
const esc=s=>String(s??'').replace(/[<>"'&]/g,k=>({'<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;','&':'&amp;'}[k]));
const safe=s=>{try{return decodeURIComponent(s||'')}catch(e){return ''}};
const titlecase=s=>s?s[0].toLocaleUpperCase('ru')+s.slice(1):'';
const comma=x=>String(x).replace('.',',');
const num=x=>Number(x).toLocaleString('ru');
const numsort=(a,b)=>a.localeCompare(b,'ru',{numeric:true});
const srcImg=f=>{if(!Object.hasOwn(IM,f))throw Error('Missing image '+f);return 'data:image/jpeg;base64,'+IM[f]};
function img(f,alt,lazy=true){return `<img ${lazy?'loading="lazy"':''} decoding="async" src="${srcImg(f)}" alt="${esc(alt)}">`}
function link(uri,caption,cls='',tip=''){
 if(!uri||!/^https?:\/\//.test(uri))return '';
 return `<a href="${esc(uri)}" class="${cls}" target="_blank" rel="noopener noreferrer" title="${esc(tip||caption)}">${esc(caption)} <span aria-hidden="true">↗</span></a>`
}
const go=(path,txt,cls='tag')=>`<a href="#${esc(path)}" class="${cls}">${esc(txt)}</a>`;
function refs(ids){return `<div class="links">${(Array.isArray(ids)?ids:list(ids)).map(id=>{
 const s=S[id];if(!s)throw Error('Missing reference '+id);return link(s.url,s.label,'cit',s.work+' · '+s.location)}).join('')}</div>`}
function info(c){return `<div class="small">${c}</div>`}
const row=c=>`<div class="row">${c}</div>`,links=c=>`<div class="links">${c}</div>`;
function badge(s,cls='label'){return `<span class="${cls}">${esc(s)}</span>`}
const intro=(id,h,desc='')=>`<div class="eyebrow">${esc(id)}</div><h1>${esc(h)}</h1>${desc?`<p class="lead">${desc}</p>`:''}`;
const note=(body,warn=false)=>`<div class="notice${warn?' warn':''}">${body}</div>`;
const details=(label,content,open=false)=>`<details ${open?'open':''}><summary>${esc(label)}</summary>${content}</details>`;
function kv(data){return `<dl class="keyvalue">${data.map(([a,b])=>`<dt>${esc(a)}</dt><dd>${b||'—'}</dd>`).join('')}</dl>`}
function table(headers,data,c=''){return `<div class="scroll tablebox ${c}"><table><thead><tr>${headers.map(x=>`<th scope="col">${x}</th>`).join('')}</tr></thead><tbody>${data.map(r=>'<tr>'+r.map(v=>`<td>${v===undefined||v===''?'—':v}</td>`).join('')+'</tr>').join('')}</tbody></table></div>`}
function tabs(rows){return `<div class="tabs">${rows.map(([path,caption,on])=>go(path,caption,on?'on':'')).join('')}</div>`}
function stats(items){return `<div class="metrics">${items.map(([v,k,route])=>`<${route?'a href="#'+route+'"':'div'}><strong class="number">${esc(v)}</strong>${esc(k)}</${route?'a':'div'}>`).join('')}</div>`}
const leafOf=k=>k?.match(/^f\d+/)?.[0]||'';
function loci(x){return list(x.loci).flatMap(k=>Object.hasOwn(P,k)?[k]:D.panels.filter(a=>leafOf(a.panel)===k).map(a=>a.panel))}
function panelLink(k,cls='folio',label=k){return Object.hasOwn(P,k)?go('panel/'+k,label,cls):esc(label)}
function panelRow(ks){return row(ks.map(k=>panelLink(k,'tag code')).join(''))}
const panelHand=p=>p.hand==='3?'?'3?':p.hand;
const thumbfile=o=>TH[o].filename;
const handNames={1:'Рука 1',2:'Рука 2',3:'Рука 3',4:'Рука 4',5:'Рука 5','2→3':'Смена 2 → 3','3?':'Рука 3 под вопросом'};
const hasHand=(a,b)=>!b||a===b||(['2','3'].includes(b)&&a==='2→3')||(b==='3'&&a==='3?');
const blank=msg=>`<div class="empty">${esc(msg||'Совпадений нет. Измените запрос или снимите один из фильтров.')}</div>`;
const button=(act,what,k='',cls='')=>`<button type="button" class="${cls}" data-act="${act}" data-key="${esc(k)}">${esc(what)}</button>`;
const inline=(text)=>esc(text).replace(/\b(f(?:[0-9]+[vr][0-9]*|Ros))(\.\d+(?:–\d+)?)?(?!\w)/g,(m,k)=>panelLink(k,'folio',m));
function search(hay,s){
 const haystack=norm(hay);
 return norm(s).split(/\s+/).every(t=>haystack.includes(t))
}
function dataText(obj){return Object.entries(obj).filter(([k,v])=>v&&!String(v).startsWith('http')&&!['image','source','html'].includes(k)).map(([k,v])=>v).join(' ')}
const roles={'Сверка':'status blue','Измерение':'status','Гипотеза':'status warm','Спор':'status warm','Оценка':'label','Сообщение':'label','Наблюдение':'status','Атрибуция':'status blue'};
function evidence(x,withPlaces=true){
 const ps=loci(x);
 return `<section class="entry" id="obs-${x.id}"><div class="between"><div class="row">${badge(x.status,roles[x.status])}${badge(x.topic)}</div>${go('observation/'+x.id,x.id,'code')}</div>
 <p>${inline(x.finding)}</p><p class="limit">${inline(x.limit)}</p>
 ${withPlaces&&ps.length?panelRow(ps):''}${refs(x.sources)}</section>`
}
const evs=(ids,withPlaces=true)=>'<div class="stack">'+list(ids).map(id=>evidence(D.evidence.find(x=>x.id===id),withPlaces)).join('')+'</div>';
function source(s){
 let count=D.evidence.filter(x=>list(x.sources).includes(s.id)).length;
 return `<section class="entry"><div class="between">${row(badge(s.id,'status')+badge(s.date)+badge(s.kind))}${count?go('evidence/ref/'+s.id,`В реестре · ${count}`):''}</div>
 <h3>${link(s.url,s.work)}</h3><div>${esc(s.author)}</div><p class="small">${esc(s.location)}</p><p>${esc(s.note)}</p></section>`
}
function picker(k,name,choices,text='Все'){
 return `<label>${esc(name)}<select name="${k}"><option value="">${esc(text)}</option>${choices.map(v=>{const [key,label]=Array.isArray(v)?v:[v,v];return `<option value="${esc(key)}">${esc(label)}</option>`}).join('')}</select></label>`
}
const phands=()=>picker('hand','Почерк',Object.entries(handNames));
const pquires=()=>picker('quire','Тетрадь',unique(D.panels.map(p=>p.quire)));
const uniqBy=(arr,k)=>unique(arr.map(a=>a[k]).filter(Boolean)).sort(numsort);
function filterBox(placeholder,selectors=''){
 return `<div class="filter" id="filters"><label class="grow">Искать в разделе<input type="search" autocomplete="off" name="q" maxlength="160" placeholder="${esc(placeholder)}"></label>${selectors}${button('reset','Сбросить')}</div><div id="results"></div>`
}
let after=()=>{},localFilter=null;
const viewCache=new Map();
function filterable(rows,cond,draw,limit=24,initial={},suffix=''){
 after=()=>{
  const el=$('#filters'),out=$('#results');
  let saved=viewCache.get(location.hash),pg=saved?.pg||1;
  let fields=[...el.querySelectorAll('input,select')];
  for(let f of fields)f.value=(saved?.values||initial)[f.name]||'';
  function paint(){
   const state=Object.fromEntries(fields.map(f=>[f.name,f.value]));
   const data=rows.filter(v=>cond(v,state));
   const last=Math.max(1,Math.ceil(data.length/limit));pg=Math.max(1,Math.min(last,pg));
   const shown=data.slice((pg-1)*limit,pg*limit);
   const nearby=Array.from({length:last},(_,i)=>i+1).filter(i=>i===1||i===last||Math.abs(i-pg)<=2);
   const pager=last<2?'':`<div class="pagination">${pg>1?button('pg','←',pg-1):''}${nearby.map((n,i)=>(n-nearby[i-1]>1?'…':'')+button('pg',n,n,n===pg?'primary':'')).join('')}${pg<last?button('pg','→',pg+1):''}</div>`;
   out.innerHTML=`<div class="between summary"><span role="status">Найдено ${num(data.length)} из ${num(rows.length)}${suffix}</span>${last>1?'Страница '+pg+' из '+last:''}</div>`+(shown.length?draw(shown,state):blank())+pager;
   viewCache.set(location.hash,{pg,values:state});
  }
  localFilter=(what,value)=>{
   if(what==='reset'){for(let f of fields)f.value='';pg=1}
   if(what==='pg')pg=+value;
   paint();if(what==='pg')el.scrollIntoView({block:'start'})
  };
  el.addEventListener('input',()=>{pg=1;paint()});
  paint()
 }
}
function pager(prev,next){
 return `<div class="pager">${prev?go(prev[0],'← '+prev[1]):'<span></span>'}${next?go(next[0],next[1]+' →'):''}</div>`
}
const credit='Beinecke Rare Book and Manuscript Library, Yale University, MS 408';

const typeNames={COL:'Возможный цвет',FOL:'Карандаш',LET:'Буквы',MAR:'Поля',MON:'Месяцы',OTH:'Другое',SCR:'Штрихи',SEQ:'Ряды и колонки',WRI:'Владение'};
const layouts={
 f1r_title:['f1r.6','Две части ряда','Левую группу и правое окончание разметили как соседние записи. Само расположение ещё не устанавливает заголовок.'],
 f42r_centred:['f42r.6','Посередине','Короткая группа занимает середину свободной части строки. В ZL это тип Pc.'],
 f42r_rightj:['f42r.23','У правой кромки','Строка типа Pr. Сопоставьте с центрированной строкой той же страницы.'],
 f88v:['f88v.15–20','Левая колонка','Равномерное начало рядов. Возможно, часть крайних знаков написана ещё до заполнения остального пространства.'],
 f105r:['f105r.9–11','Короткая строка','Сравните изменение плотности письма и положение короткого ряда над абзацем. По оттенку нельзя датировать переход.']
};
const eds=id=>D.mccrone_eds.filter(x=>x.id===String(id));
const labname=x=>eds(x.sample)[0].spot;
const fieldBy=indexBy(D.fields,'sample');
function labframe(x){
 if(!x.width)return '';
 return `<span class="box" style="left:${50-x.width/8.88}%;top:${50-x.height/5.92}%;width:${100*x.width/444}%;height:${100*x.height/296}%;transform:rotate(${-Number(x.rotation_deg)}deg)"></span>`
}
const photos=[
 ...D.sights.map(x=>({...x,section:'sights',type:x.category})),
 ...D.clips.filter(x=>Object.hasOwn(layouts,x.name)).map((x,i)=>({...x,id:'L'+(i+1),section:'layout',type:'Расположение',locus:layouts[x.name][0],title:layouts[x.name][1],note:layouts[x.name][2],refs:'WR ZL IV Y3',image:'yc_'+x.name+'.jpg',source_detail:x.source})),
 ...D.marks.map(x=>({...x,section:'marks',type:x.mark,title:x.locus+' · '+x.mark,extra:'Группы '+x.word_ids.replaceAll(x.locus+'.w','')+' · '+x.coord_source+' · оценка разметки '+x.geometry})),
 ...D.rare.map(x=>({...x,section:'rare',type:'pe и fe',title:x.locus+' · '+x.words,note:x.discussion,extra:'ZL '+x.zl_form+' · IT '+x.it_form})),
 ...D.margins.map(x=>({...x,section:'margins',type:typeNames[x.type]||x.type,title:x.reading})),
 ...D.qmarks.map(x=>({...x,section:'qmarks',type:'Номер',title:'Тетрадь '+x.quire})),
 ...D.book.map((x,i)=>({...x,id:'K0'+(i+1),panel:'',section:'book',type:'Книга',note:'Каталог Йеля · '+x.label+' · кадр '+x.oid,refs:'Y2 Y4 BIND DUL1'})),
 ...D.letters.map(x=>({...x,section:'letters',type:x.glyph,title:'Рука '+x.hand+' · '+x.glyph,note:D.hands.find(h=>h.hand===x.hand)[x.glyph==='iin'?'n':x.glyph],extra:'Указатель '+x.ref+' · '+x.locator+' · участок 172 × 158 пикселей'})),
 ...D.fields.map(x=>({...x,id:'F'+x.sample,section:'lab',type:'Проба '+x.sample,panel:x.panel||x.side,image:x.source,title:'№ '+x.sample+' · '+labname(x),refs:'MC MCm Y3',extra:x.width?'Рамка соответствует полю микроскопа, внутри которого взяли материал. Точная точка не указана.':'Положение не установлено. Указана только сторона.'})),
 ...D.thumbnails.map(x=>({...x,id:'T'+x.oid,section:'thumbnail',type:'Кадр',panel:list(x.panels)[0],image:x.filename,title:'Кадр '+x.oid,note:'Панели на снимке · '+x.panels,refs:'Y3 Y4',roi:x.url}))
];
const photoBy=indexBy(photos,'id');
function zoomButton(x,cls='media'){
 if(x.section==='lab'&&cls==='media')cls='media fieldfit';
 return `<button type="button" class="${cls}" data-act="zoom" data-key="${x.id}" aria-label="Увеличить · ${esc(x.panel+' '+x.title)}">${img(x.image,x.panel+' '+x.title)}${x.section==='lab'?labframe(x):'<span class="plus" aria-hidden="true">+</span>'}</button>`
}
function xlinks(x,complete=false){
 const sc=SC[x.oid];
 return links(
  link(x.roi,'Фрагмент')+link(sc?.catalog,'Йель · '+x.oid)+link(x.micro,'Микрофото')+link(x.explorer,'На странице')+link(x.source_detail,'Пример автора')+
  (complete?link(sc?.jpg,'Полный JPG')+link(P[x.panel]?.page_notes,'Описание')+link(x.interlinear,'Чтения'):'')
 )
}
function photoCard(x){
 return `<section class="card album">${zoomButton(x)}
 <div class="info"><div class="between">${panelLink(x.panel)}${badge(x.type)}</div><h3>${esc(x.title)}</h3>
 ${x.extra?info(esc(x.extra)):''}<p>${inline(x.note)}</p>${xlinks(x)}${refs(x.refs)}</div></section>`
}
function deck(arr,cls=''){return `<div class="grid ${cls}">${arr.map(photoCard).join('')}</div>`}
let modalImg='',zoomFactor=1,modalFocus=null;
function mapCorner(x){
 if(x.section==='thumbnail'||x.section==='book'||!TH[x.oid])return '';
 const s=SC[x.oid],rect=x.roi.match(/\/(\d+),(\d+),(\d+),(\d+)\//);
 if(!rect)return '';
 const [,left,top,w,h]=rect.map(Number);
 const mark=x.sample==='16'?'':('<span class="box" style="left:'+(left*100/s.width)+'%;top:'+(top*100/s.height)+'%;width:'+(w*100/s.width)+'%;height:'+(h*100/s.height)+'%;min-width:3px;min-height:3px"></span>');
 return '<figure class="inset"><div class="figure">'+img(thumbfile(x.oid),'Расположение на кадре '+x.oid,false)+mark+'</div><figcaption>'+(mark?'Фрагмент на кадре':'Место неизвестно')+'</figcaption></figure>'
}
function openPhoto(key,who=null){
 const x=photoBy[key];
 if(!x)return;
 if(who)modalFocus=who;
 modalImg=key;zoomFactor=1;
 const others=photos.filter(y=>y.section===x.section),idx=others.indexOf(x);
 $('#modalTitle').innerHTML=`${esc(x.panel)} · ${esc(x.title)} <small>${idx+1}/${others.length}</small>`;
 $('#inside').innerHTML=`<div class="zoomcanvas"><div class="figure">${img(x.image,x.title,false)}${x.section==='lab'?labframe(x):''}</div></div>
 <div class="zoomfooter"><div class="between">${row(button('zoomprev','←','-1')+button('zoomnext','→','1')+button('enlarge','Увеличить ×2')+((x.section==='lab'&&x.width)?button('frame','Скрыть рамку'):''))}
 ${row((x.panel?panelLink(x.panel,'tag','Открыть '+x.panel):'')+(x.sample?go('lab/'+x.sample,'Проба № '+x.sample):''))}</div>
 <div class="localmap">${mapCorner(x)}<div><p>${inline(x.note)}</p>${x.extra?info(esc(x.extra)):''}${xlinks(x,true)}${refs(x.refs)}${info(credit)}</div></div></div>`;
 if(!dialog.open)dialog.showModal();
 dialog.scrollTop=0
}
function turnPhoto(step){
 const x=photoBy[modalImg];if(!x)return;
 const items=photos.filter(y=>y.section===x.section);
 openPhoto(items[(items.indexOf(x)+step+items.length)%items.length].id)
}
function magnify(b){
 let wrap=$('.zoomcanvas .figure'),im=wrap.querySelector('img');
 if(!im.naturalWidth)return;
 if(zoomFactor===1)wrap.dataset.base=im.getBoundingClientRect().width;
 zoomFactor=zoomFactor===4?1:zoomFactor*2;
 wrap.classList.toggle('zoom',zoomFactor!==1);
 im.style.width=zoomFactor===1?'':Math.round(+wrap.dataset.base*zoomFactor)+'px';
 b.textContent=zoomFactor===4?'Вписать':'Увеличить ×'+(2*zoomFactor);
 let view=$('.zoomcanvas');
 view.scrollLeft=(view.scrollWidth-view.clientWidth)/2;view.scrollTop=(view.scrollHeight-view.clientHeight)/2
}
dialog.addEventListener('close',()=>{modalImg='';if(modalFocus?.isConnected)modalFocus.focus({preventScroll:true});modalFocus=null;$('#inside').replaceChildren()});
dialog.addEventListener('click',e=>{if(e.target===dialog){const b=dialog.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)dialog.close()}});
document.addEventListener('keydown',e=>{if(dialog.open&&modalImg&&(e.key==='ArrowLeft'||e.key==='ArrowRight')){e.preventDefault();turnPhoto(e.key==='ArrowRight'?1:-1)}});
function pair(ids,caption){
 let a=list(ids).map(k=>photoBy[k]);
 return `<figure class="pair">${a.map(x=>`<button data-act="zoom" data-key="${x.id}" aria-label="Увеличить ${x.panel}">${img(x.image,x.panel+' '+x.title)}</button>`).join('')}<figcaption>${panelLink(a[0].panel)} · ${panelLink(a[1].panel)} &nbsp; ${esc(caption)}</figcaption></figure>`
}

const routes=[
 ['home','Начало'],['read','Досье'],['panels','Листы'],['lab','Лаборатория'],['hands','Почерки'],['photos','Фрагменты'],['order','Сборка'],['evidence','Наблюдения'],['sources','Источники']
];
const paths=[
 ['panel/f26r','Один лист, шесть проб','Сопоставьте текст, контур, три краски и номер листа. Для этой же кожи есть радиоуглеродное измерение.','F1'],
 ['hands/k','Кто держал перо','Сравните изгибы перекладин в пяти предполагаемых почерках и проверьте границы применимости этой схемы.','V43'],
 ['order/20/LD14','Что соединяет сгиб','Разложите тетрадь 20 по двойным листам и посмотрите, почему в одном из вариантов она начинается на f105r.','V28'],
 ['photos/marks','Исправление или клякса','На странице f112r сразу два разных места в первой строке. В одном заподозрили исправление, в другом стирание.','M06'],
 ['lab/el/Cu','Откуда взялась медь','Отдельно проверьте синий азурит, зелёную краску и примеси в тёмных чернилах.','F4'],
 ['photos/margins','Другие надписи','Ряды цифр, латинские буквы внутри рисунков, месяцы и смешанные строки на последних страницах.','A07']
];
function home(){
 return `<section class="hero"><div class="copy"><div class="eyebrow">Бейнеке · MS 408 · Атлас</div>
 <h1>Как писали манускрипт Войнича</h1>
 <p>Что расскажут о работе писца штрих пера, отверстие в пергамене или капля краски на соседней странице?</p>
 ${row(go('read/0','Читать досье','cta')+go('panel/f26r','Разобрать f26r','cta alt'))}</div>
 <a class="plate" href="#panel/f26r">${img(photoBy.V25.image,'Строки окружают развилку растения на f26r',false)}<span>f26r · Строки у развилки →</span></a></section>
 ${stats([[227,'панелей для чтения','panels'],[20,'лабораторных проб','lab'],[D.evidence.length,'наблюдений и проверок','evidence'],[Object.keys(S).length,'записей в реестре','sources']])}
 <h2>С чего начать</h2><div class="grid">${paths.map(([to,title,desc,id])=>`<a class="card album touch compact" href="#${to}"><div class="media">${img(photoBy[id].image,title)}</div><div class="info"><h3>${title} →</h3><p>${desc}</p></div></a>`).join('')}</div>
 <h2>Что установлено и где остаются вопросы</h2><div class="grid">
 <section class="card">${badge('Измерение','status')}<h3>1404–1438</h3><p>Календарный интервал для четырёх проб пергамена при модели общего возраста и охвате 95,4 %. Чернила этим способом не датировали.</p>${go('lab/c14','Четыре даты')}</section>
 <section class="card">${badge('Заключение лаборатории','status')}<h3>Четыре места письма</h3><p>Вероятны железогалловые чернила с камедью. Мы связали с основными строками пробы № 1, 6, 9 и 13. Для № 16 нет уверенной привязки.</p>${go('lab/core','Сравнить состав')}</section>
 <section class="card">${badge('Сверка двух транскрипций','status blue')}<h3>175 против 17</h3><p>Столько первых и вторых строк из 204 содержат EVA p или f по ZL. В IT результат близок, 176 против 18. Значение этих знаков неизвестно.</p>${go('hands/lines','Проверить строки')}</section></div>
 <h2>Две половины одного двойного листа</h2>
 <div class="grid twin">${pair('V01 V02','Один кусок пергамена. Сейчас между этими страницами находится пара 79/80.')}
 <section class="card"><h3>Положение рисунка и порядок чтения</h3><p>Если убрать внутреннюю пару, каналы слева встречаются с двумя продолжениями справа. На обеих половинах пергамена можно было работать в развороте.</p><p>Такая деталь ещё не определяет, как читали готовую книгу. Сравните пять пар, предложенных Лейфилдом и Дэвис, с нынешними разворотами.</p>${row(go('order/pairs','Сопоставить пятна и линии')+go('read/10','Разбор статьи'))}${refs('LD26 LDpdf ORDER')}</section></div>
 ${note('Все фотографии и таблицы открываются локально. Нажмите на номер страницы для перехода к материалам по ней. В поиске можно указать, например, <b>f26r</b>, <b>f112r.1</b>, <b>цинк</b> или <b>сгиб</b>. Адреса после знака # ведут к разделам внутри этого файла.')}
 <h2>Главы досье</h2><div class="grid twin">${D.chapters.map((c,i)=>go('read/'+i,String(i+1).padStart(2,'0')+' · '+c.title,'entry touch')).join('')}</div>`
}
const readerSteps=[
 ['V25','panel/f26r','Все следы на f26r'],['V19 V20','lab/c14','Радиоуглеродные пробы'],['F1 F6 F9 F13','lab/core','Шесть спектров в сравнении'],
 ['F4 F10 F7','lab/el/Cu','Присутствие меди'],['V11 V12','photos/sights/Слои','Галерея пересечений'],['V24 V38','photos/sights/Схемы','Надписи на схемах'],
 ['V29 V43','hands','Сравнить почерки'],['V26 V39','hands/lines','Проверить первые строки'],['M06 M09','photos/marks','Галерея правок'],
 ['Q01 Q09 Q20','order/book','Нумерация и строение'],['V01 V02','order/20/LD14','Проверка порядка тетрадей'],['A07 A14 A46','photos/margins','Весь список приписок'],
 ['A01 A02','evidence/topic/Происхождение','Что известно о происхождении'],['V34','evidence/topic/Способ записи','Сравнить гипотезы'],['V21','sources','Все источники']
];
function reader(id){
 const i=Number(id||0),c=D.chapters[i]||D.chapters[0];
 const toc=D.chapters.map((a,j)=>`<a class="sideitem ${j===c.id?'on':''}" href="#read/${j}"><b>${String(j+1).padStart(2,'0')}</b> ${esc(a.title)}</a>`).join('');
 const [photoset,to,action]=readerSteps[c.id];
 const media=list(photoset).map(k=>photoBy[k]);
 const preview=c.id===10?pair(photoset,'Фрагменты у одного сгиба.'):`<div class="grid ${media.length===2?'twin':media.length===4?'four':''}">${media.map(x=>`<figure class="compact">${zoomButton(x)}<figcaption>${panelLink(x.panel)} · ${esc(x.title)}</figcaption></figure>`).join('')}</div>`;
 const prev=D.chapters[c.id-1],next=D.chapters[c.id+1];
 return `<div class="board article"><aside class="sidebar"><h4>Досье · 15 глав</h4>${toc}</aside>
 <article class="reader"><div class="tocSmall">${details('Содержание · глава '+(c.id+1)+' из 15',toc)}</div>
 <div class="eyebrow">Глава ${c.id+1} / ${D.chapters.length} · MS 408</div><h1>${esc(c.title)}</h1>
 ${preview}<div class="tabs">${go(to,action+' →','on')}</div>
 <div class="prose">${c.html}</div>${row(go(to,action)+go('sources','Реестр источников'))}
 ${pager(prev&&['read/'+prev.id,prev.title],next?['read/'+next.id,next.title]:['home','Начало'])}</article></div>`
}
const sections={
 sights:['Детали','Сгибы, обрезы, отверстия, слои краски, особые строки и направления на схемах. Выберите тему, чтобы сопоставить похожие места.'],
 layout:['Разметка','Пять примеров размещения групп и строк из подборки Зандбергена. Точно различать время соседних штрихов по цвету нельзя.'],
 marks:['Правки','Сорок мест на 38 строках. Сюда входят вопросы разметчиков ZL, фотоподборка Зандбергена и дополнительные наблюдения. Метки B, C и D относятся к качеству координат в Explorer.'],
 rare:['pe и fe','Пятнадцать мест, где пробел, скобки и составные коды меняют счёт. Запятая в EVA обозначает неуверенный разделитель. Даже один пример может зависеть от выбора варианта.'],
 margins:['Поля и пометы','Десять панелей с возможными указаниями цвета, двенадцать названий месяцев и другие записи. Поставленный в фильтре почерк относится к основному письму самой панели.'],
 qmarks:['Номера тетрадей','Семнадцать номеров в одинаковых окнах. У тетради 12 не сохранилась вторая половина, тетради 16 и 18 утрачены. Сравните места и форму окончаний.'],
 book:['Переплёт','Девять дополнительных кадров, включая форзацы, корешок и обрезы. На фотографиях видны и более поздние изменения.'],
 letters:['Начертания','По два примера для каждой из пяти предполагаемых рук для k, iin и f. Подборка иллюстративная. Для сравнения по столбцам откройте раздел «Почерки».']
};
function gallery(section,kind){
 const key=Object.hasOwn(sections,section)?section:'sights';
 const arr=photos.filter(x=>x.section===key);
 const samples=Object.fromEntries(Object.keys(sections).map(k=>[k,photos.filter(x=>x.section===k).length]));
 const filters=picker('type','Тип',uniqBy(arr,'type'))+(key!=='book'?phands()+pquires():'');
 filterable(arr,(x,v)=>(!v.type||x.type===v.type)&&hasHand(P[x.panel]?.hand,v.hand)&&(!v.quire||P[x.panel]?.quire===v.quire)&&search(dataText(x),v.q),
  a=>deck(a,['layout','book'].includes(key)?'twin':''),18,{type:kind});
 return intro('Галерея · 205 деталей',sections[key][0],esc(sections[key][1]))+
 tabs(Object.keys(sections).map(k=>['photos/'+k,sections[k][0]+' · '+samples[k],k===key]))+
 row(go('lab','Ещё 18 снимков мест отбора проб')+go('panels','Миниатюры 204 кадров')+
 (key==='marks'?go('read/8','Как отличить правку'):key==='letters'?go('hands','Рядом по почеркам'):key==='sights'?go('order/pairs','Пары по сгибам'):''))+
 filterBox('Номер, слово или признак',filters)
}

function panelTile(p,mini=false){
 const oid=list(p.oids)[0];
 const flags=(p.c14_leaf==='1'?badge('¹⁴C','status'):'')+(p.msi==='1'?badge('Спектр','status blue'):'')+(p.samples_on_panel?badge('Проба','status warm'):p.panel==='f116v'?badge('№ 16?','status warm'):'');
 return `<a class="tile ${mini?'mini':''}" href="#panel/${p.panel}">${img(thumbfile(oid),p.panel+' · '+SC[oid].yale_label)}
 <div class="between"><b>${p.panel}</b>${badge('Тетр. '+p.quire)}</div>
 <small>${esc(titlecase(p.theme))}</small><small>Почерк ${esc(p.hand)} · ${esc(p.currier==='-'?'без класса':p.currier)}</small>
 ${flags?row(flags):''}</a>`
}
const tiles=(a,mini=false)=>`<div class="tilegrid">${a.map(p=>panelTile(p,mini)).join('')}</div>`;
const groupedPlates=photos.filter(x=>x.section!=='thumbnail'&&x.section!=='lab'&&x.panel);
const withPhotos=new Set(groupedPlates.map(x=>x.panel));
function panelMatches(p,query){
 const k=norm(query).replace(/^ф(?=[0-9])/,'f');
 if(/^f?\d+$/.test(k))return k.replace('f','')===leafOf(p.panel).slice(1);
 if(/^f\d+[rv]\d*$/i.test(k)||k==='fros')return norm(p.panel)===k||norm(p.side)===k;
 return search(dataText(p),k)
}
function panels(category,id){
 const selectors=pquires()+phands()+picker('theme','Раздел',uniqBy(D.panels,'theme'))+
 picker('currier','Кёрриер',['A','B',['-','Нет класса']])+
 picker('flag','Материал',[['lab','Есть проба'],['c14','Радиоуглерод'],['msi','Спектральный кадр'],['detail','Крупный фрагмент'],['edit','Возможная правка'],['margin','Доп. записи']]);
 filterable(D.panels,(x,v)=>{
  const flags={lab:x.samples_on_panel||x.panel==='f116v',msi:x.msi==='1',c14:x.c14_leaf==='1',detail:withPhotos.has(x.panel),
               edit:D.marks.some(m=>m.panel===x.panel),margin:D.margins.some(m=>m.panel===x.panel)};
  return (!v.quire||v.quire===x.quire)&&hasHand(x.hand,v.hand)&&(!v.theme||v.theme===x.theme)&&
   (!v.currier||v.currier===x.currier)&&(!v.flag||flags[v.flag])&&panelMatches(x,v.q)
 },a=>tiles(a),30,category==='quire'?{quire:id}:category==='flag'?{flag:id}:category==='hand'?{hand:id}:{});
 return intro('Постраничный указатель','Листы и панели','Откройте страницу, чтобы увидеть всю пару, снимки, сведения о письме и источники. У раскладных листов один и тот же кадр Йеля может соответствовать нескольким панелям.')+
 row(go('panel/f26r','f26r · шесть проб')+go('panel/fRos','fRos · «Розетки»')+go('panels/flag/msi','10 спектральных кадров')+go('order/book','Карта тетрадей'))+
 filterBox('f26r, 26, 26/31, fRos',selectors)+
 note('<b>Как устроен указатель.</b> Метка ¹⁴C относится к коже обеих сторон листа. «Спектр» указывает на опубликованную мультиспектральную съёмку. Почерк обозначен по схеме Дэвис, класс A/B взят из постраничного указателя. «Рука 3» в фильтре учитывает и спорную f116v, смешанная f115r попадает в обе свои группы. Для номера 16 на f116v известна только сторона.')+refs('PAGES DS ZL IT IV D22 Y3')
}
function shotPreview(p,oid,hot){
 const sc=SC[oid];
 return `<figure class="preview"><div class="figure">
 <button class="viewimg" style="border:0;padding:0;display:block;background:transparent;cursor:zoom-in" data-act="zoom" data-key="T${oid}">${img(thumbfile(oid),sc.yale_label,false)}</button>
 ${hot.filter(r=>r.oid===oid&&r.cx&&hot.find(t=>t.pdf_page===r.pdf_page)===r).map(r=>{
    const here=hot.filter(v=>v.pdf_page===r.pdf_page);
    const marks=here.map(v=>`<a href="#lab/${v.sample}" title="Проба ${v.sample} · ${esc(labname(v))}">${v.sample}</a>`).join(' / ');
    return `<span class="mark" style="left:${r.cx*100/sc.width}%;top:${r.cy*100/sc.height}%">${marks}</span>`
 }).join('')}
 </div><figcaption>${esc(sc.yale_label)} · ${sc.oid} · ${sc.width} × ${sc.height} пикс.</figcaption>
 ${links(link(sc.catalog,'В каталоге')+link(sc.jpg,'Оригинал JPG'))}
 ${list(sc.panels).length>1?info('Весь кадр · '+list(sc.panels).map(k=>panelLink(k)).join(', ')):''}
 ${hot.some(r=>r.oid===oid&&r.cx)?info('Номера проб отмечают центры полей. Два номера в одном поле ведут к разным пробам.'):''}</figure>`
}
function recordList(items){return '<div class="stack">'+items.map(x=>evidence(x)).join('')+'</div>'}
function tTable(arr){
 return table(['Знак','Снимок и панели','Метка базы','Левый верхний угол','Ширина × высота','Деталь'],arr.map(x=>[
  esc(x.glyph),esc(x.oid)+' · '+list(x.panels_on_scan).map(k=>panelLink(k)).join(' '),
  esc(x.archive_scribe)+' · '+esc(x.archive_hand),x.x+', '+x.y,x.width+' × '+x.height,link(x.roi,'№ '+x.annotation)
 ]),'tight')
}
function panel(key){
 if(!Object.hasOwn(P,key))return results(key);
 const p=P[key],i=D.panels.indexOf(p),prev=D.panels[i-1],next=D.panels[i+1];
 const here=groupedPlates.filter(x=>x.panel===key);
 const samples=D.fields.filter(x=>(x.panel||x.side)===key);
 const refsHere=D.evidence.filter(x=>loci(x).includes(key));
 const alt=D.top_panels.filter(x=>x.panel===key);
 const tim=D.timm.filter(x=>list(x.panels_on_scan).includes(key));
 const sheet=BO[p.sheet],sibs=list(sheet.panels).filter(k=>k!==key);
 const msi=p.msi==='1';
 const clip=here.length?'<h2>Детали на этой панели</h2>'+deck(here):'';
 return row(go('panels','← Все листы')+go('panels/quire/'+p.quire,'Тетрадь '+p.quire)+go('order/book/'+p.quire,'Схема сгибов')+go('search/'+p.panel,'Везде по '+p.panel))+
 `<div class="between" style="margin-top:19px"><h1>${p.panel} · ${esc(p.theme)}</h1>${row((prev?panelLink(prev.panel,'tag','← '+prev.panel):'')+(next?panelLink(next.panel,'tag',next.panel+' →'):''))}</div>
 <div class="board"><div>${list(p.oids).map(o=>shotPreview(p,o,samples)).join('')}</div>
 <div>${row(badge('Двойной лист '+p.sheet,'status')+badge(handNames[p.hand]||p.hand,'status blue')+badge(p.currier==='-'?'Без класса Кёрриера':'Кёрриер '+p.currier)+(msi?badge('Спектральная съёмка','status blue'):'')+(p.c14_leaf==='1'?badge('Проба ¹⁴C','status warm'):''))}
 ${p.caution?note(esc(p.caution),true):''}
 ${kv([['Указатель',link(p.page_notes,'Описание '+p.panel)+' · '+link(p.interlinear,'Чтения по строкам')],
 ['Остальные панели пары',panelRow(sibs)],['Класс RZ',esc(p.rz_class)],['Заголовок ZL','Почерк '+esc(p.zl_hand||'—')+', класс '+esc(p.zl_lang||'—')],
 ['Записи ZL','Всего '+p.zl_all+' · абзацные '+p.zl_P+' · подписи '+p.zl_L+' · круговые '+p.zl_C+' · радиальные '+p.zl_R],
 ['Записи IT',p.it_present?esc(p.it_present)+(p.it_present!==p.it_all?' (в файле '+p.it_all+' с учётом служебной позиции)':''):'Панели в этом файле нет'],
 ['Открытые разметки',link(S.ZL.url,'ZL3b')+' · '+link(S.IT.url,'IT2a')+' · '+link(S.IV.url,'IVTFF')]])}
 ${msi?note('<b>Серия RIT.</b> Открыты мультиспектральные материалы этой панели. Здесь показан обычный цветной кадр. '+links(link(S.MSI.url,'Исходные файлы')+link(S.D24.url,'Разбор Дэвис')+link(S.MSview.url+'#'+key,'Просмотрщик'))):''}
 ${p.c14_leaf==='1'?note('Проба края пергамена f'+leafOf(key).slice(1)+' относится к основе листа с обеих сторон. '+go('lab/c14','Показать даты')):''}
 ${samples.length?'<h3>Лабораторные пробы</h3>'+row(samples.map(x=>go('lab/'+x.sample,'№ '+x.sample+' · '+labname(x))).join('')):''}
 ${!samples.length&&p.mc_samples_on_side?info('Для этой стороны в целом указаны № '+esc(p.mc_samples_on_side)+'. По микрофото их относят к другой панели.'):''}
 ${!samples.length&&!p.mc_samples_on_side?info('На эту панель не приходится ни одна из 20 пронумерованных микропроб McCrone.'):''}
 ${alt.length?details('Первые две обычные строки',table(['Файл','Строка 1','p / f','Строка 2','p / f'],alt.map(a=>[a.src,a.first,+a.first_pf?'есть':'нет',a.second,+a.second_pf?'есть':'нет']))+go('hands/lines','Как считали')):''}
 ${tim.length?details('Разметка Тимма на кадре · '+tim.length,info('Если на одном снимке несколько панелей, приведены все рамки данного кадра. Цифра в базе может расходиться с атрибуцией Дэвис. Открытие отдельного знака требует интернета.')+tTable(tim)+refs('TA Y3')):''}
 </div></div>${clip}
 ${refsHere.length?'<h2>Свидетельства по листу · '+refsHere.length+'</h2>'+recordList(refsHere):note('Для этой панели не составлена отдельная карточка наблюдения. Доступны ссылки на скан и постраничное описание, а также соседние части того же листа.')}
 <h2>На том же куске пергамена</h2>${tiles(list(sheet.panels).map(k=>P[k]),true)}
 ${pager(prev&&['panel/'+prev.panel,prev.panel],next&&['panel/'+next.panel,next.panel])}
 ${refs('PAGES Y3 Y4 D22 RZ ZL IT')}`
}

const coreIDs=['1','6','9','13'], labTabs=[['samples','Места отбора'],['core','Основной текст'],['compare','Сравнить две точки'],['el','20 элементов'],['matrix','30 спектров'],['c14','Даты пергамена']];
const labpanel=x=>panelLink(x.panel||x.side);
const sampleLink=k=>go('lab/'+k,'№ '+k,'folio');
const allSymbols=D.elements.map(t=>t.symbol);
function measure(x,k,sigma=true){
 const p=x[k+'_wt_pct'],q=x[k+'_sigma_wt_pct'];
 return p?comma(p)+(sigma&&q?' ± '+comma(q):''):'—'
}
function matrix(data,symbols,errors=true){
 return table(['Спектр','Проба','Панель','Материал',...symbols.map(k=>go('lab/el/'+k,k,'folio'))],data.map(x=>[
  link(x.eds_url,x.fig),sampleLink(x.id),labpanel(fieldBy[x.id]),esc(x.spot),...symbols.map(k=>measure(x,k,errors))
 ]),'tight numeric')
}
function samples(){
 const a=D.fields.map(x=>({...x,...{kind:eds(x.sample)[0].kind,spot:labname(x)}}));
 filterable(a,(x,v)=>(!v.kind||v.kind===x.kind)&&(!v.place||v.place===(x.panel||x.side))&&
   search(dataText(x)+' '+eds(x.sample)[0].interpretation_ru,v.q),data=>`<div class="grid">${data.map(x=>sampleCard(x)).join('')}</div>`,21);
 return note('В таблице I отчёта McCrone есть 20 номеров. Общие поля у пар 11/12 и 17/18 показаны дважды по разным веществам. Красная рамка выделяет <b>поле микрофотографии</b>. Внутри рамки точка снятия частицы неизвестна. Для № 16 положение не установлено.')+
 refs('MC MCm MCa MCb Y3')+filterBox('Проба, вещество, страница',picker('kind','Тип материала',uniqBy(a,'kind'))+picker('place','Панель',unique(a.map(x=>x.panel||x.side)).sort(numsort)))
}
function sampleCard(x){
 const y=photoBy['F'+x.sample];
 return `<section class="card album"><div class="sampleview" style="display:block">${zoomButton(y,'viewimg')}</div>
 <div class="info"><div class="between" style="margin-top:11px">${labpanel(x)}${badge(x.status,x.status==='совпадает'?'status':'status warm')}</div>
 <h3>${go('lab/'+x.sample,'№ '+x.sample+' · '+labname(x),'')}</h3>
 <p>${esc(eds(x.sample)[0].interpretation_ru)}</p>${row(go('lab/'+x.sample,'Открыть анализ →')+(x.micro?link(x.micro,'Фото лаборатории'):''))}</div></section>`
}
function sample(k){
 const x=fieldBy[k],a=eds(k),v=a[0];
 const syms=allSymbols.filter(t=>a.some(d=>d[t+'_wt_pct']));
 const tabs=table(['Элемент',...a.map(d=>link(d.eds_url,d.fig))],syms.map(t=>[
  go('lab/el/'+t,t+' · '+D.elements.find(z=>z.symbol===t).ru,'folio'),...a.map(d=>measure(d,t))
 ]),'tight numeric');
 const which=D.evidence.filter(z=>loci(z).includes(x.panel||x.side)&&['Чернила','Краски','Нумерация','Приписки'].includes(z.topic));
 const issue=x.sample==='16'?'№ 16 имеет обозначение «текст» по отчёту, но в сравнение основного письма не входит.':x.sample==='7'?'Из всех совпадений эта привязка наименее надёжна. Не отождествляйте коричневую линию в рамке с буквой.':'';
 return `<div class="between">${row(sampleLink(k)+labpanel(x)+badge(v.kind)+badge(x.status,x.status==='совпадает'?'status':'status warm'))}
 ${row((+k>1?go('lab/'+(+k-1),'← № '+(+k-1)):'')+(+k<20?go('lab/'+(+k+1),'№ '+(+k+1)+' →'):''))}</div>
 <h2 style="margin-top:18px">№ ${k} · ${esc(v.spot)}</h2>
 <div class="sampleview"><figure>${zoomButton(photoBy['F'+k],'viewimg')}<figcaption>${x.width?'Рамка соответствует полю микроскопа. Нажмите для увеличения и отключения рамки.':'Верхняя часть f116v без указания точки.'}</figcaption></figure>
 <div><h3 style="margin-top:0">Состав по отчёту</h3><p>${esc(v.interpretation_ru)}</p>${x.locus?row(list(x.locus).map(s=>panelLink(x.panel,'tag',s)).join('')):''}
 ${kv([['Указано в отчёте',esc(x.side)+' · '+comma(v.vertical_cm)+' см '+esc(v.from_vertical_edge)+', '+comma(v.horizontal_cm)+' см '+esc(v.from_horizontal_edge)],
 ['Сверка с кадром',esc(x.note)],['Координаты',x.width?'Центр ('+x.cx+', '+x.cy+') · '+x.width+' × '+x.height+' пикс. на кадре '+x.oid:'Положение не установлено']])}
 ${links(link(v.table_url,'Таблица I')+link(x.micro,'Микрофотография')+link(x.roi,'Фрагмент Йеля')+link(SC[x.oid].catalog,'Кадр целиком'))}
 </div></div>${issue?note(issue,true):''}
 <h3>Массовые доли и σ, %</h3>${info('Номер в заголовке столбца открывает страницу спектра. Доли нормированы для каждой области отдельно. Прочерк означает отсутствие записи в таблице.')}
 ${tabs}${row(go('lab/compare/'+v.fig+'/'+(a[1]?.fig||(v.fig==='1B'?'6B':'1B')),'Сравнить две точки')+go('lab/matrix','Матрица всех проб')+go('lab/core','Сравнение письма')+go('panel/'+(x.panel||x.side),'К странице '+(x.panel||x.side)))}
 ${which.length?'<h3>Связанные наблюдения</h3>'+recordList(which):''}${refs('MC MCm MCa MCb')}`
}
function mainInk(){
 const a=D.mccrone_eds.filter(x=>coreIDs.includes(x.id));
 return `<h2>Четыре участка основного письма</h2><p class="lead">Шесть измеренных областей. Одна проба относится к странице почерка 1, три — к почерку 2. Сравнить все пять почерков по этим данным нельзя.</p>
 <div class="grid four">${coreIDs.map(k=>sampleCard(fieldBy[k])).join('')}</div>
 <h3>Массовые доли, %</h3>${matrix(a,['Fe','S','Cu','Zn','Ca','K','P','Hg'],false)}
 ${note('На f78r две точки почти одинаковы по железу, но различаются по сере почти втрое. Элементный состав отдельной частицы не задаёт рецепт чернил на всей странице. Прочерк означает отсутствие опубликованного значения.')}
 ${row(go('lab/compare/9B/9C','Сравнить 9B и 9C')+go('lab/16','Почему исключена № 16')+go('lab/el/Fe','Где ещё есть Fe')+go('read/2','Как интерпретировать анализ'))}
 <h3>Наблюдения и ограничения</h3>${evs('I02 I05 I13 I15 I09')}`
}
function element(sym){
 const e=D.elements.find(x=>x.symbol===sym)||D.elements[0];sym=e.symbol;
 let key=sym+'_wt_pct',rows=D.mccrone_eds.filter(x=>x[key]).sort((a,b)=>+b[key]-a[key]);
 return `<div class="elementbar">${D.elements.map(x=>`<a href="#lab/el/${x.symbol}" class="${e===x?'on':''}"><b>${x.symbol}</b><small>${esc(x.ru)}</small></a>`).join('')}</div>
 <h2>${e.symbol} · ${e.ru}</h2><div class="grid twin"><div class="card"><h3>Где обнаружен</h3><p>${inline(e.finding)}</p></div><div class="card"><h3>Возможное происхождение</h3><p>${inline(e.origin)}</p>${refs(e.refs)}</div></div>
 ${stats([[e.n_sample+' / 20','проб с записью'],[e.n_points+' / 30','спектров с записью'],[e.n_core_points+' / 6','в основном письме'],[comma(e.max_wt_pct)+' %','наибольшая доля']])}
 <h3>Все значения для ${e.symbol}</h3>
 ${info('Сортировка по убыванию массовой доли. Длина полоски показана относительно максимума этого элемента. Показаны только записи из таблиц. Охристая полоса выделяет шесть измерений основного письма, если элемент в них указан.')}
 ${table(['Спектр','Проба','Где','Что измеряли','Массовая доля ± σ, %'],rows.map(r=>[
  link(r.eds_url,r.fig),sampleLink(r.id),labpanel(fieldBy[r.id]),esc(r.spot)+(r.id==='16'?' (место спорно)':''),
  measure(r,sym)+`<div class="track"><i class="${coreIDs.includes(r.id)?'alt':''}" style="width:${r[key]/e.max_wt_pct*100}%"></i></div>`
 ]),'tight')}
 ${note('Измерение относится к конкретному участку частицы. Проценты отражают состав высохшего материала и сопутствующих примесей. Они не показывают содержание элемента в жидкой краске. Наличие элемента не доказывает конкретное химическое соединение или географию рудника.')}
 ${refs('MC MCa MCb EPA EPG')}`
}
function carbon(){
 function ranges(s){return s.split(' ').map(g=>{const [w,v]=g.split(':');return w.replace('-','–')+' ('+comma(v)+' %)' }).join('<br>')}
 const years=[1300,1340,1380,1420,1460];
 const rail=(times,accent=false)=>`<div style="position:relative;background:#e2e8de;height:17px;border-radius:4px;min-width:190px">${times.split(' ').map(seg=>{
 const [a,b]=seg.split(':')[0].split('-').map(Number);return `<span style="display:block;position:absolute;inset-block:0;border-radius:3px;left:${(a-1300)/1.6}%;width:${(b-a)/1.6}%;background:${accent?'#984324':'#14685c'}" title="${a+'–'+b}"></span>`
 }).join('')}</div>`;
 return `<h2>Четыре листа, пять измерений</h2>
 <p>Проба f68 разделена на две порции. В сводную оценку вошла порция после обработки растворителем. В последней строке ниже — результат модели общего возраста четырёх проб. Два диапазона в одной строке относятся к одной пробе.</p>
 ${table(['Лист','Возраст BP','<div class="between" style="flex-wrap:nowrap;gap:12px">'+years.map(y=>'<span>'+y+'</span>').join('')+'</div>','95,4 % · календарные годы'],
 [...D.c14.map(d=>[panelLink('f'+d.leaf+(d.leaf==='68'?'r1':'r'))+(d.solvent==='0'?' *':''),d.age_BP+' ± '+d.sd_BP,rail(d.ranges_95_4_AD_pct,d.solvent==='0'),ranges(d.ranges_95_4_AD_pct)]),
 ['<b>Общая оценка</b>','516 ± 18',rail('1404-1438',true),'<b>1404–1438</b>']],'tight')}
 ${info('* Отдельная порция без растворителя. Горизонтальные полосы показывают границы интервалов. Плотность внутри каждого участка меняется, высота полосы её не отражает. BP означает условные радиоуглеродные годы до 1950 года.')}
 ${note('1404–1438 — интервал для возраста пергамена в объединённой модели. Дата нанесения текста этим исследованием не получена.',true)}
 ${refs('C14 C14r IC OX')}
 <h3>Место и состояние пробы</h3>${table(['Код','Край, см','Исходная масса, мг','После обработки, мг','δ¹³C, ‰','68,2 % · календарные годы'],D.c14.map(d=>[d.code,d.edge_cm,comma(d.received_mg),comma(d.treated_mg),comma(d.delta13C_permil),ranges(d.ranges_68_2_AD_pct)]),'tight')}
 ${evs('P04 P05 P06 P07')}`
}
function lab(mode,sym,second){
 const single=Object.hasOwn(fieldBy,mode);
 const k=single?'samples':labTabs.some(t=>t[0]===mode)?mode:'samples';
 return intro('Материалы рукописи','Лаборатория')+tabs(labTabs.map(([v,t])=>['lab/'+v,t,v===k]))+
  (single?sample(mode):k==='core'?mainInk():k==='compare'?compareSpectra(sym,second):k==='el'?element(sym):k==='matrix'?
   '<h2>Таблицы SEM–EDS</h2>'+info('Массовая доля ± σ, %. Прочерк означает отсутствие значения в опубликованной таблице. Нажмите на элемент для сравнения по убыванию или на спектр для просмотра скана. Прокручивайте таблицу по горизонтали.')+
   matrix(D.mccrone_eds,allSymbols)+refs('MC MCa MCb EPA EPG')+evs('I13 I14'):k==='c14'?carbon():samples())
}

function linesView(code,which){
 const src=code==='IT'?'IT':'ZL',m=which==='later'?'later':'pf';
 const q=D.top_check.filter(x=>x.src===src&&x.metric===m),base=q[0],rr=D.top_panels.filter(x=>x.src===src);
 const modes={10:'Только первая',11:'Обе строки','00':'Обе без p / f','01':'Только вторая'};
 const typ=x=>x['first_'+m]+x['second_'+m];
 const bar=(n,cap,c='')=>n+' / '+cap+`<div class="track"><i class="${c}" style="width:${n*100/cap}%"></i></div>`;
 filterable(rr,(x,v)=>(!v.kind||v.kind===typ(x))&&(!v.hand||x.hand===v.hand)&&(!v.quire||v.quire===P[x.panel].quire)&&search(dataText(x),v.q),
 arr=>table(['Панель','Рука','Пара','Строка 1','Строка 2','p / f','Сверка'],arr.map(x=>[
  panelLink(x.panel),esc(x.hand),x.sheet,x.first,x.second,modes[typ(x)],link(P[x.panel].interlinear,'Строки')]),'tight'),30);
 return `<h2>Первые две строки</h2><p>На каждой панели взяты первые две записи P0 или P1 в порядке транскрипции. Ищем знак p или f хотя бы один раз в строке. Сочетания cph и cfh исключены. Пометы абзацев не используются.</p>
 ${tabs(['ZL','IT'].map(k=>['hands/lines/'+k+'/'+m,k==='ZL'?'ZL3b':'IT2a',src===k]))}
 ${tabs(['pf','later'].map(k=>['hands/lines/'+src+'/'+k,k==='pf'?'Целая строка':'Пропустить первую группу',m===k]))}
 ${stats([[base.first_only,'только в первой'],[base.second_only,'только во второй'],[base.both,'в обеих'],[base.neither,'в обеих отсутствуют']])}
 ${table(['Рука','Строка 1','Строка 2','Пар листов','Перевес первой / второй / равны'],q.map(x=>[
 x.hand==='all'?'<b>Все</b>':x.hand,bar(x.first,x.panels),bar(x.second,x.panels,'alt'),x.sheets,x.first_more+' / '+x.second_more+' / '+x.tied
 ]),'tight')}
 ${note('Панели могут относиться к одному и тому же двойному листу. Для f115r обе первые строки входят в начальную часть, приписанную руке 2. Исключение f94v.5–6 относится к сравнению <b>каждого абзаца</b>. Это не первые строки всей панели.')}
 ${row(go('read/7','О проверке')+go('photos/rare','Редкие сочетания')+go('panel/f94v','Открыть f94v'))}${refs('ZL IT IV ST22 FE22')}
 <h3>Все 204 сравнения</h3>${filterBox('Панель или номер пары',picker('kind','Положение',Object.entries(modes))+picker('hand','Рука',['1','2','3','4','5'])+pquires())}`
}
const handsTabs=[['k','Знак k'],['iin','Окончание iin'],['f','Знак f'],['test','Сверка по форме'],['base','База Тимма'],['lines','Первые строки']];
function hands(mode,a,b){
 const k=handsTabs.some(x=>x[0]===mode)?mode:'k';
 const top=intro('Палеография · Схема Дэвис','Как различают почерки')+tabs(handsTabs.map(([m,t])=>['hands/'+m,t,m===k]));
 if(k==='lines')return top+linesView(a,b);
 if(k==='base'){
  filterable(D.timm,(x,v)=>(!v.letter||v.letter===x.glyph)&&(!v.h||v.h===x.archive_scribe)&&
    (Object.hasOwn(P,v.q)?list(x.panels_on_scan).includes(v.q):search(dataText(x),v.q)),tTable,30);
  return top+`<p class="lead">1 684 области на 201 кадре. В таблице сохранены исходные номера групп архива Тимма. Координаты отсчитаны в пикселях от левого верхнего угла кадра. Отдельные миниатюры знаков открываются на сервере Йеля.</p>`+
   refs('TA TT Y3')+details('Ограничения и расхождения с Дэвис',evs('H11 H12'))+
   filterBox('Панель, кадр или номер области',picker('letter','Класс формы',uniqBy(D.timm,'glyph'))+picker('h','Метка в базе',['1','2','3','4','5']))
 }
 if(k==='test')return top+intro('Собственная сверка','Различимые группы и ограничения','Убирали из обучения по целой тетради. К какой из двух групп ближе формы на двойных листах, которых модель ещё не видела?')+
   note('Сопоставление с меткой даёт 14 из 15 на первой выборке и 15 из 15 на второй. Но в избранной группе даже без изображения можно предсказать 15 из 15 меток по статусам обработки k. Это ограничивает выводы о людях, работавших над книгой.',true)+
   row(go('read/6','Метод и результаты')+go('hands/base','Разметка Тимма'))+'<h3>Путь проверки</h3>'+evs('H13 H14 H15 H17 H18 H19 H16');
 const form=k==='iin'?'n':k;
 return top+`<p class="lead">У каждой группы выбраны два примера в окне 172 × 158 пикселей. Интересующий знак находится вблизи центра. Нажмите на него для увеличения. В iin сравнивается обратная дуга конечного n.</p>
 <div class="mosaic">${D.hands.map(h=>`<section class="card"><h3>Рука ${h.hand}</h3>
 ${photos.filter(x=>x.section==='letters'&&x.glyph===k&&x.hand===h.hand).map(x=>`<figure>${zoomButton(x)}<figcaption>${panelLink(x.panel)} · ${esc(x.ref)} · ${link(x.roi,'кадр')}</figcaption></figure>`).join('')}
 <p>${esc(h[form])}</p>${info(esc(h.scope))}<p>${go('panels/hand/'+h.hand,'Листы руки '+h.hand)}</p></section>`).join('')}</div>
 ${note('У 225 панелей в указателе стоит одна метка почерка. Дополнительно f115r делится после строки 12 между руками 2 и 3. На f116v метка 3 остаётся спорной. Номера обозначают наборы признаков, по ним нельзя датировать отдельные записи.')}
 ${refs('D20 D22 PAGES TA VA VG VL Y3')}
 <h2>Где проверять границы почерков</h2>
 ${deck(['V29','V43'].map(id=>photoBy[id]),'twin')}<h3>Спор о числе рук</h3>${evs('H02 H10 H04 H07 H08')}`
}
function bookMap(part){
 const wanted=part&&D.sheets.some(s=>s.quire===part)?part:'';
 return `<p>В каждой тетради сверху вниз идут пары от внешней к внутренней. Цветные метки обозначают почерк основного текста по указателю. Для многопанельных развёрток один номер листа может дать несколько адресов.</p>
 ${row(go('order/book','Все')+unique(D.sheets.map(r=>r.quire)).map(q=>go('order/book/'+q,q,q===wanted?'tag primary':'tag')).join(''))}
 ${stats([['18','сохранившихся тетрадей'],['52','двойных листа с учётом неполных'],['14','пропусков фолиации'],['17','номеров тетрадей','photos/qmarks']])}
 <div style="margin-top:22px">${unique(D.sheets.map(r=>r.quire)).filter(q=>!wanted||wanted===q).map(q=>{
  const qmark=D.qmarks.find(m=>m.quire===q);
  return `<section class="quire"><div><h3>Тетрадь ${q}</h3>${qmark?`<div class="compact">${zoomButton(photoBy[qmark.id])}</div>${panelLink(qmark.panel)}`:info(q==='12'?'Номер утрачен':'Не сохранилась')}</div>
  <div class="stack">${D.sheets.filter(s=>s.quire===q).map(s=>`<div class="sheet"><strong class="code">${s.key}</strong>
  <div class="row">${list(s.panels).map(k=>`<span class="label">${panelLink(k)} · ${esc(P[k].hand)}</span>`).join('')}
  ${s.missing?badge('Нет '+list(s.missing).join(', '),'status warm'):''}
  ${s.note?info(esc(s.note)):''}</div></div>`).join('')}
  ${q==='13'||q==='20'?row(go('order/'+q+'/LD14','Варианты порядка чтения →')):''}</div></section>`
 }).join('')}</div>${refs('PAGES Y2 DS LD26 D25 Y3')}
 <h3>Обложка и шитьё</h3>${row(go('photos/book','Виды корешка и обложки')+go('photos/qmarks','Сравнить номера'))}${evs('B04 B05 B06 B07 B08')}`
}

function bookPairs(){
 return `<p class="lead">Первый кадр каждой пары — участок у правого края оборота, второй — у левого края лицевой стороны другой половины. Это сопоставление краёв, точного совмещения по масштабу и деформации кожи нет.</p>
 ${refs('LD26 LDpdf ORDER D25 PP26 Y3')}
 ${[['V01 V02','Каналы у внутреннего сгиба'],['V03 V04','Цветок у края'],['V05 V06','Капли и край фигуры'],['V07 V08','Слабые пятна'],['V09 V10','Нынешний разворот']].map(([ids,title])=>{
 let parts=list(ids).map(k=>photoBy[k]);
 return `<h3>${esc(title)} · ${parts[0].sheet}</h3><div class="grid twin">${pair(ids,title)}<div class="card">${parts.map(x=>`<p>${panelLink(x.panel)} · ${esc(x.note)}</p>${xlinks(x)}`).join('')}</div></div>`
 }).join('')}
 ${evs('C07 C08 C09')}`
}
const fixed=(n,k=3)=>Number(n).toFixed(k).replace('.',',');
function orderExperiment(q,id,code,unit,edge){
 const outline=D.order_outlines.filter(x=>x.quire===q);
 const versions=outline.filter(x=>x.version!=='bound');
 const kind=unit==='triples'?'triples':'words',src=code==='IT'?'IT':'ZL',metric=src+'_'+kind;
 const scoreKey=src==='IT'?'IT2a':'ZL3b',m=kind==='words'?'целые группы':'тройки букв';
 const ss=D.sheets.filter(x=>x.quire===q&&x.leaves_left==='2');
 const pairs=Object.fromEntries(ss.map(x=>[x.lower,x.higher]));
 const trials=D.order_trials.filter(x=>x.quire===q&&x.src===src&&x.unit===kind&&x.part==='all');
 const alt=trials.find(x=>x.order===id?.replaceAll('-',' '));
 const ref=alt?null:(outline.find(x=>x.version===id)||versions[0]);
 const path=(order,sc=src,u=kind,l=null)=>`order/${q}/${order}/${sc}/${u}${l===null?'':'/'+l}`;
 const view=alt?alt.order.replaceAll(' ','-'):ref.version;
 const isBound=view==='bound';
 const low=alt?list(alt.order):list(ref.folds).map(t=>t.split('/')[0]);
 const seq=isBound?list(ref.leaves):low.flatMap(a=>[a,pairs[a]]);
 const spreads=seq.slice(1).map((b,j)=>D.order_view.find(t=>t.quire===q&&t.left===seq[j]&&t.right===b));
 const avg=a=>a.reduce((s,x)=>s+Number(x[metric]),0)/a.length;
 const full=avg(spreads),between=avg(spreads.filter(x=>x.joined==='0')),same=avg(spreads.filter(x=>x.joined==='1'));
 const trial=isBound?null:trials.find(x=>x.order===low.join(' '));
 const sel=Number.isInteger(+edge)&&+edge>=0&&+edge<spreads.length?+edge:0;
 const active=spreads[sel],a='f'+active.left+'v',b='f'+active.right+'r';
 const mini=k=>img(thumbfile(list(P[k].oids)[0]),k);
 const move=(i,j)=>{
  const t=low.slice();[t[i],t[j]]=[t[j],t[i]];return path(t.join('-'))
 };
 const handles=low.map((a,i)=>{
  const frozen=q==='20'&&a==='103',canNext=i<low.length-(q==='20'?2:1);
  return `<div class="row" style="gap:3px;padding:5px 9px;border:1px solid var(--line);border-radius:8px;background:var(--plain)">
  ${i&&!frozen?go(move(i,i-1),'‹','tag'):''}
  <b class="code">${a}/${pairs[a]}</b>${canNext?go(move(i,i+1),'›','tag'):''}</div>`
 }).join('');
 const compare=versions.map(t=>{
  const z=D.order_scores.find(x=>x.quire===q&&x.version===t.version&&x.src===src&&x.unit===kind&&x.part==='all');
  const g=D.order_boundaries.filter(x=>x.quire===q&&x.version===t.version&&x.src===src&&x.unit===kind&&x.space==='split');
  const nests=D.order_nesting.filter(x=>x.quire===q&&x.version===t.version&&x.src===src&&x.unit===kind&&x.scope==='all');
  return [go(path(t.version),'f'+t.leaves.split(' ')[0]+'r','folio'),z.rank+' / 120',g.find(x=>x.mode==='end_start').rank+' / 120',g.find(x=>x.mode==='start_end').rank+' / 120',
   ...nests.map(x=>num(+x.above+1)+' / '+num(x.total))]
 });
 const high=trials.reduce((b,t)=>+t.avg>+b.avg?t:b);
 const bestRank=D.order_paired.find(x=>x.quire===q&&x.src===src&&x.unit===kind&&x.part==='all');
 const versionsName=x=>x.version==='bound'?'Нынешний переплёт':'Табл. '+x.version.slice(2)+' · f'+x.leaves.split(' ')[0]+'r';
 return `<p class="lead">Проверьте, как меняется сходство соседних страниц при перестановке двойных листов. Верхние числа в эксперименте — наш расчёт по частотам знаков. Метод авторов статьи приведён отдельно ниже.</p>
 ${tabs(outline.map(x=>[path(x.version),versionsName(x),view===x.version]))}
 <div class="between">${tabs([['ZL','ZL3b'],['IT','IT2a']].map(([s,t])=>[path(view,s,kind,sel),t,s===src]))}
 ${tabs([['words','Целые группы'],['triples','Тройки букв']].map(([u,t])=>[path(view,src,u,sel),t,u===kind]))}</div>
 ${isBound?note('Сейчас двойные листы вложены друг в друга. Для перестановки выберите один из вариантов из статьи.'):`<div class="card"><h4>${alt?'Ваш порядок':'Двойные листы по порядку чтения'}</h4>
 ${row(handles)}<div style="margin-top:11px">${info('Кнопки ‹ и › меняют соседние пары местами. '+(q==='20'?'Пара 103/116 остаётся последней, так что f116v в расчёт не входит.':'Учитываются все пять уцелевших двойных листов.'))}</div></div>`}
 ${stats([[fixed(full),'среднее по разворотам'],[fixed(same),'внутри одного листа'],[fixed(between),'между листами'],[isBound?'—':trial.rank+' / 120','место среди отдельных пар']])}
 <div class="between" style="margin-top:17px">${info(scoreKey+' · '+m+' · '+spreads.length+' разворотов · чем выше значение, тем ближе состав текста')}
 ${go(path(high.order.replaceAll(' ','-')),'Самый высокий балл')}</div>
 <h3>Последовательность разворотов</h3>
 ${info('Нажмите на разворот. Зелёная полоса отмечает половины одного и того же куска пергамена, охристая — выбранное место. Лента прокручивается по горизонтали.')}
 <div class="flow">${spreads.map((x,j)=>{
   const l='f'+x.left+'v',r='f'+x.right+'r';
   return `<a class="${+x.joined?'joined':''} ${sel===j?'active':''}" href="#${path(view,src,kind,j)}"><div class="row" style="gap:1px;flex-wrap:nowrap">${mini(l)}${mini(r)}</div><div class="between">${l} · ${r}<b>${fixed(x[metric])}</b></div></a>`
 }).join('')}</div>
 <section class="card"><div class="between">${row(panelLink(a,'tag')+panelLink(b,'tag')+badge(+active.joined?'Один двойной лист':'Два разных листа',+active.joined?'status':'label'))}
 ${row((sel?go(path(view,src,kind,sel-1),'← Назад'):'')+(sel<spreads.length-1?go(path(view,src,kind,sel+1),'Далее →'):''))}</div>
 ${table(['Разворот','ZL · группы','IT · группы','ZL · тройки','IT · тройки'],[[a+' + '+b,...['ZL_words','IT_words','ZL_triples','IT_triples'].map(k=>fixed(active[k],4))]],'tight')}
 ${a==='f78v'&&b==='f81r'?pair('V01 V02','Совпадение у сгиба'):a==='f76v'&&b==='f83r'?pair('V05 V06','Обсуждаемое продолжение рисунка'):''}
 </section>
 <h3>Что получается при смене условий</h3>
 ${info('Места порядков из статьи по нашему расчёту. Слева сравнение полных страниц и третей страниц, справа — увеличение числа способов вложения. В знаменателе число возможных порядков.')}
 ${table(['Начало','Вся страница','Конец и начало','Начало и конец','С вложением','С обратным сгибом'],compare,'tight')}
 ${note('Если независимо менять соответствие правых и левых половин, действительные пары получают место <b>'+bestRank.rank+' из '+bestRank.total+'</b> по выбранной мере. Это проверка связи текста с куском кожи. Порядок чтения таким способом не восстанавливается.')}
 <h3>Числа из публикации</h3>
 ${table(['Вариант','Листы по порядку','Оценка в статье'],outline.map(t=>[versionsName(t),esc(t.leaves),comma(t.paper_score)]),'tight')}
 <p class="small">Авторы применяли латентно-семантический анализ и для тетради 20 сравнивали 720 порядков. Здесь рассчитан косинус по целым группам и тройкам букв, P0/P1. Варианты без f116v в конце для тетради 20 исключены. Оценки из этих двух расчётов нельзя сравнивать напрямую. Ранги не являются вероятностями.</p>
 ${row(go('read/10','Полное объяснение')+go('order/book/'+q,'Состав тетради'))}${refs('LD26 LDpdf ZL IT IV PP26')}
 ${details('Сверки и ограничения',evs(q==='20'?'C11 C12 C14 C15 C16':'C11 C13 C16'))}`
}
function order(q,id,src,unit,edge){
 const kind=['13','20','pairs','book','mates'].includes(q)?q:'book';
 return intro('Кодикология · 18 сохранившихся тетрадей','Как собирали книгу')+tabs([
 ['order/book','Карта тетрадей',kind==='book'],['order/pairs','Пять пар',kind==='pairs'],['order/mates','Узнать пару',kind==='mates'],['order/13/LD15','Тетрадь 13',kind==='13'],['order/20/LD14','Тетрадь 20',kind==='20']])+
 (kind==='book'?bookMap(id):kind==='pairs'?bookPairs():kind==='mates'?matesView(id,src,unit,edge):orderExperiment(kind,id,src,unit,edge))
}

function registry(mode,value){
 const initial=mode==='topic'?{topic:value}:mode==='ref'?{ref:value}:mode==='q'?{q:value}:{};
 const selectors=picker('topic','Тема',uniqBy(D.evidence,'topic'))+picker('status','Уровень',uniqBy(D.evidence,'status'))+
 picker('ref','Источник',unique(D.evidence.flatMap(x=>list(x.sources))).sort(numsort).map(k=>[k,k+' · '+S[k].label]));
 filterable(D.evidence,(x,v)=>(!v.topic||x.topic===v.topic)&&(!v.status||x.status===v.status)&&(!v.ref||list(x.sources).includes(v.ref))&&
   (Object.hasOwn(P,v.q)?loci(x).includes(v.q):search(dataText(x)+' '+loci(x).join(' '),v.q)),recordList,15,initial);
 return intro('Реестр свидетельств','Наблюдения и проверки','В каждой записи приведены вывод, его ограничения и прямые ссылки. Нажмите на код записи, чтобы открыть постоянный адрес внутри этого файла.')+
  details('Чем отличаются пометки',kv([
   ['Измерение','Число или результат для конкретного образца из отчёта.'],['Наблюдение','Деталь снимка или письменного источника.'],
   ['Атрибуция','Отнесение к руке, группе или времени по косвенным признакам.'],['Сверка','Наш подсчёт или сопоставление имеющихся материалов.'],
   ['Оценка','Интерпретация, часто с допущениями.'],['Спор','Есть противоречивые чтения или способы объяснить деталь.'],
   ['Сообщение','Заявление исследователя в докладе, заметке или дискуссии.'],['Гипотеза','Предложенная версия, требующая самостоятельной проверки.']
  ]))+filterBox('f26r, P03, азурит, стебель',selectors)
}
function observation(k){
 const x=D.evidence.find(x=>x.id===k);
 if(!x)return registry();
 const a=groupedPlates.filter(y=>loci(x).includes(y.panel));
 return intro('Запись '+x.id,x.topic)+evidence(x)+'<div style="margin-top:16px">'+row(go('evidence/topic/'+x.topic,'Ещё по теме')+go('evidence','Все наблюдения'))+'</div>'+
 (a.length?'<h2>Детали указанных листов</h2>'+deck(a.slice(0,6)):'')+'<h2>Основания</h2><div class="stack">'+list(x.sources).map(id=>source(S[id])).join('')+'</div>'
}
function sources(q){
 const a=Object.values(S);
 filterable(a,(x,v)=>(!v.kind||v.kind===x.kind)&&(!v.year||x.date.includes(v.year))&&search(dataText(x)+' '+x.url,v.q),
   items=>'<div class="stack">'+items.map(source).join('')+'</div>',15,{q});
 return intro('Библиография и данные','Реестр источников','114 записей, включая первичные отчёты, каталоги, научные работы, авторские сообщения, сравнительные исследования, просмотрщики и зеркала. Несколько адресов могут относиться к одному исследованию.')+
 row(go('sources/McCrone','McCrone')+go('sources/Davis','Дэвис')+go('sources/Зандберген','Зандберген')+go('sources/2026','2026')+go('read/14','О методике и правах'))+
 filterBox('Автор, название, адрес или код',picker('kind','Тип материала',uniqBy(a,'kind'))+picker('year','Год в записи',unique(a.flatMap(x=>x.date.match(/(?:16|19|20)\d{2}/g)||[])).sort(numsort).reverse()))
}
function results(query){
 const q=String(query||'').trim().slice(0,160);
 if(!q)return home();
 const qq=norm(q).replace(/^ф(?=[0-9])/,'f');
 const direct=Object.keys(P).find(k=>norm(k)===qq);
 const address=/^f\d+[rv]\d*\.|^fros\./.test(qq)?qq.split('.')[0]:'';
 const inText=x=>search(dataText(x),qq);
 const pa=D.panels.filter(p=>address?norm(p.panel)===address:panelMatches(p,q));
 const e=D.evidence.filter(x=>direct?loci(x).includes(direct):inText(x)||search(loci(x).join(' '),qq));
 const ss=Object.values(S).filter(x=>search(dataText(x)+' '+x.url,qq));
 const figs=groupedPlates.filter(x=>direct?x.panel===direct:inText(x));
 const substance=D.elements.filter(x=>norm(x.symbol)===qq||search(x.ru+' '+x.finding+' '+x.origin,qq));
 const samples=D.fields.filter(x=>direct?(x.panel||x.side)===direct:search(dataText(x)+' '+dataText(eds(x.sample)[0]),qq));
 const chapters=D.chapters.filter(c=>search(c.title+' '+c.html.replace(/<[^>]+>/g,' '),qq));
 function chunk(label,arr,draw,n=9){
  if(!arr.length)return '';
  return `<h2>${esc(label)} · ${arr.length}</h2>${draw(arr.slice(0,n))}${arr.length>n?details('Показать остальные · '+(arr.length-n),draw(arr.slice(n))):''}`
 }
 return intro('Поиск по атласу','«'+q+'»')+
  (!(pa.length+e.length+figs.length+ss.length+substance.length+samples.length+chapters.length)?blank('Ничего не нашлось. Попробуйте код листа латиницей или короткую основу слова.'):'')+
  chunk('Листы',pa,xs=>tiles(xs,true),12)+
  chunk('Химические элементы',substance,xs=>row(xs.map(x=>go('lab/el/'+x.symbol,x.symbol+' · '+x.ru)).join('')))+
  chunk('Места проб',samples,xs=>row(xs.map(x=>go('lab/'+x.sample,'№ '+x.sample+' · '+(x.panel||x.side)+' · '+labname(x))).join('')))+
  chunk('Главы',chapters,xs=>row(xs.map(x=>go('read/'+x.id,x.title)).join('')))+
  chunk('Фрагменты',figs,xs=>deck(xs),6)+chunk('Записи',e,recordList,6)+
  chunk('Источники',ss,xs=>'<div class="stack">'+xs.map(source).join('')+'</div>',5)
}
const pages={home,read:reader,panels,panel,lab,hands,photos:gallery,order,evidence:registry,observation,sources,search:results};
const scrollMap=new Map();
let previous='',prevPart='';
if('scrollRestoration' in history)history.scrollRestoration='manual';
function render(){
 const hash=location.hash.slice(1)||'home';
 if(hash==='content'){main.focus();return}
 const [id,...args]=hash.split('/').map(safe);
 if(dialog.open)dialog.close();
 localFilter=null;after=()=>{};
 const section=({panel:'panels',observation:'evidence'})[id]||id;
 $('#menu').innerHTML=routes.map(([p,t])=>`<a href="#${p}" ${section===p?'aria-current="page"':''}>${t}</a>`).join('');
 $('#seek').value=id==='search'?(args[0]||''):'';
 const y=window.scrollY,flow=$('.flow')?.scrollLeft||0;
 const sameOrder=id==='order'&&previous==='order'&&prevPart===args[0]&&['13','20'].includes(args[0]);
 const sameLab=id==='lab'&&previous==='lab'&&prevPart==='compare'&&args[0]==='compare';
 main.innerHTML=Object.hasOwn(pages,id)?pages[id](...args):home();
 after();
 if($('.flow')){
  const el=$('.flow'),active=el.querySelector('a.active');
  el.scrollLeft=flow;
  if(active){
   const b=active.getBoundingClientRect(),c=el.getBoundingClientRect();
   if(b.left<c.left||b.right>c.right)el.scrollLeft+=b.left-c.left-(c.width-b.width)/2
  }
 }
 if($('.sidebar .on')){
  const el=$('.sidebar'),sel=el.querySelector('.on');
  el.scrollTop=Math.max(0,sel.offsetTop-el.clientHeight*.65)
 }
 document.title=(id==='panel'?'Лист '+args[0]:main.querySelector('h1')?.textContent||'Атлас')+' · MS 408';
 main.focus({preventScroll:true});
 window.scrollTo(0,sameOrder||sameLab?y:scrollMap.get(hash)||0);
 previous=id;prevPart=args[0];
}
document.addEventListener('click',e=>{
 const action=e.target.closest('[data-act]'),anchor=e.target.closest('a');
 if(action){
  const k=action.dataset.key;
  switch(action.dataset.act){
   case 'close':dialog.close();break;
   case 'zoom':openPhoto(k,action);break;
   case 'zoomprev':case 'zoomnext':turnPhoto(+k);break;
   case 'enlarge':magnify(action);break;
   case 'frame':{
    const b=$('.zoomcanvas .box');if(b){b.hidden=!b.hidden;action.textContent=b.hidden?'Показать рамку':'Скрыть рамку'}break
   }
   case 'reset':case 'pg':if(localFilter)localFilter(action.dataset.act,k);break
  }
 }
 if(anchor?.getAttribute('href')?.startsWith('#')){
  if(dialog.open)dialog.close();
  if(anchor.getAttribute('href')==='#content'){e.preventDefault();main.focus();main.scrollIntoView();return}
  if(e.ctrlKey||e.metaKey||e.shiftKey)return;
  const to=anchor.hash.slice(1);
  scrollMap.set(location.hash.slice(1)||'home',window.scrollY);
  if(anchor.closest('#menu'))viewCache.delete(anchor.hash);
  scrollMap.delete(to);
  if(anchor.hash===location.hash){e.preventDefault();render()}
 }
});
$('#searchbar').addEventListener('submit',e=>{
 e.preventDefault();
 const q=$('#seek').value.trim(),target='search/'+encodeURIComponent(q);
 if(!q)return;
 scrollMap.delete(target);
 if(location.hash==='#'+target)render();else location.hash=target
});
window.addEventListener('hashchange',render);
render();

function matesView(filter,code,procedure,orientation){
 const groups={raw:'Как у Доминика',hand:'Рука и A/B',theme:'Ещё тип рисунка',herbal:'Только травник',noncentral:'Без центральных пар'};
 const mode=Object.hasOwn(groups,filter)?filter:'raw',src=code==='IT'?'IT':'ZL',parser=procedure==='orders'?'orders':'study',test=orientation==='joint'?'joint':'linked';
 const linkTo=(m,s=src,p=parser,t=test)=>'order/mates/'+m+'/'+s+'/'+p+'/'+t;
 const fits=v=>v.src===src&&v.parser===parser&&v.mode===mode;
 const score=D.mates_summary.find(v=>fits(v)&&v.test===test);
 const picks=D.mates_top.filter(v=>fits(v)&&(test==='joint')===(v.side==='joint'));
 const pLink=(k,ref)=>test==='joint'?panelLink(k+'r','folio',k):panelLink(k);
 const labels={
 raw:'Выбор внутри одной из семи тетрадей по перечню 27 листов в препринте. Сравниваются только стороны одной ориентации.',
 hand:'Внутри тетради у кандидатов должны совпадать метки Дэвис и Кёрриера во всех четырёх позициях двойного листа.',
 theme:'К совпадению почерка и класса A/B добавляется условие одинакового типа иллюстрации для каждой из четырёх позиций.',
 herbal:'Подмножество предыдущего условия. На всех четырёх страницах должны быть растения.',
 noncentral:'Из набора с совпадающими почерком, классом и типом убраны центральные пары. У них уже образуется разворот в текущем переплёте.'
 };
 return `<h2>Можно ли найти вторую половину?</h2>
 <p class="lead">Пример из четвёртой тетради. К какой странице относится f26r, если сравнивать её по тексту с несколькими оборотами? В обоих файлах самый высокий балл у правильного ответа f31v.</p>
 ${tiles(['f26r','f29v','f30v','f31v','f32v'].map(k=>P[k]),true)}
 <h3>Сравнить условия отбора</h3>
 ${tabs(Object.keys(groups).map(k=>[linkTo(k),groups[k],mode===k]))}${info(labels[mode]+' Случаи с единственным ответом исключены.')}
 <div class="between" style="margin-top:20px">${tabs([['ZL','ZL3b'],['IT','IT2a']].map(([s,name])=>[linkTo(mode,s),name,s===src]))}
 ${tabs([['study','Правила статьи'],['orders','Только P0/P1']].map(([p,name])=>[linkTo(mode,src,p),name,p===parser]))}
 ${tabs([['linked','По каждой стороне'],['joint','Один выбор на лист']].map(([t,name])=>[linkTo(mode,src,parser,t),name,t===test]))}</div>
 ${stats([[score.correct+' / '+score.n,'угадано первых мест'],[fixed(100*score.correct/score.n,1)+' %','доля попаданий'],[+score.expected,'ожидалось случайно'],[score.blocks,'групп для сравнения']])}
 ${note('При переборе всех '+num(score.permutations)+' перестановок не хуже оказались '+num(score.as_high)+'. Две стороны правой половины переставляются вместе. Это сравнение внутри заданной модели случайной пары. Оно не определяет вероятность того, что книгу читали в таком порядке.')}
 ${refs('MD26 LD26 PAGES IV ZL IT')}
 ${details('Что меняют переключатели','<p>В режиме статьи выделяются буквенные цепочки длиной не меньше двух. Неоднозначные места в скобках удаляются. В P0/P1 берётся первая альтернатива и исключаются целые группы с неизвестными символами. В обоих вариантах учитываются группы, найденные как минимум на двух панелях набора для весов. Чем реже группа, тем больше её вес.</p><p>При отдельной оценке сравниваем aV с bR и aR с bV. При одном выборе на лист берётся средний балл этих двух сравнений. Для случайного сопоставления обе стороны правой половины всегда переставляются вместе. Статья использовала раздельные перестановки. Расчёт с раздельными также лежит в таблице mates_summary.tsv.</p><p>Показатель сходства — косинус по TF–IDF. Число панелей для весов '+score.idf_pages+', размер словаря '+num(score.vocabulary)+'. Проверяются заранее известные пары. Самое правдоподобное место для утраченного листа этот алгоритм не ищет.</p>')}
 <h3>Результат по каждому случаю</h3>
 ${table(['Тетрадь','Пара','Запрос','Верный партнёр','Лучший по тексту','Ранг верного','Сходство пары'],picks.map(v=>[
  v.quire,v.sheet,pLink(v.left),pLink(v.actual),pLink(v.first),badge(v.rank+' / '+v.choices,+v.correct?'status':'status warm'),fixed(v.actual_score,4)]),'tight')}
 ${row(go('read/10','Как отличить пару от порядка')+go('order/20/LD14','Переставить двойные листы'))}
 ${details('Свидетельства и ограничения',evs('C17 C18 C19 C20 C21'))}`
}

/* Side-by-side readings from the published tables, without replacing missing entries by zero. */
function compareSpectra(fa,fb){
 const series=D.mccrone_eds;
 const a=series.find(t=>t.fig===fa)||series[0];
 const b=series.find(t=>t.fig===fb)||series.find(t=>t.fig===(a.fig==='6B'?'1B':'6B'));
 const locationFor=t=>fieldBy[t.id].panel||fieldBy[t.id].side+'?';
 const choices=(s,side,other)=>`<label class="edsSelect">${side===0?'Первый спектр':'Второй спектр'}
 <select data-eds="${side}" data-other="${other.fig}">${series.map(t=>`<option value="${t.fig}" ${t===s?'selected':''}>${t.fig} · ${locationFor(t)} · ${esc(t.spot)}</option>`).join('')}</select></label>`;
 const entries=allSymbols.filter(el=>a[el+'_wt_pct']||b[el+'_wt_pct']);
 const both=entries.filter(el=>a[el+'_wt_pct']&&b[el+'_wt_pct']);
 const spot=t=>{
  const x=fieldBy[t.id];
  const label=coreIDs.includes(t.id)?'Основной текст · рука '+P[x.panel].hand:t.id==='16'?'Место не установлено':t.spot;
  return `<article class="card spCard"><div class="sampleview">${zoomButton(photoBy['F'+t.id],'viewimg')}</div>
  <div>${row(link(t.eds_url,'Спектр '+t.fig)+sampleLink(t.id)+labpanel(x))}
  <strong>${esc(label)}</strong>${info(esc(t.interpretation_ru))}</div></article>`
 };
 const dist=(el)=>{
  const left=a[el+'_wt_pct'],right=b[el+'_wt_pct'];
  if(!left||!right)return '—';
  const d=Math.round(+right*100)-Math.round(+left*100);
  return (d===0?'':d>0?'+':'−')+fixed(Math.abs(d)/100,2)
 };
 const val=(t,el,style)=>{
  const key=el+'_wt_pct';
  if(!t[key])return '<span aria-label="Нет записи">—</span>';
  const max=Math.max(+a[key],+b[key]);
  return `<div class="spData">${measure(t,el)}<div class="track" aria-hidden="true"><i class="${style}" style="width:${max?100*+t[key]/max:0}%"></i></div></div>`
 };
 const examples=[['1B','6B','f26r и f47r'],['1B','13B','f26r и f86v3'],['9B','9C','Две точки f78r'],
 ['1B','2B','Буква и контур'],['1B','15B','Буква и цифра'],['4B','10B','Две синие краски'],['7B','11B','Две зелёные краски']];
 const pairUrl=(x,y)=>'lab/compare/'+x+'/'+y;
 const noteText=a===b?'С обеих сторон выбран один и тот же спектр. Для сравнения выберите другой номер.':
  a.id===b.id?'Обе точки относятся к пробе № '+a.id+'. Это позволяет увидеть, как меняется состав внутри одного образца. Это не два независимых образца.':
  [a.id,b.id].includes('16')?'Для № 16 известна только сторона f116v. Связать измерение с конкретным штрихом нельзя.':
  [a.id,b.id].includes('7')?'Положение образца № 7 среди зелёной краски на f47r менее уверенно, чем у остальных найденных полей.':
  coreIDs.includes(a.id)&&coreIDs.includes(b.id)?'Оба образца относятся к основному письму. На доли элементов могут влиять пергамен, толщина штриха и посторонние частицы. По двум точкам нельзя определить, сколько было чернильниц.':
  'Каждый спектр описывает маленький участок частицы. Разница может зависеть от материала, его толщины, подложки и соседней краски.';
 return `<h2>Сравнить две точки</h2>
 ${tabs(examples.map(([x,y,name])=>[pairUrl(x,y),name,x===a.fig&&y===b.fig]))}
 <div class="grid twin">${choices(a,0,b)}${choices(b,1,a)}</div>
 <div class="spPair">${spot(a)}${spot(b)}</div>
 ${row(go(pairUrl(b.fig,a.fig),'Поменять местами')+go('lab/core','Четыре участка письма')+go('lab/matrix','Матрица целиком'))}
 ${note(noteText,a===b||[a.id,b.id].includes('16'))}
 <h3>${a.fig} и ${b.fig} · массовая доля ± σ, %</h3>
 <p>Показаны элементы, для которых в таблицах есть хотя бы одна запись. Два значения доступны в ${both.length} из ${entries.length} строк. Прочерк означает, что записи нет.</p>
 ${info('Сравнивайте полосы только в пределах одной строки. Длинная соответствует большему значению. В последнем столбце из второго значения вычтено первое. Разность выражена в процентных пунктах.')}
 ${table(['Элемент',link(a.eds_url,a.fig)+' · '+esc(locationFor(a)),link(b.eds_url,b.fig)+' · '+esc(locationFor(b)),'Δ, п. п.'],entries.map(el=>[
   go('lab/el/'+el,el,'folio')+'<span class="spName"> '+esc(D.elements.find(t=>t.symbol===el).ru)+'</span>',
   val(a,el,''),val(b,el,'alt'),dist(el)]),'tight numeric spTable')}
 ${info('σ взята из таблицы лаборатории. Она не включает возможную неоднородность всего листа или партии чернил. Нажмите на обозначение элемента, чтобы увидеть его возможные источники и остальные пробы.')}
 ${refs('MC MCm MCa MCb EPA EPG')}
 ${details('Что видно в других образцах',evs('I04 I05 I13 I14 I15'))}`
}
document.addEventListener('change',event=>{
 const selector=event.target.closest('select[data-eds]');
 if(!selector)return;
 const pair=[selector.value,selector.dataset.other];
 if(selector.dataset.eds==='1')pair.reverse();
 location.hash='lab/compare/'+pair.join('/')
});
