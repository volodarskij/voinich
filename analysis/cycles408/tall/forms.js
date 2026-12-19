/* Build-time data are fixed. Every query is a lookup on this device. */
function formLinks(name){
 const open=D.forms;
 const choices=open.words.filter(r=>r[0]===name),ovals=open.ov.filter(r=>r.id===name);
 return choices.map(([a,j,w])=>`<a href="#forms/words/${a}/${j}">Подстановки для <code>${esc(w)}</code> →</a>`)
  .concat(ovals.map(o=>`<a href="#forms/oval/${o.n}">Сравнить овал перед <code>l</code> · № ${o.n} →</a>`)).join(' ');
}
function forms(view='words',arg='',extra='',mode='',status=''){
 const f=D.forms,section=['oval','evidence'].includes(view)?view:'words';
 const link=(where,title)=>`<a class="button action" href="#forms/${where}" ${where.split('/')[0]===section?'aria-current="page"':''}>${title}</a>`;
 const title=`<div class="spread t-head"><h2>Как выбрать знак</h2><div class="row">${link('words/f71v.10/1','p и f')}${link('oval/122','Овал перед l')}${link('evidence','Проверка')}</div></div>`;
 const foot=`<p class="small t-foot"><a href="tall/README.md">Разбор и ограничения</a> · <a href="tall/word_rules.tsv">Таблица подстановок</a> · <a href="tall/repeat_ovals.tsv">Положения рамок</a> · <a href="tall/transfer.tsv">Сравнение пар</a> · <a href="https://ceur-ws.org/Vol-3313/keynote2.pdf#page=8">Гипотеза Дэвис, с. 8</a></p>`;
 const loop=(i,n)=>`<div class="row">${nextButton('←','back',i===0,'aria-label="Предыдущий пример"')}<span class="num">${num(i+1)} / ${num(n)}</span>${nextButton('→','forward',i+1>=n,'aria-label="Следующий пример"')}</div>`;
 const ovalPic=(o,close=false,b=false,masked=false)=>{
  const [x,y,a,d]=b?o.m:o.p;
  return crop([o.i,x,y,a,d*(close?3.5:9)],masked?'Овал перед l':'Овал перед l · '+o.id,close?1.26:2.44,close?'f-centre':'');
 };
 const lbl=(id,j=1)=>`<a href="#text/${id}/${j}" class="locus">${id}</a>`;
 const cap=c=>`<span class="eva">${esc(c||'∅')}</span>`;
 if(section==='words'){
   let i=f.words.findIndex(v=>v[0]===(arg||'f71v.10')&&(!extra||v[1]===+extra));
   if(i<0)i=f.words.findIndex(v=>v[0]==='f71v.10');
   const [id,j,w,...opts]=f.words[i],cur=R[byId.get(id)],box=cur[5][j-1]?.[2],file=D.pages[pageOf(cur)],photo=D.upright[id]?.[0]||D.fragments[id+'/'+j]||D.windows[id];
   let window=photo;
   if(!window&&box){
    const [x,y,a,b]=box;
    window=[file,(x+a)/2,(y+b)/2,0,Math.max(112,(a-x)*1.6,(b-y)*2.9)];
   }
   const display=k=>f.words[k][2]+'  ·  '+f.words[k][0]+'  /  '+f.words[k][1];
   const lit=text=>esc(text).replace(/c[pf]h|[pf]/g,x=>x.length===1?'<mark>'+x+'</mark>':x);
   const pair=[['t','k'],['k','t'],['ke','te'],['te','ke'],['∅','∅']];
   const names=['По петлям','По второй паре','По Дэвис','С перестановкой','Удалить'];
   const read=(k,a)=>Object.hasOwn(f.idx,k)?f.idx[k][a]:[];
   const sources=(k,a)=>{
    const rows=read(k,a);
    if(!rows.length)return '<span class="tiny">нет</span>';
    return `<details class="fw-hits"><summary>${num(rows.length)} <span class="tiny">мест</span></summary><div>${rows.map(([t,h,q])=>`<a class="locus" href="#text/${t}${h?'/'+h:''}" title="Группа ${q}">${t} / ${q}</a>`).join(' ')}</div></details>`;
   };
   const amounts=opts.map(s=>read(s,0).length);
   const button=(l,text,j=1)=>`<a href="#forms/words/${l}/${j}">${text}</a>`;
   const photoLinks=f.ov.filter(o=>o.id===id).map(o=>`<a href="#forms/oval/${o.n}">Овал № ${o.n} →</a>`).join(' ');
   root.innerHTML=title+`<p class="lead">Что получится, если раскрыть высокий знак? Ищем получившуюся группу целиком в двух транслитерациях. Подходящих вариантов может быть несколько.</p>
   <div class="spread t-select fw-select"><div class="row"><input id="fwQuery" type="search" aria-label="Отфильтровать список по адресу или EVA" placeholder="Например, fachys"><select aria-label="Группа с p или f" id="fwList"></select></div>${loop(i,f.words.length)}</div>
   <div class="duo fw-top"><div class="column">
    <figure>${window?crop(window,id+' · '+w,photo?2.45:2.73):'<p class="hint">Положение группы на снимке не установлено.</p>'}
     <figcaption class="spread"><span>${lbl(id,j)} · группа ${j}</span><span>${original(file)}</span></figcaption></figure>
    <div class="spread"><h3 class="eva" id="fwName">${lit(w)}</h3><div class="row small">${photoLinks}</div></div>
    <div class="fw-lines">${[[2,'ZL'],[3,'IT']].map(([q,t])=>`<p><b>${t}</b> <span class="eva">${esc(cur[q]||'—')}</span></p>`).join('')}</div>
    <div class="row small">${button('f1r.1','Первая группа книги')} ${button('f71v.10','Телец')} ${button('f71v.11','Соседняя подпись')} ${button('f67r2.31','Круг f67r2')}</div>
   </div>
   <div class="column">
    <div class="fw-matches" id="matches"><div class="fw-line"><b>Меняем</b><b>Получаем</b><b>ZL</b><b>IT</b></div>
    ${opts.map((k,r)=>`<div class="fw-line ${r===2?'fw-davis':''}"><span class="small"><strong>${names[r]}</strong><br><span class="eva">${['p','f'].map((g,b)=>w.replace(/c[pf]h/g,'').includes(g)?g+' → '+pair[r][b]:'').filter(Boolean).join(' · ')}</span></span>${cap(k)}${sources(k,0)}${sources(k,1)}</div>`).join('')}</div>
    <p class="hint">${id==='f71v.10'?`<code>okealar</code> есть только у ZL. У Такахаси на ${go('f70v1.16')} читается <code>okeal ar</code>, на <a href="#forms/oval/122">f72r2.5</a> — <code>okeolar</code>. При другой замене <code>okalar</code> встречается даже на ${go('f71v.12','том же рисунке')}.`:id==='f1r.1'?'Возраст и язык книги не следуют из этих подстановок. Ни одной из пяти форм нет среди целых ясных групп в обеих версиях.':`В ZL варианты с высоким знаком дали ${amounts.slice(0,4).filter(Boolean).length} из 4 возможных совпадений по форме. Совпадение не доказывает тождество значений.`}</p>
    <p class="small">Раскройте число, чтобы увидеть места в рукописи. Берём ${num(f.words.length)} вхождений по ZL. Вариант применяется ко всем отдельным <code>p</code> и <code>f</code> внутри группы. Сочетания <code>cph</code> и <code>cfh</code> остаются целыми. Неуверенный пробел разделяет группы. Неясная буква исключает группу из поиска.</p>
    <a class="small" href="#forms/evidence">Можно ли отличить подстановку от оформления строки? →</a>
   </div></div>`+foot;
   const goWord=q=>setHash('forms/words/'+f.words[q][0]+'/'+f.words[q][1],true,false);
   const list=$('#fwList');
   function fill(){
     const q=$('#fwQuery').value.trim().toLowerCase();
     const ids=Array.from(f.words.keys()).filter(qi=>!q||display(qi).toLowerCase().includes(q));
     list.innerHTML=ids.length?'<option value="" disabled>Открыть из списка</option>'+ids.map(k=>`<option value="${k}">${esc(display(k))}</option>`).join(''):'<option value="">Не найдено</option>';
     list.disabled=!ids.length;
     list.value=q?'':String(i);
     return ids;
   }
   fill();$('#fwQuery').oninput=fill;
   $('#fwQuery').onkeydown=e=>{if(e.key==='Enter'){const t=fill();if(t.length)goWord(t[0])}};
   list.onchange=()=>{if(list.value!=='')goWord(+list.value)};
   clk('#back',()=>goWord(i-1));clk('#forward',()=>goWord(i+1));
   return;
 }
 if(section==='oval'){
   const filter={all:()=>true,different:o=>o.flag==='dispute',same:o=>o.flag==='agree',miss:o=>o.flag==='agree'&&(o.p[4]>40?'a':'o')!==o.z,after:o=>o.left==='e',multiple:o=>o.flag==='multiple',outside:o=>o.flag==='outside'};
   const labels=['Все 150 мест','11 расхождений','101 общий пример','6 ошибок на общих','Слева стоит e','Два варианта в ZL','Вне общей части'];
   const group=Object.hasOwn(filter,extra)?extra:'all';
   const items=f.ov.filter(filter[group]);
   const pos=Math.max(0,items.findIndex(o=>o.n===+(arg||122)));
   const o=items[pos],auto=mode==='auto',hidden=status==='hide',s=auto?o.m:o.p;
   const move=(n,part=group,test=mode,blind=status)=>setHash('forms/oval/'+n+'/'+part+'/'+(test==='auto'?'auto':'manual')+'/'+(blind==='hide'?'hide':'view'),true,false);
   const name=D.upright[o.id],d=s[4],c=d>40?'a':'o',level=o.flag==='agree'?(c===o.z?'Совпало с обеими версиями':'Разошлось с обеими версиями'):
        o.flag==='dispute'?(s[8]?'Форма ближе к '+c:'Оставляем оба чтения'):o.flag==='multiple'?'У ZL есть варианты':'Группа вне общей выборки';
   const note=o.n===122?'Обе версии зависят от того, как прочитать правую стенку овала. Единственный согласованный пример eal, № 31, сети тоже отнесли к o. Слово остаётся спорным.':
     o.n===50?'Сначала рамка попала на второй овал той же группы, № 17. Здесь показан исправленный центр. До исправления совпадений было 94 из 101.':
     o.n===31?'Нужный контроль для Близнецов. У обоих транскрибентов стоит a, сети чаще выбирают o. Их ответ в похожей позиции № 122 требует осторожности.':
     o.n===116?'У Такахаси здесь okoly. Гроув и Столфи дают okaly. На этом же листе пример № 90 показывает ошибку моделей в пользу o.':
     o.n===82?'Столфи и Гроув также читают alols. Судить о второй букве последней группы по этому измерению нельзя.':
     o.n===90?'Контрпример с того же листа, что № 116. Обе версии дают a. Уверенный ответ моделей o не совпал с общим чтением.':
     o.n===67?'При первой разметке окно захватило пергамен над строкой. Положение исправлено по фотографии. Сам знак занимает менее 20 пикселей.':
     'Одна рука может писать один знак несколькими способами. Даже единогласный ответ моделей на всех рамках иногда расходится с чтением обоих транскрибентов.';
   const char=x=>x==='?'?'неясно':x;
   const itemLabel=oo=>'№ '+oo.n+(hidden?'':'  ·  '+oo.id+'  /  '+oo.j);
   const other=(n,text)=>`<a href="#forms/oval/${n}">${text}</a>`;
   const small=(v)=>`<a href="#forms/oval/${v.n}" class="fo-ref">${ovalPic(v)}<span>№ ${v.n} · ${v.id}</span><b>${v.code}</b></a>`;
   const str=w=>esc(w.slice(0,o.ix))+'<mark>'+esc(w[o.ix])+'</mark>'+esc(w.slice(o.ix+1));
   const examples=[31,122,52,112,82,116,90].filter(n=>n!==o.n).slice(0,6);
   root.innerHTML=title+`<p class="lead">Один овал меняет чтение слова. Посмотрите на его правый край в увеличении и сравните с соседними буквами.</p>
   <div class="spread t-select fo-bar"><div class="row"><select id="foSet" aria-label="Какие овалы сравнивать">${choices(labels,group,Object.keys(filter))}</select>
   <select id="foId" aria-label="Выберите пример">${choices(items.map(itemLabel),o.n,items.map(x=>x.n))}</select></div>
   <div class="row">${nextButton(hidden?'Показать чтения':'Скрыть чтения','foHide')}${loop(pos,items.length)}</div></div>
   <div class="fo-work">
    <div class="column">
      <div class="fo-photos">${ovalPic(o,false,auto,hidden)}${ovalPic(o,true,auto,hidden)}</div>
      <div class="spread small"><span>№ ${o.n}${hidden?'':' · '+lbl(o.id,o.j)+' · '+original(o.i)}</span><div class="row">${bar('foFrame',[['manual','По фотографии'],['auto','По штрихам']],auto?'auto':'manual')}</div></div>
      <figure>${crop(name[0],'Подпись со звездой',2.52)}<figcaption>Вся подпись · выделенная рамка на увеличении отмечает одну позицию.</figcaption></figure>
    </div>
    <div class="paper column">
    ${hidden?`<h3>Какой знак перед l?</h3><p>Оцените замкнутость контура и наклон последней черты. Отметьте про себя <code>a</code>, <code>o</code> или оба варианта, затем откройте разбор.</p>
    <p class="hint">Эти 150 мест перемешаны. Режим скрывает адрес, обозначение знака и результаты измерений.</p>
    ${nextButton('Открыть разбор','foReveal')}`:`
     <div class="spread"><div><div class="cap">Знак в группе ${o.j} по ZL</div><h3 id="ovalName" class="eva">${str(o.code)}</h3></div> <div class="eva">ZL <b>${o.z==='?'?'[a/o]':char(o.z)}</b> · IT <b>${char(o.t)}</b></div></div>
     <h4>${level}</h4>
     <div class="fo-gauge"><div class="spread"><span><b>a</b> · ${d}</span><span class="tiny">81 рамка</span><span>${81-d} · <b>o</b></span></div><div><i style="width:${(100*d/81).toFixed(2)}%"></i></div></div>
     <p class="small">Центр, размер и наклон изменены в небольших пределах. Один и тот же снимок измерен 81 способом. Доли не показывают вероятность чтения.</p>
     <p class="hint">${note}</p>
     <div class="fo-data"><span>Пять свёрточных сетей</span><b>${s[7].split('').join(' ')}</b><span>Линейная модель</span><b>${s[5]}</b><span>21 похожий знак</span><b>${s[6]}</b></div>
     <p class="small">В каждом ряду — вывод по большинству рамок. Полоса выше использует среднюю оценку пяти сетей отдельно на каждой рамке. <a href="#text/${o.id}/${o.j}">Перейти к обеим строкам →</a></p>`}
    </div>
   </div>
   ${hidden?'':`<div class="section-head"><h3>Сравните почерк</h3><div class="row small">${other(50,'Исправление № 50')}<a href="#forms/words/f71v.10/1">Подстановки для opalar</a></div></div>
   <div class="fo-strip">${examples.map(n=>small(f.ov[n-1])).join('')}</div>
   <div class="duo"><p class="small">Сети обучены на 24 694 образцах вне почерка № 4, к которому отнесены зодиакальные подписи. Среди 101 общего примера они совпали с чтением в 64 из 69 случаев <code>a</code> и в 31 из 32 случаев <code>o</code>. Согласованные формы могут быть проще спорных.</p>
   <p class="small">Чтение спорного места выделено, когда все пять сетей и обе простые модели совпали, а полоса даёт не менее 73 ответов из 81 в одну сторону. При основном выборе рамки это произошло в двух местах из одиннадцати. См. ${other(82,'№ 82')} и ${other(116,'№ 116')}.</p></div>`}`+foot;
   change('#foSet',()=>{const x=$('#foSet').value;move(f.ov.filter(filter[x])[0].n,x)});
   change('#foId',()=>move(+$('#foId').value));
   switchBar('foFrame',v=>move(o.n,group,v));
   clk('#back',()=>move(items[pos-1].n));clk('#forward',()=>move(items[pos+1].n));
   const reveal=()=>move(o.n,group,mode,hidden?'view':'hide');
   clk('#foHide',reveal);clk('#foReveal',reveal);
   return;
 }
 const zn=[['p','ypcheedy',2,497,218],['t','chetar',4,895,219],['f','fchdy',3,676,205],['k','lkchy',8,1625,235]];
 const graph=([name,a,b])=>`<div class="fg-row"><b>${name}</b><div class="fg-bar"><i style="width:${a}%" title="ZL"></i><i style="width:${b}%" title="IT"></i></div><b>${a.toFixed(1).replace('.',',')}%</b><b>${b.toFixed(1).replace('.',',')}%</b></div>`;
 root.innerHTML=title+`<p class="lead">Все четыре знака есть в одной строке на ${go('f113r.1')}. У <code>p</code> и <code>t</code> две петли наверху. У <code>f</code> и <code>k</code> одна. Можно ли восстановить один знак по другому?</p>
 <div class="fg-layout">
 <div class="column">
   <div class="fg-grid">${zn.map(([c,w,j,x,y])=>`<figure>${crop([270,x,y,0,144],'Высокий знак '+c,1.26)}<figcaption class="spread"><b>${c}</b><a href="#text/f113r.1/${j}" class="eva">${w}</a></figcaption></figure>`).join('')}</div>
   <div class="hint"><b>Откуда видна петля</b><p>Дайте для сравнения две группы, в одной скрыто <code>p</code>, в другой <code>f</code>. Слева от пропуска в одной стоит только <code>o</code>. Если отдать ей <code>p</code>, у ZL получится 410 верных расстановок из 556. При таком же сравнении у Такахаси — 433 из 615.</p></div>
 </div>
 <div class="column paper"><h3>Если закрыть высокий знак</h3>
 <p>По обычным строкам из других тетрадей учимся различать <code>t</code> и <code>k</code>. Для двух групп на одной странице отдаём <code>p</code> той, где вероятнее <code>t</code>. Берём первые строки абзацев, кроме первых групп.</p>
 <div class="fg-row tiny"><b>Что видно</b><span></span><b>ZL</b><b>IT</b></div>
 ${[['Оба края',59.9,58.0],['Слева',61.4,61.1],['Справа',50.0,50.6],['При равенстве слева',49.5,47.5]].map(graph).join('')}
 <p class="tiny">Верно расставленные пары · черта на 50% · равенство даёт пол-очка. В первых трёх сравнениях 1 414 пар у ZL и 1 541 у IT. В последнем осталось 217 и 262. Одна группа может входить в разные пары.</p>
 <p>Весь эффект можно получить, если судить только по левой части группы. Проверка на подписях и кругах дала 55,6% у ZL и 57,3% у IT. При случайном распределении знаков по тем же страницам такой результат или выше встречается в 12,1% и 14,1% опытов.</p>
 <p class="finding">Даже когда петля зависит только от начала группы и под ней нет скрытой буквы, правило 81 раз из 96 даёт ложный ключ. При настоящей замене сработало 192 раза из 192. <a href="tall/artificial.tsv">Таблица испытаний</a>.</p></div>
 </div>
 <div class="section-head"><h3>Можно ли раскрыть p как ke, а f как te?</h3> <a href="#forms/words/f71v.10/1">Разобрать opalar →</a></div>
 <div class="duo"><p>Сопоставим вторую группу верхней строки абзаца со вторыми группами нижних строк того же абзаца, третью с третьими и так далее. В каждой позиции усредним нижние строки. Сравнение предполагает, что до сокращения частота форм наверху и внизу одна и та же.</p>
 <p>В 14 тетрадях у ZL наверху 498 <code>pch</code> или <code>fch</code>. На тех же местах ниже для <code>kech</code>, <code>tech</code>, <code>pch</code> и <code>fch</code> вместе получаем 34,4. У IT — 517 против 39,0. Одного сокращения при таком условии недостаточно. Писец мог специально выбирать первые строки абзацев.</p></div>`+foot;
}
