'use strict';
const D=JSON.parse(document.getElementById('data').textContent);
document.getElementById('data').remove();
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)],stage=$('#stage');
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const mod=(n,d=12)=>((n%d)+d)%d,deg=n=>mod(n,360),rad=n=>n*Math.PI/180;
const range=n=>Array.from({length:n},(_,i)=>i), bound=(n,a,b,def=a)=>Number.isInteger(+n)&&+n>=a&&+n<=b?+n:def;
const fmt=(x,n=1)=>(+x).toFixed(n).replace('.',','),dg=(x,n=1)=>fmt(x,n)+'°';
const click=(s,f)=>{if($(s))$(s).onclick=f},change=(s,f)=>{if($(s))$(s).onchange=e=>f(e.target.value)};
const groupClick=(s,f)=>all(s).forEach(b=>b.onclick=()=>f(b.value,b));
const choices=(labels,value,values=labels)=>labels.map((t,i)=>`<option value="${esc(values[i])}" ${String(values[i])===String(value)?'selected':''}>${esc(t)}</option>`).join('');
const switcher=(id,title,labels,value,values=labels)=>`<select aria-label="${esc(title)}" id="${id}">${choices(labels,value,values)}</select>`;
const pills=(id,records,value)=>`<div class="pills sub" id="${id}">${records.map(([k,label])=>`<button value="${esc(k)}" aria-pressed="${k==value}">${esc(label)}</button>`).join('')}</div>`;
const toggle=(id,title,on)=>`<label class="switch"><input type="checkbox" id="${id}" ${on?'checked':''}>${esc(title)}</label>`;
const intro=(title,desc)=>`<section class="intro"><h1>${title}</h1><p>${desc}</p></section>`;
const art=(title,body)=>`<article class="card pad"><h2>${title}</h2>${body}</article>`;
const link=(url,title)=>`<a href="${esc(url)}">${title}</a>`;
const text=(name,title=name)=>link('analysis/cycles408/index.html#text/'+name,esc(title)+' ↗');
const file=(path,title)=>link('analysis/cycles408/'+path+'.tsv',title);
const data=(name,title)=>file('rim/'+name,title), near=(name,title)=>file('near/'+name,title);
const planet={T:'Сатурн',J:'Юпитер',M:'Марс',S:'Солнце',V:'Венера',m:'Меркурий',L:'Луна'};
const planetIDs=Object.keys(planet);
const zSigns='Овен Телец Близнецы Рак Лев Дева Весы Скорпион Стрелец Козерог Водолей Рыбы'.split(' ');
const printTitles={1482:'1482',1485:'1485',1494:'ок. 1494',1500:'1500'};
const mCenter=[3673,1490],vCenter=[3689,1539],rCenter=[1304,1850],wCenter=[5922,1798];
const r2=n=>'f67r2.'+n,v1=n=>'f67v1.'+n,r1=n=>'f67r1.'+n,r3=n=>'f68r3.'+n;
const polar=(c,a,r)=>[c[0]+Math.sin(rad(a))*r,c[1]-Math.cos(rad(a))*r];
const at=p=>[+p.x,+p.y],point=(c,p)=>Math.atan2(p[0]-c[0],c[1]-p[1])*180/Math.PI;
const hrefs={};
function src(id){
 if(!hrefs[id]){
  let s=D.imgs[id][2];
  const b=atob(s.slice(s.indexOf(',')+1)),u=new Uint8Array(b.length);
  for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
  hrefs[id]=URL.createObjectURL(new Blob([u],{type:'image/jpeg'}));
  D.imgs[id][2]=null;
 }
 return hrefs[id]
}
function scene(id,C,span,ratio,alt,rotation=0,mirror=1,paint=null){
 const [x,y]=C,h=span/ratio,c=Math.cos(rad(rotation)),s=Math.sin(rad(rotation));
 const pos=([u,v])=>[span*.5+mirror*(u-x)*c-(v-y)*s,h*.5+mirror*(u-x)*s+(v-y)*c];
 const rel=arr=>arr.map(n=>n.toFixed(2)).join(',');
 const unit=span/500;
 const outline='#004f53',aqua='#39fff1',amber='#ffbf4a',pink='#b01f43';
 const items=[],pins=[];
 const line=(u,v,color=aqua,width=1.5,dash=0)=>items.push(`<polyline points="${rel(pos(u))} ${rel(pos(v))}" stroke="${color}" fill="none" stroke-width="${width*unit}" ${dash?`stroke-dasharray="${unit*dash} ${unit*dash*.65}"`:''}/>`);
 const circle=(p,r,color=aqua,w=1.6,fill='none')=>{
    const [a,b]=pos(p);
    items.push(`<circle cx="${a}" cy="${b}" r="${r*unit}" stroke="${color}" stroke-width="${w*unit}" fill="${fill}"/>`)
 };
 const mark=(p,r=5,color=aqua)=>{circle(p,r,'#142527',3);circle(p,r,color,1.65)};
 const poly=(ps,color,fill='none',w=1.5)=>items.push(`<polygon points="${ps.map(p=>rel(pos(p))).join(' ')}" stroke="${color}" fill="${fill}" stroke-width="${w*unit}"/>`);
 const pin=(p,i,on,tinted=false,label='',small=false,key='s')=>{
    const [u,v]=pos(p);
    pins.push(`<button class="pin ${tinted?'marked':''} ${small?'smallpin':''}" data-action="${key}" value="${i}" style="left:${100*u/span}%;top:${100*v/h}%" aria-pressed="${on}" aria-label="${esc(label)}" title="${esc(label)}">${i}</button>`)
 };
 if(paint)paint({line,circle,mark,poly,pin,outline,aqua,amber,pink,pos,unit});
 return `<div class="pane" style="--ratio:${ratio}" data-width="${span}" data-align="rotate(${rotation}deg) scaleX(${mirror}) translate(${-x}px,${-y}px)"><img alt="${esc(alt)}" width="${D.imgs[id][0]}" height="${D.imgs[id][1]}" src="${src(id)}" draggable="false">${items.length?`<svg aria-hidden="true" viewBox="0 0 ${span} ${h}">${items.join('')}</svg>`:''}${pins.join('')}</div>`
}
function size(){
 all('.pane').forEach(el=>{
  const k=el.getBoundingClientRect().width/+el.dataset.width;
  el.querySelector('img').style.transform='scale('+k+') '+el.dataset.align;
 })
}
window.addEventListener('resize',size);window.addEventListener('beforeprint',size);window.addEventListener('afterprint',size);
function windowPic(q,alt,pad=1.18,max=5.5,min=1.9){
 const [id,x,y,a,w,h]=q.map(Number),span=Math.max(108,w*pad,h*min);
 return scene(id,[x,y],span,Math.min(max,span/(h*1.12)),alt,a)
}
const photo=(name,...p)=>D.view[name]?windowPic(D.view[name],name,...p):'';
const words=name=>`<div class="words">${D.words[name].map((s,k)=>`<span>${k?'IT':'ZL'}</span><code>${esc(s||'—')}</code>`).join('')}</div>`;
function read(name,i=0){
 const groups=D.groups[name]||[],one=i?groups[i-1]:null;
 const content=one?windowPic(one[1],name+', группа '+i,1.26,4.2,2.4):photo(name);
 return `<div class="pair"><span class="over">${name}${one?' · группа '+i:''}</span>${text(name+(one?'/'+i:''),'На листе')}</div>
  ${content?`<figure>${content}</figure>`:''}${words(name)}
  ${groups.length>1?`<div class="groups">${[[0,'Вместе'],...groups.map((q,j)=>[j+1,q[0]])].map(([n,s])=>`<button data-group="${name}" value="${n}" aria-pressed="${n==i}">${esc(s)}</button>`).join('')}</div>`:''}`
}
const tabs={match:'Два круга',page:'По секторам',rays:'Двойной луч',stars:'Звёзды',rim:'Ободок',sky:'Небо',test:'Пять пар',source:'Источники'};
let annotation=true,active='match';
function local(...params){
 history.replaceState(null,'','#'+params.join('/'));render(false)
}
function wireRead(el){
 el.querySelectorAll('[data-group]').forEach(b=>b.onclick=()=>{
  const j=+b.value;el.innerHTML=read(b.dataset.group,j);wireRead(el);size();
  el.querySelector('[data-group][value="'+j+'"]')?.focus({preventScroll:true})
 })
}
function render(top=true){
 let [tab,...args]=location.hash.slice(1).split('/');
 if(!(Object.hasOwn(tabs,tab)))tab='match';
 if(tab!==active||!$('nav a'))$('nav').innerHTML=Object.entries(tabs).map(([k,v])=>`<a href="#${k}" ${k===tab?'aria-current="page"':''}>${v}</a>`).join('');
 const old=document.activeElement,was=old?.id,
 oldKey=old?.hasAttribute('data-action')?[old.dataset.action,old.value]:null,
 scroll=scrollY;
 active=tab;
 ({match,page,rays,stars,rim,sky,test,source})[tab](...args);
 all('.reading').forEach(wireRead);
 all('.pane img').forEach(img=>img.onerror=()=>{img.parentElement.title='Ошибка показа снимка'});
 size();
 if(top)scrollTo(0,0);
 else{
  const fresh=(was?document.getElementById(was):null)||(oldKey?$('[data-action="'+oldKey[0]+'"][value="'+oldKey[1]+'"]'):null);
  fresh?.focus({preventScroll:true});scrollTo(0,scroll)
 }
}
window.addEventListener('hashchange',()=>render(true));
function dataPair(y,start,d){
 const from=r=>+r.year===y;
 const rec=D.prints.find(from),positions=D.print_signs.filter(from),figures=D.print_planets.filter(from);
 const given=D.faces.map((f,i)=>{
   const q=positions[mod(start-1+d*i)],ps=figures.filter(p=>p.place===q.place);
   const name=+f.caption?r2(f.caption):null;
   const good=!!name===!!ps.length;
   return {id:i+1,f,q,ps,name,good,z:zSigns[+q.id-1],isRed:+f.red};
 });
 const hit=given.filter(g=>g.good&&g.name).length;
 const count=given.filter(g=>g.good).length;
 const scores=D.placement.filter(from),best=Math.max(...scores.map(a=>+a.agreements)),winners=scores.filter(a=>+a.agreements===best);
 const record=scores.find(k=>+k.direction===d&&+k.start===start);
 if(+record.agreements!==count||+record.matched!==hit)throw Error('Несовпадение расчётов');
 const ring=D.print_rings.find(from),center=at(ring),R=+ring.r;
 const turn=given.map(({f,q})=>mod(+f.angle-d*q.middle+180,360)-180);
 const rotation=deg(turn[0]+turn.reduce((s,t)=>s+mod(t-turn[0]+180,360)-180,0)/12);
 return {rec,given,hit,count,best,winners,center,R,rotation,record}
}
function keyPhoto(p){
 const j=planetIDs.indexOf(p);
 if(j<0)return '';
 return scene(1482,[943,1022.7+j*28.3],156,4.52,'Название '+planet[p]+' в таблице 1482 года')
}
function match(yr,k,dir,sel){
 const y=Object.hasOwn(printTitles,yr)?+yr:1500,start=bound(k,1,12,5),d=+dir===-1?-1:1,atID=bound(sel,1,12,3);
 const {rec,given,hit,count,best,winners,center,R,rotation,record}=dataPair(y,start,d);
 const selected=given[atID-1],{name,ps,q,z,f}=selected;
 const route=(v=atID,a=start,b=d,h=y)=>local('match',h,a,b,v);
 const drawMS=scene(194,mCenter,2540,1,'f67r2, 12 полей и 7 подписей',0,1,({pin,mark,line,aqua,amber,pink,poly})=>{
  if(!annotation)return;
  for(const a of given){
   const t=+a.f.angle,n=a.id,pt=polar(mCenter,t,1136);
   if(a.name){
    const row=D.view[a.name],u=[row[1],row[2]];
    const axis=point(mCenter,u),half=Math.min(13,Math.atan(.54*row[4]/644)*180/Math.PI);
    const quad=[...range(8).map(j=>polar(mCenter,axis-half+2*half*j/7,642+.55*row[5])),...range(8).map(j=>polar(mCenter,axis+half-2*half*j/7,642-.54*row[5]))];
    poly(quad,n===atID?amber:aqua,n===atID?'#ffc24b1c':'none',n===atID?3:1.55)
   }
   if(n===atID){mark(at(a.f),17,amber);line(polar(mCenter,t,726),polar(mCenter,t,1022),amber,2,6)}
   pin(pt,n,n===atID,!!a.name,'Сектор '+n+(a.name?' · есть подпись':' · нет подписи'))
  }
 });
 const drawPrint=scene(y,center,2.52*R,1,'Сферы из книги Сакробоско, '+printTitles[y],rotation,d,({pin,mark,line,amber,aqua,pink,poly})=>{
  if(!annotation)return;
  given.forEach(a=>{
    const t=+a.q.middle,i=a.id;
    if(i===atID){
     for(const edge of [a.q.start,a.q.end])line(polar(center,+edge,R*.22),polar(center,+edge,R*1.03),'#8f431d',1.8,5)
    }
    for(const p of a.ps)mark(at(p),y===1485?7:10,i===atID?amber:aqua);
    pin(polar(center,t,R*1.14),i,i===atID,!!a.ps.length,'Сектор '+i+' · '+a.z+' · '+(a.ps.map(p=>planet[p.planet]).join(', ')||'пусто'))
  })
 });
 const right=ps.length===1?`<div class="keyrow">${scene(y,at(ps[0]),R*.22,1.3,planet[ps[0].planet])}<div>${keyPhoto(ps[0].planet)}</div></div>
 <p class="small">В печати · <b>${planet[ps[0].planet]}</b>. Справа легенда 1482 года.</p>`:ps.length?`<p>Все семь светил стоят почти на одном луче. Луна и Меркурий у границы сектора.</p>`:`<p class="small">В этой части печатного круга символа светила нет.</p>`;
 const detail=name?`<figure>${photo(name,1.12,3.8,2.45)}</figure>${words(name)}`:`<figure>${scene(194,polar(mCenter,+f.angle,645),332,2.5,'Участок над лицом '+atID,-f.angle)}<figcaption>Между лицом и внешними строками отдельной подписи нет.</figcaption></figure>`;
 const caution=count===12?`Сошлись все семь занятых мест и пять пустых. Названия в печати служат подсказками к теме рисунка. Значения слов рукописи предстоит проверить отдельно.`:`Сейчас совпадают ${hit} из 7 занятых мест. Совпадение положения с одним из печатных знаков само по себе мало говорит о слове.`;
 const note={1500:'Планетные знаки разнесены по семи разным секторам. Поверните круг на один шаг, чтобы оценить точность совпадения.',1494:'Здесь та же последовательность семи мест, что в кёльнском издании. Рисунки принадлежат одной книжной традиции.',1482:'В таблице под кругом напечатаны названия планет. Меркурий показан в Близнецах вместо Девы. При исходном повороте меняются места 6 и 9.',1485:'Все семь светил вытянуты в один ряд у границы Стрельца. Луна отстоит от границы всего на 0,05°, Меркурий на 1,62°. В счёте принят центр знака.'}[y];
 const years=[1500,1494,1482,1485];
 stage.innerHTML=intro('Одинаковые места на двух рисунках','На листе f67r2 короткие подписи стоят над семью из двенадцати лиц. Сравните их с положениями семи светил в книге о небесной сфере. Нажмите номер на любом круге.')+
 `<div class="pair controls"><div class="controls">
 ${switcher('book','Год издания',years.map(j=>'Книга · '+printTitles[j]),y,years)}
 <div class="sub"><button id="less" aria-label="На один сектор влево">←</button><span class="small">Шаг ${start} / 12</span><button id="more" aria-label="На один сектор вправо">→</button></div>
 <button id="reverse" aria-pressed="${d===-1}">Зеркало</button><button id="best">Лучшее совмещение</button>${toggle('labels','Разметка',annotation)}</div>
 <div class="score" aria-live="polite"><b id="score">${count}</b> / 12 <small>мест совпало</small></div></div>
 <div class="grid compare">
 <figure class="card"><div class="pair"><b>Рукопись · f67r2</b><span class="small">7 подписей</span></div>${drawMS}
 <figcaption class="legend"><span><i class="dot filled"></i>подпись</span><span><i class="dot"></i>пробел</span><span><i class="dot selected"></i>выбор</span></figcaption></figure>
 <figure class="card"><div class="pair"><b>Сакробоско · ${printTitles[y]}</b>${link(rec.viewer,'Книга ↗')}</div>${drawPrint}
 <figcaption class="legend"><span><i class="dot filled"></i>есть светило</span><span><i class="dot"></i>нет</span><span>${d<0?'отражение и ':''}поворот ${dg(rotation,1)}</span></figcaption></figure>
 <section class="card"><div>
 <div class="pair"><span class="over">Место ${atID} · ${name||'без подписи'}</span><a href="#page/${r2(name?f.caption:atID)}">Сектор ↗</a></div>
 ${detail}</div><div class="rule"></div><div>
 <div class="pair"><h2>${z}</h2><span class="small ${selected.good?'good':'bad'}">${selected.good?'Совпадает':'Расхождение'}</span></div>
 ${right}<p class="small">${esc(note)}</p></div></section>
 </div>
 <div class="note ${count===12?'':'caution'}">${caution} <a href="#test">Проверить названия →</a></div>
 <section class="card pad">
 <div class="pair"><h2>Сверка двенадцати мест</h2><span class="small">Максимум ${best} из 12 · ${winners.length} из 24 поворотов и отражений</span></div>
 <p class="small">Нумерация следует транскрипции. Сектор № 1 слева вверху, далее по часовой стрелке. Учитываем только наличие подписи и светила. В таблице отмечены именно светила на рисунке книги.</p>
 <table class="compact"><thead><tr><th>Место</th><th>Над лицом · ZL</th><th>Подпись · IT</th><th>Знак в книге</th><th>Светило в книге</th><th>Сверка</th></tr></thead><tbody>
 ${given.map(a=>`<tr class="${a.id===atID?'current':a.good?'':'hint'}"><td><button value="${a.id}" data-action="s" aria-pressed="${a.id===atID}">${a.id}</button></td><td data-label="ZL">${a.name?`<a href="#page/${a.name}"><code>${esc(D.words[a.name][0])}</code></a>`:'—'}</td><td data-label="IT"><code>${a.name?esc(D.words[a.name][1]):'—'}</code></td><td data-label="Знак">${a.z}</td><td data-label="Светило">${a.ps.map(p=>planet[p.planet]).join(', ')||'—'}</td><td class="${a.good?'good':'bad'}">${a.good?a.name?'Оба заняты':'Оба пусты':'Различаются'}</td></tr>`).join('')}</tbody></table>
 <details><summary>Посмотреть все 24 совмещения</summary><p>Сначала выбираем, какой сектор книги приходится на первое место рукописи. Пробуем оба направления. Число ниже каждого шага показывает, сколько мест из 12 совпало.</p>
 ${[1,-1].map(turn=>`<h3>${turn===1?'Прямой порядок':'Зеркальный порядок'}</h3><div class="nums">${D.placement.filter(a=>+a.year===y&&+a.direction===turn).map(a=>`<button data-turn="${turn}" value="${a.start}" aria-pressed="${a===record}">${a.start}<span>${a.agreements}/12</span></button>`).join('')}</div>`).join('')}</details></section>
 <div class="grid two">${art('Откуда взялись семь мест',`<p>У всех 12 лиц есть внутренняя строка. У семи есть ещё одна, на узкой полосе с внешней стороны. Если посчитать тёмные пиксели на этой полосе и разбить измерения на два ряда по плотности, во всех 324 проверенных вариантах границ получается та же семёрка. Способ выбран после осмотра рисунка. Разрыв в самом большом промежутке между значениями даёт её в 150 случаях.</p>
 <p>Оставив прежнее число внешних строк у семи подписей, можно выбрать 15 семёрок. Одна из них совпадает с печатью с точностью до поворота и отражения. Это описательная проверка после выбора примера.</p><p class="small">${data('band','Разметка полосы')} · ${data('room','Ограничения места')} · ${data('placement','96 сравнений')}</p>`)}
 ${art('Что значит сходство',`<p>В старой астрологии у каждого светила есть один или два знака, где оно «правит». В книгах около 1494 и 1500 года светила стоят по одному в одном из своих знаков. Получившийся узор встречается и в рукописи. Сами книги более поздние. Они документируют традицию, заимствование напрямую из них не установлено.</p>
 <p>После поворота среднеквадратичное расхождение направлений семи лиц с центрами секторов в книге 1500 года составляет 3,43°. Со знаками светил оно чуть больше, 3,69°. На точную копию это не указывает.</p><p><a href="#sky">Проверить реальное небо →</a> · <a href="#source">Кто заметил сходство</a></p>`)}</div>`;
 groupClick('[data-action="s"]',v=>route(+v));
 groupClick('[data-turn]',(v,b)=>route(atID,+v,+b.dataset.turn));
 change('#book',v=>route(atID,start,d,+v));
 change('#labels',()=>{annotation=!annotation;route()});
 click('#less',()=>route(atID,mod(start-1+d)+1));click('#more',()=>route(atID,mod(start-1-d)+1));
 click('#reverse',()=>route(atID,start,-d));
 click('#best',()=>route(atID,+winners[0].start,+winners[0].direction))
}
const types={red:'Красная строка',body:'Внешний текст',between:'Над лицом',face:'Под лицом',inner:'Внутреннее кольцо'};
function page(addr){
 let item=D.loci.find(v=>r2(v.number)===addr)||D.loci.find(v=>+v.number===22);
 const j=+item.view,no=+item.number,s=D.sectors[j-1],items=D.loci.filter(a=>+a.view===j);
 const selectRow=i=>local('page',r2(i));
 const selectView=n=>{
   const a=D.loci.filter(k=>+k.view===n);
   selectRow((a.find(i=>i.class===item.class)||a.find(i=>i.class==='between')||a[0]).number)
 };
 const ratio=+s.width/+s.height;
 const width=+s.width/+s.zoom;
 const zoom=scene(194,at(s),width,ratio,j>12?'Внутреннее кольцо '+(j-12):'Сектор '+j,+s.angle,1,({line,mark,poly,unit})=>{
  for(const a of items){
   if(+a.number!==no)continue;
   const box=D.view[r2(a.number)],t=rad(-box[3]),c=Math.cos(t),h=Math.sin(t);
   const v=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,k])=>[box[1]+.5*(box[4]*i*c-box[5]*k*h),box[2]+.5*(box[4]*i*h+box[5]*k*c)]);
   poly(v,'#0e3838', 'none',3.3);poly(v,'#6bfff2','none',1.65)
  }
 });
 const blocks=items.map(a=>`<tr class="${a===item?'current':''}"><td><button data-locus="1" value="${a.number}" aria-pressed="${a===item}">.${a.number}</button></td><td>${types[a.class]}</td><td><code>${esc(D.words[r2(a.number)][0])}</code></td></tr>`).join('');
 let orient=j<=12?D.orientation[j-1]:null;
 const toCompare=orient?`<a href="#match/1500/5/1/${j}">Сравнить с книгой ↗</a>`:`<a href="#page/f67r2.63">Сектор 12 ↗</a>`;
 stage.innerHTML=intro('Читаем сектор целиком','У каждого лица своя ориентация. Здесь лист повёрнут так, чтобы строка шла слева направо. Номера после точки обозначают запись в транскрипции.')+
 `<div class="pair controls"><div class="sub"><button id="prev" aria-label="Предыдущий участок">←</button>
 ${switcher('section','Номер сектора',range(20).map(i=>i<12?'Сектор '+(i+1):'Внутри · '+(i-11)+' из 8'),j,range(20).map(i=>i+1))}
 <button id="next" aria-label="Следующий участок">→</button></div>
 ${switcher('line','Запись',range(71).map(k=>r2(k+1)+' · '+D.words[r2(k+1)][0]),no,range(71).map(i=>i+1))}${toCompare}</div>
 <div class="nums">${D.faces.map(a=>`<button data-sect="1" value="${a.id}" aria-pressed="${+a.id===j}" class="${+a.caption?'plus':''}">${a.id}<span>${+a.caption?'.'+a.caption:'—'}</span></button>`).join('')}</div>
 <div class="grid photoLeft"><figure class="card pad">${zoom}
 <figcaption>${j<=12?'Читаем от красной надписи к лицу. Лицо расположено между внешними и внутренними строками.':'Одна из восьми подписей в центре. Нумерация не совпадает с двенадцатью внешними секторами.'} Рамка отмечает выбранную запись.</figcaption></figure>
 <div class="grid">
 <article class="card pad reading">${read(r2(no))}</article>
 <article class="card pad"><div class="pair"><h2>${j>12?'Внутреннее кольцо':'Сектор '+j}</h2><span class="over">${orient?(+D.faces[j-1].red?'Красное лицо':'Светлое лицо'):'8 надписей'}</span></div>
 <table><thead><tr><th>№</th><th>Место</th><th>ZL</th></tr></thead><tbody>${blocks}</tbody></table>
 <p class="small">${orient?`В сравнении с книгой 1500 года здесь оказывается знак «${zSigns[+orient.number-1]}». ${+orient.inscription?'Печатный символ · '+planet[orient.ruler]+'.':'В печати светила в этом секторе нет.'}`:'Секторный порядок для внутреннего кольца неизвестен.'}</p>
 <p class="small">${link('#page/f67r2.64','Восемь внутренних подписей')} · ${link('#rim','Внешний ободок')} · ${text('f67r2.72','Три строки под кругом')}</p></article></div></div>
 <div class="grid two">
 ${art('Два раза okodar?',`<p>В ZL у внутренней подписи и у двенадцатого лица одинаковые буквы. IT иначе передаёт гласную в середине одного слова и последний знак другого. Считать пару надёжным повтором рано.</p>
 <div class="grid two smallgap">${[63,67].map(n=>`<div>${link('#page/'+r2(n),r2(n))}${photo(r2(n),1.25,2.1,2.45)}${words(r2(n))}</div>`).join('')}</div>`)}
 ${art('Соседняя страница',`<p>На обороте около того же угла снова видим <code>okal</code>. Ни одно из остальных шести чтений целиком так не повторилось. Если повернуть один из снимков, чтобы совместить <code>okal</code>, тем самым мы уже потратили одно совпадение.</p>
 <div class="grid two smallgap">${[r2(22),v1(3)].map((s,k)=>`<div><a href="${k?'#rays/15':'#page/f67r2.22'}">${s}</a>${photo(s,1.3,2.1,2.45)}${words(s)}</div>`).join('')}</div>
 <p class="small">Углы отсчитываются на каждом снимке от вертикали по часовой стрелке. При перевороте пергамена направления меняются.</p>`)}</div>
 <p class="small">На круге 71 надпись · ${data('pointers','190 позиций групп')} · ${data('loci','Повороты')} · ${near('okal','Разность углов')}</p>`;
 change('#section',v=>selectView(+v));change('#line',v=>selectRow(+v));
 click('#prev',()=>selectView(mod(j-2,20)+1));click('#next',()=>selectView(mod(j,20)+1));
 groupClick('[data-locus]',v=>selectRow(+v));groupClick('[data-sect]',v=>selectView(+v))
}
let sunPaint=true;
function rays(value,method='rms',show='yes',testID){
 if(show==='no'&&method==='rms')method='rmsstar';
 const l=bound(value,13,29,19),w=l===13||l===20||l===21||l>27?0:l<20?l-13:l-15;
 const m=['rms','rmsstar','rawstar'].includes(method)?method:'rms';
 const fit=D[m],best=fit.slice(1).sort((a,b)=>a[2]-b[2])[0],assume=+testID===0?0:l,model=fit.find(a=>a[0]===assume);
 const route=(line=l,mode=m,visible=show,position=line)=>local('rays',line,mode,visible,position);
 const masked=show==='no',C=m==='rawstar'?[3704.57,1534.49]:vCenter;
 const t=(n)=>model[1]+(assume===0?(n-13)*360/17:20*(n-13+Number(n>assume)+.5*Number(n===assume)));
 const angles=D.rays.map(a=>[+a.number,t(+a.number)]);
 const paint=scene(195,vCenter,2700,1,'f67v1, Солнце, 17 строк и 39 звёзд',0,1,({pin,mark,line,circle,poly,aqua,amber,pink})=>{
  if(masked){
    poly([[2200,40],[5200,40],[5200,3040],[2200,3040]],'#183537','#183537');
    circle(C,199,'#658182',.75);circle(C,73,'#658182',.75);
    mark(C,2,'#dfe5df')
  }
  if(!sunPaint&&!masked)return;
  for(const [i,a] of angles){
    const c=i===l?amber:masked?'#8fb7af':'#174b50';
    line(polar(C,a,406),polar(C,a,1040),c,i===l?3:1.75,7);
    pin(polar(C,a,maximum(i)),i,i===l,masked?false:(i===19||D.sun.some(s=>+s.line===i)&&!(i===13||i===20||i===21||i>=28)),'Строка '+i,true,'ray')
  }
  for(const a of D.large.filter(a=>+a.image===195))mark(at(a),masked?5:6,masked?aqua:+a.special?'#cea4ff':aqua);
  if(!masked)for(const a of D.sun)mark(at(a),4.6,+a.line===l?amber:'#ff87a2')
  function maximum(i){return masked?1150:1110}
 });
 const lineImg=i=>`<div class="grid smallgap"><div class="pair"><span class="over">${i}</span>${text(i,'На листе')}</div>
  ${i==='f67v1.19'?scene(195,[4040,1302],665,1.9,'Два луча и первый знак строки 19',34.6):scene(196,[5751,2842],658,1.9,'Одинарная строка 7 на f68r3',84)}
  ${words(i)}</div>`;
 const experiment=`<article class="card pad"><div class="pair"><span class="over">Как проверить место стыка</span><button id="findJoin">Найти минимум</button></div>
 <p>Разделим круг на 18 равных частей. Одну пару соседних мест сведём в одно, поместив строку посередине. Повернём всю сетку до лучшего совпадения. Чем меньше ошибка, тем лучше.</p>
 <div class="pair"><div><div class="bignum" id="rms">${dg(model[2],2)}</div><span class="small">${assume?'пара у строки '+assume:'17 равных частей'}</span></div>
 <div><div class="count">${dg(fit[0][2],2)}</div><small>17 равных</small></div>
 <div><div class="count">${dg(best[2],2)}</div><small>минимум у ${best[0]}</small></div></div>
 <div class="fit">${fit.map(([k,a,r])=>`<button data-action="fit" value="${k}" aria-pressed="${assume===k}" title="${k?'Двойная строка '+k:'Все интервалы равны'}">${k||'Ровно'}<b>${dg(r,1)}</b></button>`).join('')}</div>
 <div class="small">Среднеквадратичная ошибка для ${m==='rms'?'направлений 17 строк':'середин 17 групп звёзд'}. ${m==='rawstar'?'Здесь центр выбран на глаз.':'Центр оценён по внешним дугам.'} Значения выше рассчитаны с учётом формы круга. На фото показаны направления без тонкой поправки на эллиптичность.</div></article>`;
 stage.innerHTML=intro('Одна строка на два луча','На обороте, f67v1, от Солнца расходятся 18 лучей, а радиальных строк 17. Можно ли найти место соединения без чтения букв? Выберите направление и сравните ошибки.')+
 `<div class="pair controls">${pills('fitType',[['rms','По строкам'],['rmsstar','По звёздам'],['rawstar','Звёзды · иной центр']],m)}
 <div class="row"><button id="mask" aria-pressed="${masked}">${masked?'Вернуть снимок':'Оставить только звёзды'}</button>${masked?'':toggle('sunPaint','Разметка',sunPaint)}</div></div>
 <div class="grid photoLeft"><figure class="card pad">${paint}
 <figcaption>${masked?'Скрыты снимок, буквы и солнечные лучи. Видны 39 центров звёзд и расчётные направления строк.':'Бирюзовые и три сиреневых кольца отмечают звёзды. Розовые отмечают концы лучей. Выбранная строка и её лучи выделены золотым. Пунктир показывает расчёт. Тёмные номера у строк с рамкой.'}</figcaption></figure>
 <div class="grid">${experiment}
 ${masked?`<div class="note">В этом режиме программа сравнивает только углы звёзд. Откройте снимок, чтобы увидеть, куда на самом деле ведут лучи Солнца.</div>`:
 `<article class="card pad"><div class="reading">${read(v1(l))}</div><div class="rule"></div>${w?`<div class="reading">${read(v1(w))}</div><p class="small">Ближайшая внешняя рамка · ${w} из 12.</p>`:`<p>У этой строки нет внешней рамки. Она направлена к сгибу или к краю листа.</p>`}</article>`}
 </div></div>
 ${masked?'':`<section class="card pad"><h2>Проверка по первым знакам</h2><p>К началу <code>pchod</code> на f67v1 сходятся два волнистых луча. В 142 радиальных строках только две начинаются с <code>p</code>. Обе начинаются с <code>pchod</code>. У второй, на f68r3, нет двойного соединения.</p>
 <div class="grid two">${lineImg(v1(19))}${lineImg(r3(7))}</div>
 <p>На f68r3 по серединам строк простая сетка на восемь направлений даёт ошибку 3,38°. Если сдвоить седьмую строку в сетке на девять мест, получим 9,80°. Этого недостаточно для чтения знака как числа «два». В обычном тексте 333 из 376 строк с начальным <code>p</code> приходятся на начало абзаца по ZL. Это возможный сигнал начала.</p>
 <p class="small">${link('#stars/f68r3.7','Рассмотреть f68r3 →')} · ${near('p_radial','Радиальные строки')} · ${near('r3_tests','Проверка переноса')}</p></section>`}
 <div class="grid two">${art('Что предсказывают звёзды',`<p>Разделим их по углу. При разрыве больше 8° начинается новая группа. Получаются 17 групп, и разбиение сохраняется при порогах от 3,5° до 13,5° с шагом в полградуса. Сравним угловые центры групп с серединами промежутков между расчётными строками.</p>
 <p>Для пяти оценок центра по внешним дугам и трёх способов назначить угол группы первое место занимает строка 19. С центром на глаз средние направления указывают на соседнюю строку 20. Без привязки к центру саму сетку можно сдвигать, и 17 равных частей становятся конкурентоспособны.</p>
 <p class="small">${near('cluster','Пороги')} · ${near('star_best','Все центры')} · ${near('origin','Свободный центр')}</p>`)}
 ${art('Почему рамок двенадцать',`<p>Первые шесть рамок ближе всего к строкам 14–19, следующие шесть к 22–27. Без рамок остаются 13, 20, 21, 28 и 29. Как раз в этих пяти местах меньше всего места у сгиба и края листа.</p>
 <p>Этот порядок держится в 7 290 вариантах расчёта. Модель, где у всех пяти рамок края непременно вышли бы за границу, верна только в 2 828 вариантах. Геометрия листа хорошо предсказывает очередность, но не делает отсутствие рамки неизбежным.</p>
 <p class="small">${near('space_ranks','Проверка размеров')} · ${near('pointers','Слова на f67v1 и f67r1')}</p>`)}</div>`;
 groupClick('[data-action="ray"]',v=>route(+v));
 groupClick('[data-action="fit"]',v=>route(+v||l,m,show,+v));
 groupClick('#fitType button',v=>route(l,v,v==='rms'?'yes':show,assume));
 click('#mask',()=>route(l,masked?m:m==='rms'?'rmsstar':m,masked?'yes':'no',assume));
 click('#findJoin',()=>route(best[0]));
 change('#sunPaint',()=>{sunPaint=!sunPaint;route(l,m,show,assume)})
}
let smallStars=true,largeStars=true,shape=true;
function stars(addr,index){
 const b=addr?.startsWith('f68r3.')&&D.words[addr];
 const l=b?+addr.slice(6):bound(addr?.slice(6),8,19,8),n=l-7;
 const name=b?r3(l):r1(l),sel=bound(index,0,D.groups[name].length,0);
 const route=(line=l,ix=sel)=>local('stars',b?r3(line):r1(line),ix);
 const allNames=b?range(22).map(k=>r3(k+1)):range(12).map(k=>r1(k+8));
 const controls=`<div class="pair controls">${pills('starMode',[['a','f67r1 · лучи'],['b','f68r3 · группы']],b?'b':'a')}
 ${switcher('starLocus','Надпись',allNames.map(a=>a+' · '+D.words[a][0].slice(0,20)+(D.words[a][0].length>20?'…':'')),name,allNames)}
 <div class="row">${toggle('small',b?'Группы':'Малые',smallStars)}${toggle('large',b?'Отдельные':'Большие',largeStars)}${toggle('shape',b?'Строки':'Контуры',shape)}</div></div>`;
 const aPic=()=>scene(194,rCenter,2110,1,'f67r1, 12 полей',0,1,({poly,line,mark,pin,amber,aqua,pink})=>{
  for(const a of D.wedges){
   const j=+a.id,t=-a.angle;
   if(shape){
    const verts=D.triangles.filter(r=>+r.wedge===j).map(at);
    poly(verts,j===n?'#ffcd53':'#554126',j===n?'#ffb03820':'none',j===n?2.8:1)
   }
   pin(polar(rCenter,t,924),j,j===n,false,'Поле '+j+' · '+a.count+' малых звёзд',false,'wedge')
  }
  if(smallStars)for(const z of D.little)mark(at(z),5,+z.note?'#ff8e97':+z.wedge===n?amber:aqua);
  if(largeStars)for(const z of D.large.filter(a=>+a.image===194))mark(at(z),10.5,'#ffb2dc')
 });
 const bPic=()=>scene(196,wCenter,2770,1,'f68r3, четыре группы звёзд между строками',0,1,({mark,pin,line,amber,aqua,poly})=>{
  if(smallStars)for(const a of D.dense)mark(at(a),7,+a.fold?'#ff8595':aqua);
  if(largeStars)for(const a of D.sparse)mark(at(a),a.kind==='cluster'?18:9,+a.line===l?amber:'#ffb2dc');
  if(shape){
   for(const z of range(8)){
    const row=D.view[r3(2+z)],t=point(wCenter,[row[1],row[2]]);
    pin(polar(wCenter,t,1138),z+2,z+2===l,true,'Радиальная строка '+(z+2),true,'spoke');
   }
   const pt=sel?D.groups[name][sel-1][1]:D.view[name];
   if(pt)mark([pt[1],pt[2]],9,amber)
  }
 });
 const counts=()=>`<div class="nums">${D.wedges.map(a=>`<button data-action="wedge" value="${a.id}" aria-pressed="${+a.id===n}">${a.id}<span>${a.count} ✧</span></button>`).join('')}</div>`;
 const blockCounts=range(4).map(j=>D.dense.filter(a=>+a.block===j+1).length);
 const box=()=>{
    const a=D.wedges[n-1],s=D.little.filter(z=>+z.wedge===n);
    const q=scene(194,at(a),325,.61,'Малые звёзды в поле '+n,+a.angle,1,({mark,aqua})=>{
      if(smallStars)for(const p of s)mark(at(p),29,+p.note?'#ff788d':aqua)
    });
    const v=D.large.filter(a=>+a.image===194&&+a.slot===n);
    return `<article class="card pad"><div class="grid keyrow"><div>${q}</div>
    <div><h2>Поле ${n}</h2><p><span class="bignum">${a.count}</span> малых звёзд</p><p>Крупных в том же направлении · ${v.length}</p>
    <p class="small">${n===5?'Третья отметка расплылась. Красноватое кольцо отмечает спорное место. Считаем его за одну звезду.':'Соседняя строка проходит между группами крупных звёзд. Номер означает близость по углу.'}</p>
    </div></div></article>`
 };
 const example=(row,j)=>{
  const nm=r3(row),q=D.groups[nm][j-1],v='#stars/'+nm+'/'+j;
  return `<figure>${windowPic(q[1],nm+', группа '+j,1.3,2.7,2.4)}<figcaption>${link(v,nm+' / '+j)} · <code>${esc(q[0])}</code></figcaption></figure>`
 };
 stage.innerHTML=intro(b?'Четыре группы на f68r3':'Сколько звёзд в луче?',b?'Между восемью строками, идущими к центру, чередуются густые и редкие группы. На внешнем кольце можно сравнить несколько повторов.':'На f67r1 большие и маленькие звёзды занимают разные части рисунка. Нумерация полей начинается перед верхней точкой. Выберите номер и уберите отметки, чтобы пересчитать звёзды.')+
 controls+
 (b?`<div class="row"><b>Плотные группы</b> <span class="count">${blockCounts.join(' + ')} = 59</span><span class="muted"> · отдельно отмечено ещё 11 мест</span></div>`:counts())+
 `<div class="grid photoLeft"><figure class="card pad">${b?bPic():aPic()}
 <figcaption>${b?'Бирюзовым обведены 59 фигур в плотных группах. Красноватая у сгиба читается хуже. Розовые кольца отмечают 11 мест среди подписей, включая скопление. Золотое отмечает выбор.':'Малые звёзды обведены бирюзовым, в выбранном поле золотым. Большие обведены розовым. Контуры — приближённые треугольники по краям краски.'}</figcaption></figure>
 <div class="grid">
 ${b?`<div class="sub">${range(12).map(j=>`<button data-action="spoke" value="${j+10}" aria-pressed="${j+10===l}">.${j+10}</button>`).join('')}</div>`:box()}
 <article class="card pad reading">${read(name,sel)}</article>
 ${b?`<p class="small">Номера 2–9 указывают на радиальные строки, 10–21 на подписи вокруг отдельных звёзд и скопления. У № 12 нет собственной отдельной звезды в подсчёте. ${link('#stars/f68r3.1/18','Внешнее кольцо')} · ${link('#stars/f68r3.22/1','Центр')}</p>`:`<div class="note">114 малых звёзд внутри двенадцати лучей. Снаружи ещё 21 крупная. Идут три одиночные звезды и девять пар.</div>`}
 </div></div>
 ${b?`<section class="card pad"><h2>Три проверяемых повтора</h2>
 <p>Первые два фрагмента — начало и конец повтора во внешней строке. Следующая пара стоит в соседних радиальных строках. Последняя встречается дважды в одной строке.</p>
 <div class="grid three">${[[1,18,1,20],[2,5,3,3],[8,2,8,5]].map(([p,j,q,k])=>`<div class="grid smallgap" style="grid-template-columns:1fr 1fr">${example(p,j)}${example(q,k)}</div>`).join('')}</div>
 <p>Внешняя последовательность по ZL читается <code>oteeody dascheedy oteeody</code>. IT отмечает неуверенное место в середине, <code>da?cheedy</code>. У каждой группы здесь отдельное положение на снимке.</p>
 <p class="small">${near('dense','59 отметок')} · ${near('sparse','Редкие группы')} · ${near('r3_all','106 позиций текста')} · ${link('#rays/19','Почему строка 7 важна для f67v1')}</p></section>`:
 `<div class="grid two">${art('Что объясняет число',`<p>В более просторных полях помещается больше звёзд. Для 48 способов измерить пригодную площадь связь от 0,67 до 0,76 по коэффициенту корреляции Пирсона. Для длины ближней строки по EVA связь слабее, 0,41 по ZL и 0,30 по IT.</p><p>Результат получен на 12 полях одного рисунка. Это оставляет простое объяснение размера группы. Прямого правила «число звёзд равно числу букв» нет.</p><p class="small">${near('restricted_fit','Площадь')} · ${near('associated','Длина')} · ${near('little','114 точек')} · ${near('large','Крупные звёзды')}</p>`)}
 ${art('Где остаётся сомнение',`<p>В пятом луче одно пятно легко принять за две фигуры. При замене счёта в нём с 8 на 7 или 9 связь числа звёзд с площадью сохраняется. Между краями краски и расчётным треугольником местами видно расхождение. Граница работает как приближение.</p>
 <p>${link('#stars/f67r1.12','Сверить спорное место')} · ${link('#stars/f68r3.7','Посмотреть другой рисунок')}</p>`)}</div>`}`;
 groupClick('#starMode button',k=>local('stars',k==='a'?'f67r1.8':'f68r3.7'));
 groupClick('[data-action="wedge"]',v=>route(+v+7,0));
 groupClick('[data-action="spoke"]',v=>route(+v,0));
 change('#small',()=>{smallStars=!smallStars;route()});
 change('#large',()=>{largeStars=!largeStars;route()});
 change('#shape',()=>{shape=!shape;route()});
 change('#starLocus',v=>local('stars',v,0));
 const el=$('.reading');
 if(b)el.querySelectorAll('[data-group]').forEach(k=>{k.removeAttribute('data-group');k.onclick=()=>route(l,+k.value)})
}
let limitsVisible=true;
function rim(j,rule='mid'){
 const n=bound(j,1,46,25),a=D.caps[n-1],next=D.caps[n%46],type=['start','mid','end'].includes(rule)?rule:'mid';
 const word={y:'Жёлтая заливка',p:'Пара точек',v:'Встречные углы',d:'Чёрточки или несколько пар точек',b:'Бледное поле',f:'Сгиб'};
 const title=word[a.after[0]]+(a.after.endsWith('?')?' · неуверенно':'');
 const left=at(a),right=at(next),t=point(mCenter,left),width=+a.step>20?435:445;
 const focus=polar(mCenter,t+(+a.step>20?0:+a.step*.42),Math.hypot(left[0]-mCenter[0],left[1]-mCenter[1]));
 const full=scene(194,mCenter,2580,1,'Внешний круг на f67r2',0,1,({line,mark,amber,aqua})=>{
  for(const z of D.caps){
    if(!limitsVisible&&+z.cap!==n)continue;
    const theta=point(mCenter,at(z));
    const selected=+z.cap===n,col=selected?amber:+z.steep>=2?aqua:'#ff94b1';
    if(selected)mark(at(z),12,amber);
    line(polar(mCenter,theta,1111),polar(mCenter,theta,1243),'#172f35',selected?4.7:3.3);
    line(polar(mCenter,theta,1111),polar(mCenter,theta,1243),col,selected?3:1.75)
  }
 });
 const sample=scene(194,focus,width,2.52,'Метка '+n+' и поле после неё',-t-(+a.step>20?0:+a.step*.42),1,({line,aqua,amber})=>{
   if(limitsVisible)for(const z of D.caps){
     const u=point(mCenter,at(z)),v=Math.hypot(+z.x-mCenter[0],+z.y-mCenter[1]);
     const k=+z.cap===n?amber:aqua;
     for(const sign of [-1,1]){
      const x=polar(mCenter,u,v+sign*28),y=polar(mCenter,u,v+sign*55);
      line(x,y,'#173332',5);line(x,y,k,2.7)
     }
   }
 });
 const spots=range(4).map(i=>{
   const l=D.caps[24+2*i],r=D.caps[25+2*i];
   return type==='start'?+l.angle:type==='end'?+r.angle:(+l.angle+ +r.angle)/2
 });
 const arc=spots[3]-spots[0],expect=45;
 const calc=range(4).map(i=>spots[i]-spots[0]);
 const graph=`<svg role="img" aria-label="Сравнение реального расстояния и делений по 15 градусов" width="100%" viewBox="0 0 560 119">
 <g stroke="#c1c6b8" stroke-width="1"><path d="M25 29H530M25 90H530"/></g>
 ${[calc,range(4).map(i=>i*15)].map((t,j)=>t.map(v=>`<g transform="translate(${27+v*11} ${29+61*j})" fill="${j?'#8b3d25':'#086663'}"><circle r="5"/><text font-size="16" y="${j?24:-12}" text-anchor="middle">${dg(v,j?0:1)}</text></g>`).join('')).join('')}
 <g stroke="#999" stroke-dasharray="4 4">${calc.map((v,j)=>`<path d="M${27+v*11} 36L${27+j*15*11} 83"/>`).join('')}</g></svg>`;
 const detail=scene(194,[3755,2830],2250,6.35,'Три нижние строки на f67r2');
 const strip=scene(194,polar(mCenter,203,1130),1010,4.62,'Четыре жёлтых звена на юго-западе',-203,1,({mark,aqua,amber,line})=>{
    if(limitsVisible)for(let i=24;i<32;i++){
     const z=D.caps[i],u=point(mCenter,at(z)),v=Math.hypot(+z.x-mCenter[0],+z.y-mCenter[1]);
     line(polar(mCenter,u,v+31),polar(mCenter,u,v+65),'#163334',4);
     line(polar(mCenter,u,v+31),polar(mCenter,u,v+65),i%2?amber:aqua,2.15)
    }
 });
 stage.innerHTML=intro('Можно ли отсчитывать по ободку?', 'На краю f67r2 повторяются группы поперечных штрихов. Пройдите вдоль них и проверьте, делят ли соседние жёлтые звенья круг на равные части.')+
 `<div class="grid photoLeft"><figure class="card pad">${full}<figcaption>Штрихи отмечены на 46 видимых местах. Розовым помечены четыре группы с малым числом контрастных штрихов. Слева часть окружности скрыта сгибом.</figcaption></figure>
 <div class="grid">
 <article class="card pad">
 <div class="pair"><span class="over">Группа ${n} из 46 · ${dg(a.angle)}</span>${toggle('limits','Метки',limitsVisible)}</div>
 <figure>${sample}<figcaption>${title}. ${n===36?'До следующей видимой группы 40,1°.':'До следующей группы '+dg(a.step,2)+'.'} ${limitsVisible?'Жёлтая черта отмечает выбранное место.':''}</figcaption></figure>
 <div class="row"><button id="earlier" aria-label="Предыдущая группа">←</button><input id="spot" aria-label="Группа штрихов" type="range" min="1" max="46" value="${n}"><button id="later" aria-label="Следующая группа">→</button></div>
 <div class="fit">${[1,12,13,14,15,25,27,29,31,36,37].map(k=>`<button data-action="cap" value="${k}" aria-pressed="${n===k}">${k}</button>`).join('')}</div>
 <p class="small">Программа нашла здесь ${a.steep} штр. с высоким контрастом и малым наклоном. В 42 из 46 мест есть хотя бы два таких штриха, без строгого отбора по наклону и контрасту — в 43. Общее число зависит от того, как объединять близкие штрихи.</p>
 </article>
 <article class="card pad"><h2>Четыре жёлтых звена</h2>
 <figure>${strip}<figcaption>Начало каждого звена отмечено бирюзовым, конец золотым. Между звеньями видны пары точек.</figcaption></figure>
 ${pills('measure',[['start','Начала'],['mid','Середины'],['end','Концы']],type)}
 <div class="small">Вверху измерение на фото. Внизу идеальный шаг 15°.</div>${graph}
 <div class="note"><b>${dg(arc,2)} при ожидаемых ${dg(expect,0)}.</b> У 24 равных частей три шага займут 45°. Здесь даже с запасом на ошибку по 3° с двух сторон и при смене центра выходит меньше.</div></article>
 </div></div>
 <div class="grid two">${art('Что этот тест исключает',`<p>Если считать жёлтые поля 25–26, 27–28, 29–30 и 31–32 последовательными звеньями, ободок не годится как точная шкала с 24 равными делениями. Число нарисованных звеньев всё ещё может быть 24. Повреждение у сгиба мешает полному подсчёту.</p><p>Между видимыми группами обычно от 5,31 до 9,20°. Если и за сгибом интервалы были такими же, потребуется от четырёх до шести дополнительных групп штрихов. Это условная оценка. Группа штрихов и целое звено — разные единицы.</p><p class="small">${data('caps','Точки')} · ${data('bounds','Семь геометрий')} · ${data('fold','Сгиб')}</p>`)}
 ${art('Есть ли таблица под кругом?',`<p>Только первая строка имеет 12 групп в обеих транскрипциях. Во второй их 10 по ZL и 9 по IT, в третьей 13 и 12. Даже пробелы первой строки расходятся с сеткой равных столбцов.</p><p>Дважды подряд видно <code>ykchey</code>. В верхней строке два <code>ydaiin</code> разделены <code>qkoy</code>. Это надёжные ориентиры для чтения.</p><p class="small">${data('grid_best','Положение пробелов')} · ${data('gap_period','Проверка периода')}</p>`)}</div>
 <section class="card pad"><h2>Три строки под рисунком</h2><figure>${detail}</figure>
 ${[72,73,74].map(k=>`<div class="rule"></div>${text(r2(k))}${words(r2(k))}`).join('')}</section>`;
 const route=(v=n,p=type)=>local('rim',v,p);
 change('#spot',v=>route(+v));click('#earlier',()=>route(mod(n-2,46)+1));click('#later',()=>route(mod(n,46)+1));
 change('#limits',()=>{limitsVisible=!limitsVisible;route()});
 groupClick('[data-action="cap"]',v=>route(+v));groupClick('#measure button',v=>route(n,v))
}
function sky(name='Cologne',lo=1001,kind='sign'){
 const model=name==='other'?name:'Cologne',start=[1001,1300,1404].includes(+lo)?+lo:1001;
 const pick=a=>+a.start===start&&a.model===model;
 const closest=D.best_date.find(pick),choices=D.free_phase.filter(pick),goal=model==='Cologne'?[11,9,1,5,7,6,4]:[10,12,8,5,2,3,4];
 const free=choices.find(a=>a.origin===kind)||choices[0];
 const route=(v=model,y=start,t=kind)=>local('sky',v,y,t);
 const date=s=>s.slice(0,10).split('-').reverse().join('.');
 const targets=planetIDs.map((p,j)=>{
   const target=goal[j],lng=+closest[p],aq=+closest['d'+p],real=Math.floor(lng/30)+1,dist=mod(lng-(target-.5)*30+180,360)-180;
   if(Math.abs(Math.abs(dist)-15-aq)>.00001)throw Error('Сектор не совпадает');
   const pos=50+dist*100/150;
   return `<tr><td>${planet[p]}</td><td>${zSigns[target-1]}</td><td>${dg(lng)}<br><span class="small">${zSigns[real-1]}</span></td>
   <td class="narrowHide" style="width:28%"><div class="track"><span class="bar" style="left:40%;width:20%"></span><span class="mark ${aq<=0?'ok':''}" style="left:${pos}%"></span></div></td>
   <td class="${aq<=0?'good':'bad'}">${aq<=0?'внутри':'вне на '+dg(aq)}</td></tr>`
 }).join('');
 const words={sign:'Середины знаков',disk:'Лица рукописи',print:'Символы книги 1500 года'};
 const controls=choices.map(r=>[r.origin,words[r.origin]]);
 const inRange=+free.upper_minus15<0;
 stage.innerHTML=intro('Когда так стояли светила?','Проверяем буквальное прочтение рисунка как карты неба на одну дату. Каждому светилу разрешено любое положение внутри заданного знака. В расчёте знак занимает 30°.')+
 `<div class="pair controls">${pills('skyModel',[['Cologne','Как в книге 1500 года'],['other','Второй порядок домов']],model)}
 ${pills('skyDates',[[1001,'1001–1500'],[1300,'1300–1450'],[1404,'1404–1438']],start)}</div>
 <div class="note"><b>Одновременных совпадений всех семи нет.</b> В выбранном варианте надо расширить каждый знак на ${dg(closest.upper,2)} с обеих сторон, чтобы хотя бы раз вместить все семь.</div>
 <article class="card pad"><div class="pair"><h2>Ближайшее расположение · ${date(closest.time)}</h2><span class="small">Юлианский календарь · около ${closest.time.slice(11,16)} UT</span></div>
 <p class="small">Из всех моментов выбрали тот, где самое большое отклонение от своего знака минимально. <span class="narrowHide">Бирюзовое поле в центре шкалы — нужный знак. Вертикальная черта — расчётное положение. Показано по 75° с каждой стороны от центра.</span></p>
 <table><thead><tr><th>Светило</th><th>Цель</th><th>Долгота</th><th class="narrowHide">Относительно цели</th><th>Итог</th></tr></thead><tbody>${targets}</tbody></table>
 <p class="small">Выбор даты иллюстрирует величину промаха и ничего не датирует. Во всём интервале 1001–1500 нет совпадения даже при исключении любого одного из семи светил.</p></article>
 <div class="grid two"><article class="card pad"><h2>Если разрешить вращать весь зодиак</h2>
 <p>Теперь допускаем любой общий угол. У каждого светила по 15° запаса в обе стороны от опорной точки. Выберите, что взять за такую точку.</p>
 ${pills('skyBasis',controls,free.origin)}
 <p><span id="freeError" class="count ${inRange?'good':'bad'}">${inRange?'Остаётся запас ':'За пределами на '}${dg(Math.abs(+free.upper_minus15),2)}</span> · ${date(free.date)}</p>
 <p>При повороте на ${dg(free.rotation)} максимальное отклонение составляет ${dg(15+ +free.upper_minus15,2)}. ${inRange?'Так можно подобрать дату для рисунка печатной книги. Этот опыт показывает, как добавленная свобода порождает удачную дату.':'Даже свободный поворот не вместил все семь в заданные пределы.'}</p>
 <p class="small">Другая вычислительная библиотека даёт для этого момента ${dg(15+ +free.engine_minus15,2)}. В качестве опорных точек печатные символы доступны только при первом порядке.</p></article>
 ${art('Что именно исключено',`<p>В первом варианте сектор 1 считается Водолеем, соседний по часовой стрелке Козерогом. Во втором сектор 1 — Козерог, соседний — Водолей. В обоих случаях у Солнца остаётся Лев, у Луны Рак. Пять других светил переходят в свои вторые знаки.</p>
 <p>Результат зависит от этого правила и от выбора тропического зодиака. Назначив светила местам заново, легко получить совпадение. За 182 625 суточных отсчётов при свободной перестановке светил исходный набор мест совпал в трёх отсчётах, второй в одном.</p>
 <p><a href="#match">К двум рисункам →</a> · <a href="#test">Откуда берутся два порядка →</a></p>`)}</div>
 <article class="card pad"><h2>Проверка между суточными отсчётами</h2><p>Долготы видимые, геоцентрические, от весеннего равноденствия даты. Для каждого полудня проверено, могут ли светила успеть войти в требуемые знаки за полсуток до или после него. В качестве консервативной границы взяты 20° в сутки для Луны и 4° для остальных. Возможные интервалы делились пополам до исключения или уточнения минимума.</p>
 <p>В полуденных расчётах максимальные скорости составили 15,39° и 2,21° в сутки после округления вверх. Библиотеки Swiss Ephemeris и Astronomy Engine сверены на 518 различных моментах. Максимальное расхождение по долготе составило 0,076°. Границы численные, условные на выбранные пределы скоростей. Точность записи даты в таблице не указывает на точность средневекового календаря.</p>
 <p class="small">${data('best_date','Ближайшие моменты')} · ${data('partial_sky','По шесть светил')} · ${data('shifts_sky','Перестановки')} · ${data('free_phase','Повороты')} · ${data('ephemeris_deltas','Проверка вычислений')} · <a href="#source">Библиотеки</a></p></article>`;
 groupClick('#skyModel button',v=>route(v,start,v==='other'&&kind==='print'?'sign':kind));
 groupClick('#skyDates button',v=>route(model,+v));
 groupClick('#skyBasis button',v=>route(model,start,v))
}
function test(which='red',edition='ZL'){
 const series=['red','face','line'].includes(which)?which:'red',ed=edition==='IT'?'IT':'ZL',k=Number(ed==='IT');
 const row=D.pairs.filter(a=>a.edition===ed&&a.series===series),full=row.find(a=>a.control==='full'),part=row.find(a=>a.control==='marks');
 const a=D.orientation;
 const view=i=>{
   const locus=r2(series==='red'?i:series==='face'?i+51:72);
   const v=series==='line'?D.words[locus][k].split(' ')[i-1]:D.words[locus][k];
   return `<div><div class="pair"><span class="over">${i} · ${zSigns[+a[i-1].number-1]}</span>${series==='line'?text(locus+'/'+i,'Слово '+i):link('#page/'+locus,locus)}</div>
   ${series==='line'?'':photo(locus,1.15,4.6,2.4)}<code>${esc(v)}</code></div>`
 };
 const names=[['T',1,2],['J',3,12],['M',4,11],['V',5,10],['m',6,9]];
 const pairs=names.map(([p,i,j])=>`<div><h3>${planet[p]}</h3><div class="grid smallgap" style="grid-template-columns:1fr 1fr">${view(i)}${view(j)}</div></div>`).join('<div class="rule"></div>');
 const photoRow=arr=>`<div class="grid three">${arr.map(n=>`<figure>${photo(n,1.21,2.65,2.48)}<figcaption>${text(n)} · <a href="Два_ключа.html#label/${n}">В зодиаке</a></figcaption>${words(n)}</figure>`).join('')}</div>`;
 stage.innerHTML=intro('Пять пар и две одиночные позиции','В старой схеме обителей каждому из пяти светил принадлежат два знака, Солнцу и Луне по одному. Если в одной из строк написано имя управителя, в пяти парах можно ожидать сходного письма.')+
 `<div class="pair controls">${pills('where',[['red','Красные строки'],['face','Под лицами'],['line','Первая строка снизу']],series)}
 ${pills('trans',[['ZL','ZL'],['IT','IT']],ed)}</div>
 <div class="grid photoLeft"><section class="card pad">${pairs}</section>
 <div class="grid">
 <article class="card pad"><h2>Сходство в парах</h2><p>Для каждой пары считаем, сколько вставок, замен и удалений нужно, чтобы превратить запись в другую. Делим на длину большей и вычитаем из единицы. Тогда 1 означает полное совпадение.</p>
 <div class="pair"><div><div class="bignum">${fmt(full.observed,3)}</div><span class="small">среднее пяти пар</span></div>
 <div><div class="count">${fmt(full.average,3)}</div><span class="small">при перестановках</span></div></div>
 <p><b>${(+full.ge).toLocaleString('ru-RU')} из 62 370</b> разбиений дают не меньшее сходство. Если сохранить места Солнца и Луны и сопоставлять занятые места с пустыми, таких разбиений ${part.ge} из 120.</p>
 <div class="note">Заметного преимущества у предсказанных пар нет. Даже положительный результат в одной паре не доказывал бы чтение.</div>
 <p>Проверка чувствительности прошла на 120 наборах искусственных слов в каждом из трёх режимов. В копии второго слова пары заменяли ноль, одну или две буквы. Все 360 опытов прошли порог в обоих сравнениях.</p>
 <p class="small">${data('matching','Все тесты')} · ${data('word_pairs','Каждая пара')} · ${data('control_counts','Положительная проверка')}</p></article>
 ${art('Два порядка домов',`<p>Если считать одну из двух обителей каждого светила занятой, подходят два порядка. Первый совпадает с книгой. Второй меняет местами знаки внутри каждой пары и Солнце с Луной. Подбор разрешает 336 из 792 возможных семёрок.</p>
 <p>Цвет лиц чередуется, если обменять цвета у мест Солнца и Луны. С этим условием остаются 32 из 792 семёрок, а среди 24 поворотов и отражений данного узора подходят два. Правило выбрано по уже виденному рисунку.</p><p class="small">${data('selection','Подсчёт')} · ${data('faces','Цвет и положение')} · ${link('#match','К сравнению')}</p>`)}
 </div></div>
 <article class="card pad"><h2>Почему соблазнительно прочесть okal как Юпитер</h2>
 <p>В книге Юпитер стоит в Стрельце. На зодиакальной странице Стрельца в рукописи действительно есть цельная подпись <code>okal</code>. Посмотрите, где ещё она встречается.</p>
 ${photoRow(['f73v.27','f72r2.9','f72r2.11'])}
 <p>Слева Стрелец, в середине и справа Близнецы. У Близнецов управитель Меркурий. На листе Весов, f72v1.16, есть ещё один спорный случай. Вне f67r2.22 группа <code>okal</code> между границами встречается 135 раз в ZL и 137 раз в IT, если убрать неуверенные разделители между буквами.</p>
 <p>На снимке Близнецов идут четыре подписи <code>okalar · okal · okaly · okal</code>. Читайте слева направо по дуге. Сравните с одиночным чтением в Весах.</p>
 <div class="grid two"><figure>${scene(203,[5273,812],1190,1.96,'Близнецы, ряд из четырёх подписей')}<figcaption>f72r2.8–11 · ${link('Два_ключа.html#label/f72r2.8','Смотреть по одной')}</figcaption></figure>
 <figure>${photo('f72v1.16',1.22,2.96,2.45)}<figcaption>${text('f72v1.16')} · Весы</figcaption>${words('f72v1.16')}</figure></div>
 <p>Второй знак Юпитера — Рыбы. Там есть похожие начала, но у звёзд нет точной отдельной подписи <code>okal</code>. Пять из шести остальных подписей целиком в тексте больше не повторились. Для шестой <code>okain am</code> есть совпадение после снятия границ.</p>
 <p class="small">${data('candidate','Частоты')} · ${data('concordance','Все вхождения')} · ${data('transfers','По знакам')}</p></article>
 <section class="card pad"><h2>Проверка ключа на трёх словах</h2>
 <p>Возьмём латинские названия из печатной традиции и чтения по ZL с окончанием <code>am</code>. Проверим правило, в котором каждая входная буква всегда заменяется одной и той же цепочкой любой длины, даже пустой. Порядок сохраняется.</p>
 <div class="grid three">${[[15,'T'],[22,'J'],[28,'V']].map(([i,k])=>`<figure>${photo(r2(i),1.2,2.65,2.45)}<figcaption>${text(r2(i))} · <code>${esc(D.words[r2(i)][0])}</code></figcaption><div style="max-width:230px">${keyPhoto(k)}</div></figure>`).join('')}</div>
 <div class="grid two">
 <div><h3>Из рукописи в латынь</h3>
 <ol><li>Сопоставим <code>okal</code> и <code>okainam</code> словам <i>Iuppiter</i> и <i>Venus</i>. У входов общее начало <code>oka</code>. У выходов нет общей первой буквы.</li>
 <li>Значит, <code>oka</code> должно дать пустую строку. На долю <code>l</code> остаётся всё <i>Iuppiter</i>.</li>
 <li>В <code>dolchsody</code> тоже есть <code>l</code>. В <i>Saturnus</i> нет <i>Iuppiter</i>. Противоречие.</li></ol></div>
 <div><h3>Из латыни в рукопись</h3><ol>
 <li>У <i>Saturnus</i> и <i>Venus</i> общий конец <code>nus</code>. Их выходы оканчиваются на разные знаки. Буквы <code>n</code>, <code>u</code>, <code>s</code> исчезают.</li>
 <li>У <i>Saturnus</i> и <i>Iuppiter</i> теперь общая конечная <code>r</code>. Она тоже исчезает. Тогда <code>t</code> у Сатурна обязана исчезнуть, иначе давала бы в конце <code>y</code>, которого у Юпитера нет.</li>
 <li>В <i>Iuppiter</i> повторяются <code>i</code> и <code>p</code>. В <code>okal</code> повторов нет. Остаётся <code>e</code>, которая должна дать всё <code>okal</code>. Но она есть и в <i>Venus</i>, а в <code>okainam</code> цепочки <code>okal</code> нет.</li>
 </ol></div></div>
 <p class="note">Ни одно из 2 400 сочетаний транскрипций, направлений, форм имён и правил разбиения не дало точной таблицы для семи подписей. Для базового чтения проверены также все 5 040 перестановок имён в двух падежах. Это ограничивает данный тип замены. Другой язык, другая орфография, значения целых слов и контекстные правила остаются открытыми.</p>
 <p class="small">${data('planet_names','2 400 случаев')} · ${data('name_shuffles','Перестановки')} · ${data('name_validation','Независимый перебор разбиений')}</p>
 </section>`;
 groupClick('#where button',v=>local('test',v,ed));groupClick('#trans button',v=>local('test',series,v))
}
function source(){
 const books=D.prints.map(q=>`<li>${link(q.viewer,'Сакробоско · '+printTitles[q.year])}. Bayerische Staatsbibliothek, München, ${esc(q.call_number)}. Кадр ${q.canvas}. ${link(q.manifest,'Манифест')} · ${link(q.iiif,'Фото')}.</li>`).join('');
 stage.innerHTML=intro('Источники и пределы чтения','Отдельные номера и цветные метки поверх рисунков добавлены здесь. Измерения по фотографиям допускают ошибку из-за складок, кривизны листа, бликов и выбора границ.')+
 `<div class="grid two"><div class="grid">
 ${art('Рукопись и буквы',`<p>${link('https://collections.library.yale.edu/catalog/2002046','Beinecke Rare Book and Manuscript Library, Yale University, MS 408')}. Встроены оригинальные JPEG 1006194, 1006195, 1006196, 1006203, 1006205 и 1006207. Увеличение и поворот делаются на экране.</p>
 <p>${link('https://www.voynich.nu/transcr.html','Транслитерации IVTFF')} ZL3b Рене Зандбергена и Габриэля Ландини и IT2a Такэси Такахаси. ${link('https://www.voynich.nu/roadmap.html#cop','Условия использования')}. У редакций есть общая история. Совпадение чтений помогает при сверке, но не гарантирует независимой проверки.</p>
 <p>Коды EVA обозначают формы знаков. Буква <code>p</code> обозначает здесь форму со штоком. Звучание неизвестно. В <code>a[m:g]</code> последняя буква читается двумя способами, вопрос означает неразобранное место. Слабый разделитель обозначен запятой. В кнопках отдельных групп показан один нормализованный вариант.</p>
 <p>Первоначальные координаты части слов из ${link('https://simoneresearch.com/research/voynich/explorer/limitations/','Voynich Explorer')} v1.3.1, Simone Systems Research. Ryan Allen, Voynich glyph map, ${link('https://ryanallen.com/voynich/glyph-map.html','ryanallen.com/voynich')}. Также The Voynichese Project. Выборка и адаптированные координаты по ${link('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0')}. Позиции надписей, звёзд и полей заново сверены для этой работы.</p>`)}
 ${art('Четыре издания о сфере',`<p>Книги выбраны для сравнения разных схем. Это небольшая целевая выборка, две иллюстрации с одинаковым порядком могут зависеть от общего образца. Указана дата издания или её приближение.</p><ol>${books}</ol><p>Все четыре снимка помечены в каталоге как ${link('https://creativecommons.org/publicdomain/mark/1.0/','Public Domain Mark 1.0')}. Здесь загруженная версия каждого снимка встроена целиком. ${data('prints','Размеры и SHA-256')}.</p>`)}
 </div><div class="grid">
 ${art('Что было известно',`<ul>
 <li>Круги и числа фигур описывал Хорхе Столфи. См. ${link('https://www.ic.unicamp.br/en/~stolfi/EXPORT/voynich/00-06-07-word-grammar/Notes/040/html/f67r2.htm','f67r2')}, ${link('https://ic.unicamp.br/en/~stolfi/voynich/Notes/040/html/f67v1.htm','f67v1')} и ${link('https://www.ic.unicamp.br/~stolfi/EXPORT/projects/voynich/00-EXPORT/98-02-01-lotsa-labels/labels-t.html','альтернативный порядок светил')}.</li>
 <li>Сопоставление с семью светилами на гравюре 1500 года, два порядка обителей, исключение для цветов и предложенная астрономическая проверка обсуждались в ${link('https://www.voynich.ninja/thread-4089.html','ветке oshfdk и R. Sale, 2023')}. ${link('https://www.voynich.ninja/showthread.php?mode=linear&pid=56504&tid=4089','Сообщение о цвете')}.</li>
 <li>О знаках и обителях см. ${link('https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Ptolemy/Tetrabiblos/1b%2A.html','Птолемей, «Четверокнижие», I.12, I.17 и I.19')}. Термин «обитель» обозначает знак, приписанный светилу.</li>
 <li>Другие разборы и подсчёты на ${link('https://voynich.site/folio/f67r2?lang=en','voynich.site, f67r2')}, ${link('https://thevoynich.org/resources/readers/static_wheel_dispatch_2026-11-20/read_the_wheels.html','thevoynich.org, лучи')} и ${link('https://www.thevoynich.org/resources/readers/wheel_reading_campaign_2026-11-25/astronomical/report.source.html','f68r3')}. Счёт здесь сделан по своим координатам на снимках.</li>
 </ul>`)}
 ${art('Что проверено здесь',`<p>Заново измерены четыре печатных рисунка и расположение текстов на листах. Рассмотрены все повороты и отражения, размеры полей, сходство пар, допустимые буквенные таблицы, возможные положения светил, пропуск рамок у края, положение двойного луча и контрпример на f68r3. Не все признаки выбраны заранее.</p>
 <p>Эфемериды Moshier через ${link('https://www.astro.com/swisseph/swisseph.pdf','Swiss Ephemeris')} и ${link('https://pypi.org/project/pysweph/2.10.3.6/','pysweph 2.10.3.6')}. Дополнительный расчёт через ${link('https://pypi.org/project/astronomy-engine/2.1.19/','Astronomy Engine 2.1.19')}.</p>
 <p>Все вкладки и снимки работают без сети. Ссылки на таблицы и соседние издания требуют полной папки. ${link('analysis/cycles408/rim/README.md','Измерения f67r2')} · ${link('analysis/cycles408/near/README.md','Соседние рисунки')} · ${link('Войнич_чтение.pdf','Разбор в PDF')}.</p>`)}</div></div>`
}
render();
