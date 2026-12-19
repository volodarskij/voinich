'use strict';
const by=id=>document.getElementById(id);
const $=q=>document.querySelector(q);
const D=JSON.parse(by('data').textContent);
const photos={},sources=['ZL','IT','U','V'];
for(const [id,p] of Object.entries(D.photos)){
 const raw=atob(p.pop()),bytes=new Uint8Array(raw.length);
 for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
 photos[id]=URL.createObjectURL(new Blob([bytes],{type:'image/jpeg'}));
}
by('data').remove();
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const fmt=(x,n=2)=>(+x).toFixed(n).replace('.',',');
const mod=(x,n)=>(x%n+n)%n;
const angle=x=>mod(x+180,360)-180;
const range=n=>Array.from({length:n},(_,i)=>i);
const entry=(p,n,d)=>Number.isInteger(+p)&&+p>=1&&+p<=n?+p:d;
const main=by('content');
function crop([id,x,y,t,w],alt,r=1.15,mirror=false){
 const [W,H]=D.photos[id];
 return `<div class="crop" style="--r:${r}" data-geom="${[x,y,t,w,+mirror].join(' ')}"><img width="${W}" height="${H}" draggable="false" alt="${esc(alt)}" src="${photos[id]}"></div>`;
}
function adjust(el){
 const [x,y,t,w,m]=el.dataset.geom.split(' ').map(Number);
 el.firstElementChild.style.transform=`scale(${el.getBoundingClientRect().width/w}) rotate(${t}deg) ${m?'scaleX(-1)':''} translate(${-x}px,${-y}px)`;
}
const ro=new ResizeObserver(rows=>rows.forEach(row=>adjust(row.target)));
function fit(){
 ro.disconnect();main.querySelectorAll('.crop').forEach(el=>{adjust(el);ro.observe(el)});
}
function photo(coords,alt,caption,ratio=1.15,mirrored=false){
 return `<figure class="photo">${crop(coords,alt,ratio,mirrored)}<figcaption>${caption}</figcaption></figure>`;
}
function src(id,name){
 return `<a target="_blank" rel="noopener" href="${D.photos[id][2]}">${name} ↗</a>`;
}
function stats(arr){
 return `<div class="nums">${arr.map(([k,v])=>`<div><strong>${k}</strong><span>${v}</span></div>`).join('')}</div>`;
}
function trig(t,r){
 const [cx,cy,a,b,d]=D.geom;
 t*=Math.PI/180;
 return [cx+r*(a*Math.sin(t)-b*Math.cos(t)),cy+r*(b*Math.sin(t)-d*Math.cos(t))];
}
const xy=(t,r)=>trig(t,r).map(v=>v.toFixed(2)).join(' ');
function face(caption,measure=false){
 return `<figure><div class="face">${crop([187,1726,1458,0,2590],'Круговой рисунок на обороте листа 57',1)}
 <svg viewBox="431 163 2590 2590" xmlns="http://www.w3.org/2000/svg" class="${measure?'measure':''}" id="circle" aria-hidden="true"></svg></div>
 <figcaption>${caption} ${src(187,'Полный снимок')}</figcaption></figure>`;
}
const themes=[
 ['Начало ряда','После широкого промежутка стоит округлый знак <code>o</code>. Условное начало позволяет сравнить следующие три появления той же последовательности. <a href="#light/gap">Рассмотреть промежуток</a>.'],
 ['Вторая позиция','Четыре издания дают строчную <code>l</code>. Она обозначает графему EVA. Названия звука по этому сходству получить нельзя.'],
 ['Два чтения','У первого экземпляра ZL сохраняет <code>[d:j]</code>. В IT и V здесь <code>d</code>, у Столфи <code>j</code>. Остальные три позиции позволяют предсказать <code>d</code>, но неопределённость снимка остаётся.'],
 ['Первое r','В ряду есть и <a href="#sign/12">второе <code>r</code></a>. Семнадцать позиций могут включать одинаковые знаки.'],
 ['Перед x','В четырёх записях эта позиция выглядит как <code>v</code>. Ещё одна <code>v</code> входит в запись <a href="#sign/10">десятой группы</a> у ZL.'],
 ['Знак x','Во всех четырёх рядах за ним идёт <a href="#sign/7"><code>k</code></a>. В столбике f66r он стоит после последовательности <code>c @172;</code> по ZL. <a href="#sign/17">Сравнить</a>.'],
 ['Пара k и m','Перед каждым из четырёх спорных знаков в <a href="#sign/8">следующей позиции</a> стоит устойчивое <code>k</code>. Удобно сравнить начертания в одной и той же руке.'],
 ['Четыре m или три k','В IT только № 25 дан как <code>m</code>. В остальных трёх случаях IT даёт <code>k</code>. При прямом сравнении каждый из четырёх кадров ближе к местному <code>m</code>, чем к любому из трёх образцов <code>k</code> на этом листе.'],
 ['Дважды f, дважды p','Первые два ряда дают <code>f</code>, следующие два — <code>p</code>. Все четыре редакции сохраняют это различие. Если любой из этих четырёх знаков закрыть и восстановить по большинству остальных, ответ каждый раз будет неверным.'],
 ['Один знак или два','В ZL здесь <code>@169;v</code>. Группа занимает одно место между разделителями при двух обозначениях внутри. Другие три записи оставляют знак вопроса. Границы отдельных штрихов не задают однозначной единицы счёта.'],
 ['Контрольная форма t','Здесь записи совпадают. Во всех четырёх рядах классификатор пяти форм опознал <code>t</code>.'],
 ['Второе r','В EVA та же буква, что и на <a href="#sign/4">четвёртом месте</a>. Уникальный алфавит из 17 разных букв из этой строки не получается.'],
 ['Редкое начертание','У ZL на всех четырёх местах стоит <code>@170;</code>. Сходный знак есть и во внутреннем кольце. В других приведённых записях наружного повтора точная буква не выбрана.'],
 ['Широкая группа','В ZL здесь один код <code>@171;</code>. Если отвести ей два места в каждом из четырёх рядов, получится 72 деления на круг. <a href="#dial">Проверить шаг в 5°</a>.'],
 ['Перед слабой чертой','Четыре транслитерации дают <code>y</code>. Разногласия касаются следующей <a href="#sign/16">позиции</a>.'],
 ['Различие I и c','В ZL сначала стоит прописная <code>I</code>, затем три <code>c</code>. В IT все четыре прочитаны как <code>c</code>. В U и V первый экземпляр не разобран. Особенно слаб № 50. <a href="#light">Сопоставить лицо и оборот</a>.'],
 ['Конец ряда','В ZL на этом месте <code>@172;</code>. В IT на последнем обороте стоит <code>r</code> и после него ещё <code>n</code>. В остальных трёх рядах здесь у IT знак вопроса. Сходная пара знаков встречается в столбце на другом листе.']
];
function refs(plates,note){
 return `<section class="desk rule"><h3>Сравнить с другими местами</h3><div class="refs">${plates.map(([name,code])=>{
 const ext=name.startsWith('f66r');
 const v=ext?D.cols[+name.split('.')[1]-16]:D.frames[name];
 return `<figure class="sample">${crop(v,name+' '+code,1.22)}<figcaption><code>${esc(code)}</code> · ${name}</figcaption></figure>`;
 }).join('')}</div><p class="note">${note}</p></section>`;
}
function adjacent(col){
 if([7,8].includes(col))return refs([['f57v.5.5','m'],['f57v.5.14','k'],['f57v.2.51','k']],'Двоичный классификатор на обычных строках вне f57v различил все восемь k и m в повторе по ZL. Проверочное m внутреннего кольца он принял за k. Самостоятельно разрешить спор такой проверкой нельзя.');
 if([9,11].includes(col))return refs([['f57v.5.10','f'],['f57v.5.23','t']],'Классификатор, обученный на обычных строках, выбирал между k, m, f, p и t. Из шестнадцати знаков повтора с этими кодами он воспроизвёл одиннадцать. На месте 9 он дал p, f, p, p. Рабочая запись здесь следует редакциям.');
 if([13,14].includes(col))return refs([['f57v.5.8','@170;'],['f57v.5.18','@171;,ar']],'Кадры из внутреннего кольца. Запятая в записи ZL отмечает сомнительную границу перед ar. Близость отдельных начертаний сама по себе не устанавливает их чтения.');
 if([6,16,17].includes(col))return refs([['f66r.37','c'],['f66r.38','@172;'],['f66r.39','x']],`На ${src(192,'листе 66')} эти формы идут сверху вниз. В IT средняя записана как r. В кольце после конца ряда вновь идёт o. В другой полосе f57v.4 тоже есть <code>@172;</code>.`);
 return '';
}
function sign(pos){
 const target=D.cards[pos-1],col=target.c;
 const rows=D.cards.filter(z=>z.c===col);
 const pick=j=>1+mod(j-1,17)+(target.q-1)*17;
 const [title,line]=themes[col-1];
 main.innerHTML=`<section class="pair sign">${face('Метки указывают четыре появления одной позиции. Выберите другую, коснувшись нужного места на кольце.')}
 <div class="desk">
 <div class="spread"><div><div class="eyebrow">Место ${col} из 17 · f57v.3</div><h2>${title}</h2></div>
 <div class="arrows"><a class="button" aria-label="На место назад" href="#sign/${pick(col-1)}">←</a><a class="button" aria-label="На место вперёд" href="#sign/${pick(col+1)}">→</a></div></div>
 <div class="navigator" aria-label="Место в ряду">${range(17).map(j=>`<a href="#sign/${pick(j+1)}" ${col===j+1?'class="active" aria-current="true"':''}>${j+1}</a>`).join('')}</div>
 <div class="strip">${rows.map(z=>`<a class="card ${z.pos===pos?'focus':''}" data-pos="${z.pos}" href="#sign/${z.pos}" aria-label="Ряд ${z.q}, группа ${z.pos}, ${esc(z.code[0])}">
 <div class="topline"><span>Ряд ${z.q}</span><span>№ ${z.pos}</span></div>${crop(z.xy,'Группа '+z.pos,1)}
 <div class="letters">${z.code.map((t,i)=>`<span class="${z.code.some(g=>g!==t)?'chosen ':''}${t.length>3?'long':''}">${sources[i]}<code>${esc(t)}</code></span>`).join('')}</div></a>`).join('')}</div>
 <p>${line}</p>
 <div class="spread small"><a href="#rows/${pos}">Закрыть № ${pos} и угадать знак</a><a href="#about">Что означают коды</a></div>
 ${adjacent(col)}
 </div></section>`;
 const svg=by('circle');
 svg.innerHTML=D.cards.map(z=>{
  const active=z.pos===pos,sel=z.c===col,[x,y]=trig(z.mid,925);
  if(!sel)return `<path d="M${xy(z.mid,852)} L${xy(z.mid,835)}" stroke="#1b585a" stroke-width="6" opacity=".8"/>`;
  const [u,v]=trig(z.mid,747),clr=active?'#8b341a':'#005851';
  return `<g stroke="${clr}" stroke-width="9" fill="none"><circle cx="${x}" cy="${y}" r="70"/><path d="M${xy(z.mid,855)}L${xy(z.mid,808)}"/><circle cx="${u}" cy="${v}" r="58" fill="${clr}" stroke="#fff9ee" stroke-width="4"/></g><text x="${u}" y="${v+24}" text-anchor="middle" fill="white" font-size="68" font-weight="570">${z.q}</text>`;
 }).join('');
 svg.onclick=e=>{
  const r=svg.getBoundingClientRect(),x=431+(e.clientX-r.left)*2590/r.width,y=163+(e.clientY-r.top)*2590/r.height;
  const [cx,cy]=D.geom;
  if(Math.hypot(x-cx,y-cy)<150)return;
  const t=Math.atan2(x-cx,cy-y)*180/Math.PI;
  const z=D.cards.reduce((a,b)=>Math.abs(angle(t-a.mid))<Math.abs(angle(t-b.mid))?a:b);
  location.hash='sign/'+z.pos;
 };
}
let ed=0,mode='ZL',lag=17,layout=2,player=9;
function rows(pos){
 if(pos){ed=0;player=pos}
 main.innerHTML=`<div class="head"><div><div class="eyebrow">4 ряда · по 17 мест</div><h2>Все 68 групп</h2>
 <p>Читайте по строкам слева направо. По вертикали собраны четыре одинаковые позиции. Любой кадр открывает сравнение четырёх редакций.</p></div>
 <div class="controls"><label>Запись <select id="edition" ${pos?'disabled':''}>${sources.map((s,i)=>`<option value="${i}" ${ed===i?'selected':''}>${s}</option>`).join('')}</select></label>
 <a class="button" href="#rows${pos?'':'/'+player}">${pos?'Показать всё':'Скрыть один знак'}</a></div></div>
 <div id="game"></div><div class="lane">${range(17).map(j=>`<div class="line"><span>${j+1}</span>${D.cards.filter(z=>z.c===j+1).map(z=>{
  if(z.pos===pos)return `<button type="button" class="reveal" aria-label="Открыть скрытый знак"><span class="mask">?</span><code>№ ${pos}</code></button>`;
  const desc=`Группа ${z.pos}, ряд ${z.q}, место ${z.c}`;
  return `<a class="${!ed&&!pos?(z.answer==='mismatch'?'wrong':z.answer==='unclear'?'unknown':''):''}" aria-label="${desc}, ${esc(z.code[ed])}" title="${desc}" href="#${pos?'rows':'sign'}/${z.pos}">${crop(z.xy,desc,1)}<code>${esc(z.code[ed])}</code></a>`;
 }).join('')}</div>`).join('')}</div>
 <div class="desk" id="row-notes">${!ed?`<div class="legend"><span class="neg"><i style="background:var(--rose);border:1px solid #deb395"></i>Большинство ошиблось</span><span class="gray"><i></i>Место неясно</span></div>
 <p>По очереди закрываем по одному месту в ZL. Берём чтение, которое повторяется хотя бы дважды в остальных трёх рядах. В 62 случаях из 68 оно совпадает с записью, в пяти расходится, в одном сама запись двоякая. Эта проверка помогает восстановить форму. Звучание и смысл остаются неизвестными.</p>`:
 ed===1?'<p>У IT в конце ещё одна группа <code>n</code>, 69-я. Здесь первые 68 мест показаны без вставок. <a href="#period/IT">Сравнить все 69 по кругу</a>.</p>':'<p>Знаки вопроса обозначают неразобранные места. <a href="#about">О транслитерациях</a>.</p>'}</div>`;
 by('edition').onchange=e=>{ed=+e.target.value;rows(0);fit()};
 if(!pos)return;
 by('row-notes').hidden=true;
 const z=D.cards[pos-1];
 function game(done){
  const res=z.answer==='mismatch'?'Большинство ошиблось.':z.answer==='unclear'?'Сама запись двоякая.':'Большинство угадало.';
  by('game').innerHTML=`<div class="quiz rule">${done?`<div class="photo">${crop(z.xy,'Группа '+pos,1.3)}</div>`:''}<div class="quiz-text" role="status">
  <div class="eyebrow">№ ${pos} · ряд ${z.q} · место ${z.c}</div>
  <p>${done?`В ZL здесь <code>${esc(z.code[0])}</code>. По трём другим рядам получилось <code>${esc(z.guess)}</code>. ${res}`:
  'Посмотрите на остальные три кадра в этом столбце. Что повторяется дважды? Выберите любое другое место, чтобы закрыть его.'}</p>
  <div class="controls">${done?`<a class="button" href="#sign/${pos}">Сравнить записи</a>`:'<button type="button" class="solid reveal">Проверить</button>'}
  <label>Группа <select id="guess-pos">${D.cards.map(v=>`<option ${v.pos===pos?'selected':''}>${v.pos}</option>`).join('')}</select></label>
  <a class="button" href="#rows/${mod(pos+24,68)+1}">Другая группа</a></div></div></div>`;
  by('guess-pos').onchange=e=>location.hash='rows/'+entry(e.target.value,68,1);
  if(!done)main.querySelectorAll('.reveal').forEach(el=>el.onclick=()=>{
   const q=$('.line .reveal');
   q.outerHTML=`<a href="#sign/${pos}" class="${z.answer==='mismatch'?'wrong':''}">${crop(z.xy,'Группа '+pos,1)}<code>${esc(z.code[0])}</code></a>`;
   game(true);fit();
  });
 }
 game(false);
}
const groups=s=>D.period.filter(v=>v.source===s);
const best=s=>groups(s).reduce((a,b)=>+a.equal>+b.equal?a:b);
const edits=['ZL','IT','U','V','GC','RF'];
const clear=x=>!/[?,\[\]*]/.test(x);
function period(request){
 if(edits.includes(request)||request==='photo'){mode=request;lag=17}
 const photoMode=mode==='photo';
 const nums=photoMode?D.sim:groups(mode).map(v=>+v.equal);
 const n=nums.length,top=Math.max(...nums),win=1+nums.indexOf(top);
 lag=Math.min(lag,n);
 const val=v=>photoMode?fmt(v,3):v;
 main.innerHTML=`<div class="head"><div><div class="eyebrow">Совпадения по кругу</div><h2>Найти период</h2>
 <p>Сместите копию ряда на несколько мест. Группа, вышедшая за конец, снова появляется в начале. У какого сдвига больше всего совпадений?</p></div>
 <label>Источник <select id="source">${[...edits,'photo'].map(s=>`<option value="${s}" ${s===mode?'selected':''}>${s==='photo'?'Фотография':s}</option>`).join('')}</select></label></div>
 <div class="chart" style="--n:${n}" aria-label="Результат по сдвигам">${nums.map((v,i)=>`<button class="bar ${v===top?'best':''}" data-lag="${i+1}" aria-label="Сдвиг ${i+1}, ${val(v)}" title="Сдвиг ${i+1} · ${val(v)}"><i style="--u:${84*v/top}%"></i><span>${i+1}</span></button>`).join('')}</div>
 <div class="books rule"><div><h3>Сдвиг на <span id="snum"></span></h3>
 <div class="rail"><button id="back" aria-label="Уменьшить сдвиг">−</button><input id="lag" aria-label="Сдвиг в группах" type="range" min="1" max="${n}" value="${lag}"><button id="plus" aria-label="Увеличить сдвиг">+</button></div>
 <div id="stats" role="status"></div><button id="jump" class="solid">Перейти к максимуму</button>
 <div id="ticks"></div></div>
 <div class="desk"><h3>Во всех шести записях сильнее всего 17</h3>
 <table><thead><tr><th>Источник</th><th>Знаков*</th><th>Лучший сдвиг</th><th>Совпали</th></tr></thead><tbody>
 ${edits.map(s=>{const z=best(s);return `<tr class="${s===mode?'here':''}"><td><a href="#period/${s}">${s}</a></td><td>${z.n}</td><td>${z.shift}</td><td>${z.equal} / ${z.clear}</td></tr>`}).join('')}</tbody></table>
 <p class="note">* Считаем группы с сохранением границ каждой записи. Группы с вопросом или альтернативой не участвуют в сравнении. Знаменатель — число сравнимых пар. Ищем наибольшее число точных совпадений. При сдвиге на полкруга каждая пара учтена в обе стороны. Записи отчасти зависимы.</p>
 <p>По <a href="#period/photo">фотографии</a> лучше всего совпадают противоположные места, сдвинутые на 34. Второй по силе сдвиг — 17. Многие различия в начертании сохраняются. <a href="#sign/9">Пример с f и p</a>.</p>
 <p class="note">Для изображения взяты отмеченные вручную границы 68 групп. В каждом окне сравниваем распределение контрастных штрихов по сетке 8 × 12. Мера — средний косинус угла между векторами корней из долей тёмных точек. Автоматическая нарезка нестабильна. Из 60 вариантов только в трёх получилось ровно 68 групп.</p>
 </div></div>`;
 function show(l){
  lag=Math.min(n,Math.max(1,l));
  by('snum').textContent=lag;by('lag').value=lag;
  by('back').disabled=lag===1;by('plus').disabled=lag===n;
  main.querySelectorAll('.bar').forEach(b=>{b.classList.toggle('selected',+b.dataset.lag===lag);b.setAttribute('aria-pressed',+b.dataset.lag===lag)});
  const z=photoMode?null:groups(mode)[lag-1];
  by('stats').innerHTML=stats(photoMode?[[val(nums[lag-1]),'сходство'],[68,'сравнений'],[win,'лучший сдвиг']]:[[z.equal,'совпало'],[z.clear,'сравнимых пар'],[win,'лучший сдвиг']]);
  let t=D.texts[mode];
  by('ticks').innerHTML=t?`<div class="trace">${t.map((a,i)=>{
   const j=(i+lag)%t.length,b=t[j],s=`${i+1} ↔ ${j+1} · ${a} / ${b}`;
   return `<a class="${!clear(a)||!clear(b)?'blank':a===b?'yes':'no'}" aria-label="${esc(s)}" title="${esc(s)}" href="${i===68?'#light/gap':'#sign/'+(i+1)}"></a>`;
  }).join('')}</div><div class="legend"><span><i></i>Совпали</span><span class="neg"><i></i>Разные</span><span class="gray"><i></i>Неясно</span></div>`:'';
 }
 by('source').onchange=e=>{mode=e.target.value;history.replaceState(null,'','#period/'+mode);period();fit()};
 main.querySelectorAll('.bar').forEach(b=>b.onclick=()=>show(+b.dataset.lag));
 by('lag').oninput=e=>show(+e.target.value);
 by('back').onclick=()=>show(lag-1);by('plus').onclick=()=>show(lag+1);by('jump').onclick=()=>show(win);
 show(lag);
}
function rays(g,move){
 const out=[],extra=+g.position,step=360/+g.N;
 for(const z of D.cards){
  for(let jj=0;jj<1+(z.c===extra);jj++){
   const tick=out.length+1,th=mod(+g.phase+move+(tick-1)*step,360);
   const width=mod(z.right-z.left,360);
   const delta=angle(th-z.mid),error=Math.max(0,Math.abs(delta)-width/2);
   out.push({z,th,delta,tick,error,ok:error<.000003});
  }
 }
 return out;
}
function bestHits(g){
 const a=rays(g,0);
 const left=a.map(z=>angle(z.z.left-z.th));
 const right=a.map((z,i)=>left[i]+mod(z.z.right-z.z.left,360));
 const list=left.map(x=>{
  const ends=right.filter((y,i)=>left[i]<=x+1e-6&&x<=y+1e-6);
  return [ends.length,(x+Math.min(...ends))/2];
 });
 list.sort((a,b)=>b[0]-a[0]||Math.abs(a[1])-Math.abs(b[1]));
 return list[0];
}
function dial(){
 const g=D.grids[layout],pos=+g.position,N=+g.N;
 let move=0;
 main.innerHTML=`<section class="pair">${face('Бирюзовая черта под группой показывает её ширину. Снаружи отмечены деления. Линии от них ведут к назначенным группам.',true)}
 <div class="desk">
 <div><div class="eyebrow">Проверка по фотографии</div><h2>Была ли здесь шкала?</h2>
 <p class="intro">Равномерно расставим деления. Каждому по порядку сопоставим группу. Удастся ли повернуть шкалу так, чтобы все деления попали на свои знаки?</p></div>
 <label class="row">Разметка <select id="grid-choice">${D.grids.map((g,i)=>`<option value="${i}" ${i===layout?'selected':''}>${+g.position?`72 · место ${g.position} дважды`:'68 · поровну'}</option>`).join('')}</select></label>
 <div><div class="spread small"><label for="phase">Поворот от лучшего по ошибке</label><strong id="degrees"></strong></div>
 <div class="rail"><button id="minus" aria-label="Минус одна десятая градуса">−</button><input id="phase" type="range" min="-12" max="12" value="0" step="0.001"><button id="plus" aria-label="Плюс одна десятая градуса">+</button></div>
 <div class="controls"><button id="minerr" class="solid">Меньше ошибка</button><button id="maxhits">Больше попаданий</button><label class="small"><input type="checkbox" id="lines" checked> Связи</label></div></div>
 <div id="stat" role="status"></div>
 <div class="legend"><span><i></i>На знаке</span><span class="neg"><i></i>Мимо</span></div>
 <div class="tile"><p>Лучший результат за полный оборот — <strong>${g.exact} из ${N}</strong> попаданий. При самом малом возможном разбросе крайний промах составляет <strong>${fmt(g.minimax)}°</strong>. Это разные способы выбрать поворот.</p></div>
 <p class="note">Шаг ${fmt(360/N,N===68?3:0)}°. ${pos?`Каждое из четырёх повторений <a href="#sign/${pos}">позиции ${pos}</a> получает два деления внутри общей ширины.`:'У каждой из 68 групп одно деление.'} Центр и поправка на небольшую овальность получены по соседним окружностям. Углы от верхнего направления по часовой стрелке. Ползунок показывает область ±12° вокруг решения.</p>
 </div></section>
 <div class="below"><section class="desk">
 <h3>Десять шагов не помещаются</h3>
 <div class="duo">${[49,59].map(j=>{const z=D.cards[j-1];return photo(z.xy,'Группа '+j,`<a href="#sign/${j}">№ ${j}</a> · ${fmt(z.left)}–${fmt(z.right)}°`,1.9)}).join('')}</div>
 <p>Пусть каждой группе досталось хотя бы одно отдельное деление в её границах. Тогда от № 49 до № 59 нужно пройти не менее десяти шагов. При шаге 5° это как минимум 50°. Между крайними границами на фото всего 249,54° − 206,21° = 43,33°.</p>
 <p>Не хватает 6,67°. Даже если передвинуть каждую границу наружу ещё на градус, останется разрыв. И положение четырёх дополнительных делений можно выбирать как угодно.</p>
 </section><section class="desk"><h3>Что исключает этот расчёт</h3>
 <p>Мы проверяем буквальное равномерное нанесение 72 делений при выбранной разметке на 68 групп. Рисунок с приблизительными интервалами, другой счёт знаков или саму идею 18 мест в четверти круга это не исключает.</p>
 <p>Проверены все 17 вариантов с одной удвоенной группой на ряд, варианты с пустым делением и свободным размещением четырёх добавочных мест. Для каждого варианта вычислено лучшее положение шкалы без округления поворота.</p>
 <p class="note">Отправная точка — <a href="https://ciphermysteries.com/2010/07/01/astrolabes-nocturnals-and-voynich-manuscript-page-f57v">предложение Ника Пеллинга</a> и его <a href="https://ciphermysteries.com/2017/08/31/voynich-f57v">разбор 2017 года</a>. Строгое условие попадания во все группы — критерий этого опыта.</p>
 </section></div>`;
 function show(x){
  move=Math.max(-12,Math.min(x,12));by('phase').value=move;
  const r=rays(g,move),count=r.filter(v=>v.ok).length,worst=r.reduce((a,b)=>a.error>b.error?a:b);
  by('degrees').textContent=(move>0?'+':'')+fmt(move,3)+'°';
  by('stat').innerHTML=stats([[count+' / '+N,'на своих местах'],[fmt(worst.error)+'°','самый большой промах'],[fmt(r[0].th)+'°','первое деление']])+`<p class="small">Наибольший промах у <a href="#sign/${worst.z.pos}">группы ${worst.z.pos}</a>. К ней назначено деление № ${worst.tick}.</p>`;
  by('circle').innerHTML=D.cards.map(z=>`<path d="M${xy(z.left,853)} Q${xy(z.mid,855)} ${xy(z.right,853)}" fill="none" stroke="#006259" stroke-width="14"/>`).join('')+r.map(({z,th,ok,tick,delta})=>{
   const clr=ok?'#00594b':'#9e3912';
   return `<g stroke="${clr}" fill="none"><path stroke-width="${tick===1?15:9}" d="M${xy(th,984)} L${xy(th,tick===1?1085:1040)}"/>${by('lines').checked?`<path d="M${xy(th,984)} L${xy(z.mid,861)}" stroke-width="4" opacity=".66"/>`:''}</g>`;
  }).join('');
 }
 by('grid-choice').onchange=e=>{layout=+e.target.value;dial();fit()};
 by('phase').oninput=e=>show(+e.target.value);
 by('minus').onclick=()=>show(move-.1);
 by('plus').onclick=()=>show(move+.1);
 by('maxhits').onclick=()=>show(bestHits(g)[1]);
 by('minerr').onclick=()=>show(0);by('lines').onchange=()=>show(move);show(0);
}
const old=['f57v/#0.314/0.251/0.126/0.090','f57v/#0.415/0.597/0.126/0.090','f57v/#0.829/0.891/0.17/0.104','f57r/#0.630/0.605/0.137/0.090'];
const early=(i,label)=>`<a href="https://www.jasondavies.com/voynich/${old[i]}">${label} ↗</a>`;
function light(request){
 const gap=request==='gap';
 const v=gap?[187,967,946,-303.7,210]:[187,1250,2240,-210.25,168];
 const r=gap?[186,2096.1,967.88,-303.7,210]:[186,1775.3,2241.47,-210.25,168];
 main.innerHTML=`<div class="head"><div><div class="eyebrow">f57v и f57r · совмещение</div>
 <h2>${gap?'Промежуток перед первым o':'Бледная дуга на зелёном'}</h2></div>
 <div class="controls"><a class="button ${!gap?'active':''}" href="#light">Дуга № 50</a><a class="button ${gap?'active':''}" href="#light/gap">Перед началом</a></div></div>
 <section class="pair"><div class="desk">
 <div class="overlay" id="twin" style="--mix:0">${crop(v,'Оборот листа',1.45)}${crop(r,'Лицевая сторона в зеркале',1.45,true)}</div>
 <div><div class="spread"><button id="verso">Оборот</button><output for="mix" id="ratio" class="small"></output><button id="recto">Лицо в зеркале</button></div>
 <input type="range" min="0" max="100" step="1" value="0" id="mix" aria-label="Доля лицевой стороны"></div>
 <p class="small">Передвиньте ползунок. Это наложение двух обычных снимков. Для совмещения взяты соседние участки вне центрального квадрата 104 × 104 пикселя. Местное несовпадение на несколько пикселей возможно.</p>
 <div class="controls small">${src(187,'Оборот 2014')} ${src(186,'Лицо 2014')} ${early(gap?0:1,'Оборот 2004')} ${gap?'':early(3,'Лицо 2004')}</div>
 </div><div class="desk">
 <div class="duo">${photo(v,'Оборот листа','Оборот · f57v',1.36)}${photo(r,'Лицо в зеркале','Лицо · f57r в зеркале',1.36,true)}</div>
 ${gap?`<p>Перед первым <code>o</code> в кольце самый широкий просвет. В нём видна тонкая радиальная черта. В соответствующем месте на лице листа мало контраста. Объяснить эту черту простым просвечиванием пока не получается.</p>
 <div class="tile"><p>Промежуток имеет ширину 8,41°. Следующий по ширине — 3,61°. Это удобное место для <a href="#sign/1">начала записи</a>. Что именно перед нами, разделитель, часть знака или другой след, не установлено.</p></div>`:
 `<p>В третьем ряду <a href="#sign/50">на месте 16</a> виден слабый изгиб. В ZL и IT здесь <code>c</code>. На противоположной стороне проходит контур листа растения. По месту он подходит к нижнему изгибу дуги лучше, чем к её началу.</p>
 <div class="tile"><p>Если оценить просвечивание по соседним пикселям, получаем перепад яркости около 0,76 на шкале до 255. Наблюдается 15,15. Простой линейный перенос объясняет мало. Сходство с краем рисунка оставляет возможность частичного просвечивания.</p></div>`}
 <p class="note">Снимки не дают отделить влияние материала, его толщины, пигмента, цвета и освещения. Измерение показывает, где стоит проверить лист другими методами. <a href="#about">Методы и данные</a>.</p>
 </div></section>
 <div class="below"><div class="desk">${photo(gap?[187,958,946,-303.7,670]:[187,1250,2240,-210.25,510],'Более широкий фрагмент кольца','Оборот · тот же участок с соседними группами',gap?1.39:1.75)}</div>
 <article class="desk">${gap?`<h3>Где начинается соседняя строка</h3><p>Ближе к центру перед <code>daiin</code> видна похожая, чуть наклонённая черта. Одной сквозной прямой для двух колец не получается. Находящаяся снаружи надпись <code>dairal</code> пока остаётся без перевода.</p><a href="#period">Проверить повтор без выбора начала</a>`:
 `<h3>Что меняется при другом чтении</h3><p>Смена одной слабой буквы затрагивает две пары при сдвиге на 17. Этого недостаточно, чтобы исчезло превосходство сдвига на 17 в записи ZL. А вот утверждение, что в этом месте четыре одинаковые буквы, уже требует отдельной проверки.</p><a href="#period">Сопоставить результаты</a>`}</article></div>`;
 const show=k=>{by('mix').value=k;by('ratio').textContent=k+' %';by('twin').style.setProperty('--mix',k/100)};
 by('mix').oninput=e=>show(+e.target.value);by('verso').onclick=()=>show(0);by('recto').onclick=()=>show(100);show(0);
}
function mark(){
 main.innerHTML=`<article class="mark"><div class="eyebrow">За пределами кругов</div>
 <h2>Похож ли знак в углу на 17?</h2>
 <div class="tri">${photo([187,2510,3360,0,370],'Отдельная помета на f57v',`${src(187,'f57v')} · нижний правый угол. ${early(2,'Снимок 2004')}`,1.34)}
 ${photo([106,2379,244,0,320],'Номер листа 17',`${src(106,'f17r')} · номер листа, справа вверху`,1.34)}
 ${photo([245,2540,3494,0,334],'Номер тетради 17',`${src(245,'f96v')} · номер тетради, справа внизу`,1.34)}</div>
 <div class="below"><section class="desk"><h3>Три разных задачи</h3>
 <p>Порядковое число тетради и номер листа относятся к двум разным системам счёта. На f57v есть ещё и группа штрихов в углу. Её пытались прочесть как 17, как <code>ij</code> или как букву. Совпадение числа позиций в кольце с одним из чтений не подтверждает это чтение независимо.</p>
 <p><a href="https://voynichanalysis.wordpress.com/2012/04/06/about-the-mark-on-f57v/">Тома Соваже</a> приводит близкую форму заглавной G в другом кодексе. Аналогия важна, но установить руку или значение этого знака по ней нельзя.</p></section>
 <section class="desk"><h3>Где ожидать следующий номер</h3>
 <p>В сохранившейся книге f57 — начало восьмой тетради. Номер восьмой тетради стоит на f66v. Семнадцатой — на f96v. Угловой знак на f57v не занимает место ни одного из них. Надёжного основания добавить его к тексту кольца нет.</p>
 <p class="note"><a href="https://www.voynich.nu/q08/index.html">Восьмая тетрадь</a> · <a href="https://www.voynich.nu/writing.html">Обзор помет</a> · <a href="analysis/cycles408/index.html#numbers/f96v">Все 17 сохранившихся номеров тетрадей в полном архиве</a>.</p>
 </section></div></article>`;
}
let view='',lastPos=9;
function draw(){
 const [name,request]=location.hash.slice(1).split('/');
 if(name==='content'){main.focus();return}
 const known=[...document.querySelectorAll('nav a')].map(e=>e.dataset.view);
 const before=view;
 view=known.includes(name)?name:'sign';
 document.querySelectorAll('nav a').forEach(e=>{
  if(e.dataset.view===view){
   e.setAttribute('aria-current','page');
   const p=e.parentElement;if(e.offsetLeft+e.clientWidth>p.clientWidth+p.scrollLeft||e.offsetLeft<p.scrollLeft+20)p.scrollLeft=e.offsetLeft-p.clientWidth/2;
  }else e.removeAttribute('aria-current');
 });
 if(view==='sign'){lastPos=entry(request,68,9);sign(lastPos)}
 if(view==='rows')rows(entry(request,68,0));
 if(view==='period')period(request);
 if(view==='dial')dial();
 if(view==='light')light(request);
 if(view==='mark')mark();
 if(view==='about')main.replaceChildren(by('about').content.cloneNode(true));
 fit();if(before!==view||view==='rows')scrollTo(0,0);
}
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.shiftKey||e.metaKey||['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName)||view!=='sign')return;
 const inc={ArrowLeft:-1,ArrowRight:1,ArrowUp:-17,ArrowDown:17}[e.key];
 if(!inc)return;
 e.preventDefault();location.hash='sign/'+(mod(lastPos-1+inc,68)+1);
});
window.addEventListener('hashchange',draw);
window.addEventListener('beforeprint',fit);window.addEventListener('afterprint',fit);
draw();
