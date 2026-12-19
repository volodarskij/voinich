'use strict';
const D=JSON.parse(document.getElementById('data').textContent);
const $=q=>document.querySelector(q), $$=q=>Array.from(document.querySelectorAll(q));
const root=$('#area'), records=D.records, ids=Object.keys(records), pages=Object.keys(D.panels);
const pg=id=>id.split('.')[0], keys=['signs','months'], kind=['Знак','Месяц'], only=ids.filter(a=>records[a].parts);
const txt=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const opts=(entries,val)=>entries.map(([key,label])=>`<option value="${txt(key)}" ${String(key)===String(val)?'selected':''}>${txt(label)}</option>`).join('');
const letters=val=>opts([...D.abc].map(x=>[x,x.toUpperCase()]),val);
const decks=d=>opts([1,2,3].map(x=>[x,'№ '+x]),d);
const nameFor=p=>D.panels[p][0]+' · '+D.panels[p][1], title=(p,i)=>D.panels[p][3+i];
const link=(id,text=id,css='id')=>`<a class="${css}" href="#label/${id}">${txt(text)}</a>`;
function picture(id,cls=''){
 const [key,x,y]=D.slot[id], [n,m,w,h]=D.size[key];
 const alt=D.panels[id]?'Рисунок '+nameFor(id):'Запись '+id;
 return `<span class="img s_${key} ${cls}" role="img" aria-label="${alt}" style="aspect-ratio:${w}/${h};background-position:${n===1?0:100*x/(n-1)}% ${m===1?0:100*y/(m-1)}%;background-size:${n*100}% ${m*100}%"></span>`;
}
const yale=p=>`<a target="_blank" rel="noopener" href="https://collections.library.yale.edu/iiif/2/${D.panels[p][2]}/full/full/0/default.jpg">Весь лист в Йеле ↗</a>`;
let setting='twelve',books=JSON.parse(JSON.stringify(D.books)), bookIndex=0, selected='f70v2.2';
let panel='',subset='',query='',lastView='',studyFrom='demo',customMessage='',lastUsed=0;
const table=(k,original=false)=>(original?D.books:books)[setting][keys[k]];
function decipher(id,k,base=false){
 const parts=records[id].parts;
 if(!parts)return null;
 const cells=parts.map((w,j)=>table(k,base)[j][w]);
 return {val:cells.map(t=>t[0]).join(''),cells,slots:cells.map(t=>t[1])};
}
function encode(k,val,slots){
 return slots.map((deck,j)=>Object.keys(table(k)[j]).find(s=>{let [c,d]=table(k)[j][s];return c===val[j]&&deck===d}));
}
const changed=(a,k)=>decipher(a,k).val!==decipher(a,k,true).val;
function checkAll(){
 const tests=keys.map((key,k)=>{
  const book=table(k);let combos=new Set();
  for(let bank of book){
   if(Object.keys(bank).length!==69||new Set(Object.values(bank).map(([v,d])=>v+d)).size!==69)throw Error('Повтор клетки');
  }
  for(const a in book[0])for(const b in book[1])combos.add(a+b);
  if(combos.size!==4761)throw Error('Неоднозначный разбор');
  let hits=0,edits=0;
  for(let id of only){
   const {val,slots}=decipher(id,k);
   if(encode(k,val,slots).join('')!==records[id].parts.join(''))throw Error('Ошибка обратной проверки '+id);
   if(changed(id,k))edits++;
  }
  const picked=Object.values(D.choices[setting]);
  for(let id of picked)if(decipher(id,k).val===title(pg(id),k).toLowerCase().slice(0,2))hits++;
  return {edits,hits,n:picked.length};
 });
 return tests;
}
function target(id,k){
 const name=title(pg(id),k), value=decipher(id,k);
 if(!value)return '';
 const {val,cells,slots}=value;
 const ok=val===name.toLowerCase().slice(0,2), back=encode(k,val,slots);
 const deckText=cells.map(([x,y])=>x.toUpperCase()+y).join(' + ');
 return `<div class="answer ${k?'right':''}"><div class="cap">${kind[k]}</div>
 <div class="target"><b>${val.toUpperCase()}</b>${ok?name.slice(2):''}</div>
 ${ok?'':`<div class="small">Цель · ${name}</div>`}
 <div class="fine"><strong>${deckText}</strong><br>${txt(back.join(' + '))}</div></div>`;
}
function segment(parts){return `<div class="seg"><span class="first">${txt(parts[0])}</span><em>│</em><span class="end">${txt(parts[1])}</span></div>`}
function preview(id){
 const p=pg(id);
 return `<figure>${picture(id)}<figcaption class="spread small">${link(id)}<a href="#panel/${p}">${nameFor(p)} →</a></figcaption></figure>`;
}
function sheet(id,full=false){
 const a=records[id],p=pg(id), tip=(!a.parts?'Расхождение':a.one?'Одна группа':'Несколько групп');
 let status=`<span class="marker ${a.parts?'':'no'}">${tip}</span>`;
 let headline=full?`<div class="sub">${picture(p,'icon')}<div><b>${D.panels[p][0]}</b><div class="small">${D.panels[p][1]}</div></div></div>`:'';
 let labels=a.parts?`<div class="picks" aria-label="Две таблицы">${keys.map((_,k)=>`<span class="${changed(id,k)?'change':''}">${decipher(id,k).val.toUpperCase()}</span>`).join('')}</div>`:`<span class="fine no">Без ключа</span>`;
 return `<a href="#label/${id}" class="card" data-id="${id}">${picture(id)}${headline}
 <div class="spread"><span class="id">${id}</span>${labels}</div>
 <div class="eva">${txt(a.z)}${a.i!==a.z?`<br><span class="no">${txt(a.i)}</span>`:''}</div>
 ${full?'':'<div>'+status+'</div>'}</a>`;
}
function countInfo(){
 const stats=checkAll();
 return `<div class="row"><span class="chip">Знаки · ${stats[0].hits} / ${stats[0].n}</span><span class="chip b">Месяцы · ${stats[1].hits} / ${stats[1].n}</span></div>`;
}
function toggle(){
 return `<div class="row tight" id="toggle">${['twelve','ten'].map((m,j)=>`<button data-mode="${m}" type="button" aria-pressed="${setting===m}">${j?'10 рисунков':'12 рисунков'}</button>`).join('')}</div>`;
}
function plugToggle(){
 $$('#toggle button').forEach(el=>el.onclick=()=>{
  if(setting!==el.dataset.mode){setting=el.dataset.mode;customMessage='';draw(false)}
 });
}
function changes(){
 const n=only.filter(id=>changed(id,0)||changed(id,1)).length;
 return n?`<div class="note sand spread"><span>В ваших таблицах изменилось чтение ${n} из 199 подписей.</span>
 <div class="row"><a href="#edited">Показать изменения</a><button type="button" id="reset">Сбросить</button></div></div>`:'';
}
function demo(){
 const focus='f70v2.2';
 const picked=Object.values(D.choices[setting]);
 const modified=changed(focus,0)||changed(focus,1);
 root.innerHTML=`<div class="col"><h2>Одна подпись, два ответа</h2>
 <p class="lead">Что написано возле Рыб? Первые две буквы можно подобрать и к латинскому названию знака, и к названию месяца. Мы сами назначили буквы в обеих таблицах. Перевод этой подписи остаётся неизвестным.</p></div>
 ${changes()}
 <div class="panel showcase">${preview(focus)}
 <div class="col">${segment(records[focus].parts)}
 <div class="pair results">${target(focus,0)}${target(focus,1)}</div>
 <div class="small">${modified?'Показаны ваши изменения.':'Цветом выделены первые две буквы. Остальную часть названия мы дописали для наглядности.'}
 Цифра задаёт вариант записи буквы. <a href="#label/${focus}">Изменить ответ →</a></div>
 </div></div>
 <div class="spread"><h3>Сколько совпадений можно получить</h3>${toggle()}</div>
 <div class="spread">${countInfo()}<a href="#test/3">Проверить на скрытых рисунках →</a></div>
 <p class="small">${setting==='twelve'?'На каждом рисунке мы выбрали по одной подходящей подписи, зная оба списка названий. Эта свобода позволяет добиться 12 совпадений из 12 в обеих таблицах.':'Взяли первый рисунок каждого знака и первую целую подпись со свободными частями. Этим десяти подписям можно дать первые две буквы названий в любом порядке. Для каждой буквы хватит трёх вариантов.'} Таблицы можно менять, открыв любую из карточек. Счётчик учитывает только выбранные подписи.</p>
 <div class="grid" id="demo-grid">${picked.map(id=>sheet(id,true)).join('')}</div>
 <div class="note"><b>Где кончается доказательство</b><p>Оба варианта позволяют записать обратно все 199 согласованных подписей с точностью до пробелов. Для чтения понадобилось бы заранее определить места и буквы, а затем верно прочитать неизвестные примеры без новых назначений. <a href="#about">Как устроен опыт</a></p></div>`;
 plugToggle();
}
function browse(){
 root.innerHTML=`<div class="spread"><h2>Подписи у звёзд</h2>${toggle()}</div>
 <p class="lead">Поищите <a href="#label/f71v.7"><code>otaiin</code></a> или выберите рисунок. При разночтении сверху строка ZL, ниже — IT. Буквы в цветных ячейках получены из двух пробных таблиц.</p>
 ${changes()}<div class="filter"><select id="panel" aria-label="Рисунок">${opts([['','Все 12 рисунков'],...pages.map(p=>[p,p+' · '+nameFor(p)])],panel)}</select>
 <select id="subset" aria-label="Показывать">${opts([['','Все подписи'],['agreed','Совпадают после слияния'],['one','Совпадают без слияния'],['dispute','Разночтения'],['gresh','Есть разбор у Грешко'],['changed','Мои изменения']],subset)}</select>
 <input id="query" type="search" aria-label="EVA или адрес" placeholder="Например, otaiin или f72v3.9" value="${txt(query)}"><button id="clear" type="button">Сбросить фильтры</button></div>
 <div id="status" role="status" class="spread"></div><div class="grid long" id="results"></div>`;
 const show=()=>{
  const q=query.toLowerCase().trim();
  const found=ids.filter(id=>{
   const a=records[id];
   if(panel&&pg(id)!==panel)return false;
   if(q&&![id,a.z,a.i,a.parts?.join('')||''].some(x=>x.toLowerCase().includes(q)))return false;
   return !subset||({agreed:a.parts,one:a.one,dispute:!a.parts,gresh:a.literal.length,changed:a.parts&&(changed(id,0)||changed(id,1))})[subset];
  });
  $("#status").innerHTML=`<div class="sub">${panel?picture(panel,'icon'):''}<b>Найдено ${found.length} из 299</b></div>${panel?yale(panel):'<a class="small" href="#about">Как читать обозначения</a>'}`;
  $('#results').innerHTML=found.map(a=>sheet(a)).join('')||'<p>Совпадений нет.</p>';
 };
 $('#panel').onchange=e=>{panel=e.target.value;history.replaceState(null,'',panel?'#panel/'+panel:'#all');show()};
 $('#subset').onchange=e=>{subset=e.target.value;show()};
 $('#query').oninput=e=>{query=e.target.value;show()};
 $('#clear').onclick=()=>{query=subset=panel='';history.replaceState(null,'','#all');browse();plugReset()};
 show();plugToggle();
}
function tweak(id){
 const val=decipher(id,lastUsed).val;
 return `<form id="tweak" class="col rule"><div class="spread"><h3>Подставить свои буквы</h3><div class="row"><label>Таблица<select id="which">${opts([[0,'Знаки'],[1,'Месяцы']],lastUsed)}</select></label></div></div>
 <div class="row"><label>Первая<select id="first">${letters(val[0])}</select></label><label>Вторая<select id="second">${letters(val[1])}</select></label>
 <button class="go" type="submit">Поменять</button><a href="#book">Открыть таблицы</a></div>
 <p class="small">Каждая часть обменяется местами с той, что сейчас обозначает выбранную букву в том же варианте. Все 4 761 сочетание останутся различными. Счётчик покажет, какие ещё записи изменились.</p>
 <div class="small" role="status" id="feedback">${customMessage}</div></form>`;
}
function replaceOne(k,j,code,newLetter){
 const book=table(k)[j],old=book[code];
 const swap=Object.keys(book).find(w=>book[w][0]===newLetter&&book[w][1]===old[1]);
 if(!swap)throw Error('Указан неверный вариант');
 book[code]=book[swap];book[swap]=old;
}
function place(r){
 if(!r.literal.length)return '<p>По таблицам Грешко целиком получить эту строку из двух букв не удаётся.</p>';
 return `<p>В шести опубликованных таблицах Грешко есть такие варианты.</p>${r.literal.map(([a,b,answer,lt,rt])=>`<p><code>${a} + ${b} → ${answer.toUpperCase()}</code> <span class="fine">· ${lt} + ${rt}</span></p>`).join('')}`;
}
function label(id){
 selected=id;
 const a=records[id],p=pg(id),window=a.window;
 const isExample=D.choices[setting][p]===id;
 const hidden=setting==='ten'&&['f71r','f72r1'].includes(p);
 const seq=ids.indexOf(id);
 const about=`<div class="scroll"><table class="code-row"><tbody><tr><td>ZL</td><td>${txt(a.z)}</td></tr><tr><td>IT</td><td>${txt(a.i)}</td></tr></tbody></table></div>`;
 const back=studyFrom==='all'?'#back':studyFrom==='near'?'#near':studyFrom==='test'?'#test/'+lastTest:'#demo';
 root.innerHTML=`<div class="spread"><div class="sub">${picture(p,'icon')}<div><div class="cap">${id}</div><h2>${nameFor(p)}</h2></div></div>
 <div class="row"><a href="${back}">К списку</a>${link(ids[(seq+298)%299],'← Назад','button')}${link(ids[(seq+1)%299],'Вперёд →','button')}</div></div>
 <div class="panel showcase"><div class="col">${picture(id)}${about}
 <div class="small">${a.parts?(a.one?'Обе версии передают одинаковую цельную группу.':'Записи совпадают после удаления границ. В этом опыте пропуски между группами убраны.'):'В изданиях есть сомнительные места или различаются знаки.'}</div></div>
 <div class="col">
 ${a.parts?`<div class="spread">${toggle()}<span class="fine">${isExample?'Эту подпись выбрали для подгонки':hidden?'Второй рисунок знака':'Буквы найдены в готовых таблицах'}</span></div>
 ${segment(a.parts)}<div class="pair results">${target(id,0)}${target(id,1)}</div>
 <p class="small">В каждом столбце получены только две выделенные буквы. Сопоставление с названием условно. Числа задают варианты записи. Две таблицы специально подобраны к разным ответам.</p>
 ${countInfo()}`:`<h3>Оставлено без ответа</h3><p>Чтобы сравнить ключи, мы используем только полные записи с надёжным совпадением. Этой подписи в выборке из 199 нет.</p><a href="#about">Критерии отбора</a>`}
 </div></div>
 ${a.parts?tweak(id):''}
 ${changes()}
 <div class="pair"><div class="col"><h3>Найти на листе</h3>
 <div class="small">Снимок № ${D.panels[p][2]} · центр <code>${window[0]}, ${window[1]}</code> пикселей от верхнего левого угла. Поворот ${window[2]}°. Поле зрения по ширине ${window[3]} пикселей.</div>
 <div class="row"><a href="#panel/${p}">Все подписи рисунка</a>${yale(p)}</div>
 <p class="hint">В полном архиве <a href="analysis/cycles408/index.html#text/${id}">открыть снимок и другие чтения</a>.</p></div>
 <div class="col">${a.parts?`<h3>Сравнить с другим кодом</h3>${place(a)}<span class="small">Этот шифр создаёт похожие формы. Оснований приписывать этим буквам смысл здесь нет. <a href="#about">Метод</a></span>`:'<h3>Другие примеры</h3><p>В подписи к <a href="#label/f70v2.22">Рыбам</a> одна версия повторяет соседнюю круговую строку. <a href="#near">Сравнить на фото</a></p>'}</div></div>`;
 if(!a.parts)return;
 plugToggle();
 $('#which').onchange=e=>{
  lastUsed=+e.target.value;
  const val=decipher(id,lastUsed).val;
  $('#first').value=val[0];$('#second').value=val[1];$('#feedback').innerHTML='';
 };
 $('#tweak').onsubmit=e=>{
  e.preventDefault();
  const b=only.map(q=>decipher(q,lastUsed).val);
  const desired=$('#first').value+$('#second').value;
  a.parts.forEach((s,j)=>replaceOne(lastUsed,j,s,desired[j]));
  const moved=only.filter((q,j)=>b[j]!==decipher(q,lastUsed).val);
  customMessage=moved.length?`<b>Получилось ${desired.toUpperCase()}.</b> Изменилось записей с учётом этой · ${moved.length}. ${moved.filter(q=>q!==id).slice(0,6).map(q=>link(q)).join(' ')}`:'Обе буквы уже стояли на этих местах.';
  bookIndex=lastUsed;
  label(id);plugReset();$('#feedback').scrollIntoView({block:'nearest'});
 };
}
function matrix(){
 const b=table(bookIndex);
 const launch=records[selected].parts?selected:'f70v2.2';
 const {val,slots}=decipher(launch,bookIndex);
 function grid(j){
  return `<div class="col"><h3>${j?'Конечные':'Начальные'} части</h3><table id="d${j}"><thead><tr><th>Б.</th><th>№ 1</th><th>№ 2</th><th>№ 3</th></tr></thead>
  <tbody>${[...D.abc].map(c=>`<tr><td><b>${c.toUpperCase()}</b></td>${[1,2,3].map(d=>{
    const code=Object.keys(b[j]).find(x=>b[j][x][0]===c&&b[j][x][1]===d);
    return `<td data-idx="${c}${d}">${code}</td>`;
  }).join('')}</tr>`).join('')}</tbody></table></div>`;
 }
 root.innerHTML=`<div class="spread"><h2>Записать обратно</h2>${toggle()}</div>
 <p class="lead">Для каждой буквы есть три варианта начала и три варианта конца. При заданных номерах получаем ровно одну строку. Обе таблицы составлены для опыта и не передают установленного смысла.</p>
 <div class="block"><div class="row">
 <label>Таблица<select id="book-choice">${opts([[0,'Знаки'],[1,'Месяцы']],bookIndex)}</select></label>
 <label>Начало<select id="c0">${letters(val[0])}</select><select id="n0" aria-label="Вариант начала">${decks(slots[0])}</select></label>
 <label>Конец<select id="c1">${letters(val[1])}</select><select id="n1" aria-label="Вариант конца">${decks(slots[1])}</select></label>
 </div><div class="spread" id="out" role="status"></div>
 <div class="fine">Проверено в этом окне · 4 761 различная строка на таблицу. Для каждой из 199 подписей обе таблицы восстанавливают все знаки в прежнем порядке. <a href="#about">Как устроена проверка</a></div></div>
 ${changes()}<div class="books">${grid(0)}${grid(1)}</div>`;
 checkAll();
 function show(){
  $$('.current').forEach(el=>el.classList.remove('current'));
  const cs=[$('#c0').value,$('#c1').value],ns=[+$('#n0').value,+$('#n1').value];
  const parts=encode(bookIndex,cs.join(''),ns);
  const found=only.filter(a=>records[a].parts.join('')===parts.join(''));
  for(let j=0;j<2;j++)$('#d'+j+' td[data-idx="'+cs[j]+ns[j]+'"]').classList.add('current');
  $('#out').innerHTML=`${segment(parts)}<div>${found.length?'На листах · '+found.map(q=>link(q)).join(' '):'Среди 199 такой формы нет'}</div>`;
 }
 for(let j of ['c0','c1','n0','n1'])$('#'+j).onchange=show;
 $('#book-choice').onchange=e=>{bookIndex=+e.target.value;matrix();plugReset()};
 show();plugToggle();
}
let lastTest='3';
function unseen(which){
 const test=D.test[which];lastTest=which;
 const hidden=test.hidden,items=Object.entries(test.examples),fitted=Object.entries(test.given);
 function src(j,word){return fitted.find(([k,p])=>p[j]===word)?.[0]}
 function line([id,v]){
  const [x,y,a,b,seen]=v;
  const labels=[a,b].map((t,j)=>t?`<span class="chip ${j?'b':''}">${t.toUpperCase()}</span> / ${title(pg(id),j).slice(0,2).toUpperCase()}`:'—');
  const ok=[a,b].some((t,j)=>t===title(pg(id),j).slice(0,2).toLowerCase());
  return `<tr class="${ok?'select':''}"><td>${link(id)}</td>
  <td><code>${x?x+' + '+y:txt(records[id].parts.join(''))}</code>${seen?' · повтор':''}</td>
  ${x?`<td>${labels[0]}</td><td>${labels[1]}</td><td class="small">${[x,y].map((v,j)=>src(j,v)?link(src(j,v)):'свободно').join(' + ')}</td>`:'<td colspan="3" class="fine">Нет разреза в этой таблице</td>'}</tr>`;
 }
 const can=items.filter(([,v])=>v[0]);
 const untouched=items.filter(([,v])=>!v[0]);
 const example=items.find(([q])=>q==='f71v.7');
 const choose=`<div class="row tight" id="trials">${Object.keys(D.test).map(i=>`<a class="button" href="#test/${i}" ${which===i?'aria-current="true"':''}>${i}</a>`).join('')}</div>`;
 function training([id,[a,b]]){
  return `<tr><td>${link(id)}</td><td><code>${a} + ${b}</code></td><td>${title(pg(id),0)}</td><td>${title(pg(id),1)}</td></tr>`;
 }
 root.innerHTML=`<h2>Если спрятать два рисунка</h2>
 <p class="lead">До поиска разрезов убираем по одному Овну и Тельцу. На оставшихся десяти рисунках закрепляем буквы за одной подписью на каждом. Прочие места заполняем в алфавитном порядке. Теперь открываем два скрытых рисунка и пробуем прочитать каждую подпись без изменений в ключе.</p>
 <div class="spread"><div><h3>Вариант ${which} из 4</h3><div class="small">Скрыты Овен ${hidden[0]} и Телец ${hidden[1]}</div></div>${choose}</div>
 <div class="note"><b>Разрез удалось найти для ${can.length} из ${items.length} подписей.</b> Подписей для обучения · ${test.train}. Размер каждого словаря · ${test.size}. ${which==='3'?'Совпадение одно. У Тельца получились первые две буквы латинского названия знака.':'Ни одного совпадения с ожидаемыми буквами.'} Настройки других вкладок здесь не действуют.</div>
 ${example?`<div class="panel showcase">${preview(example[0])}<div class="col">${segment(example[1].slice(0,2))}
 <div class="row"><span class="chip">${example[1][2].toUpperCase()} / TA</span><span class="chip b">${example[1][3].toUpperCase()} / MA</span></div>
 <p>${which==='3'?`У другого Тельца ${link('f72r1.8','otaraldy')} даёт началу <code>ot</code> букву T. У Рака ${link('f72r3.2','olkalaiin')} даёт концу <code>aiin</code> букву A. Поэтому получается TA. В <a href="#test/1">варианте 1</a> тот же фрагмент даёт XA.`:`На обучающем рисунке Тельца теперь выбрана ${link('f72r1.5','okalam')}. Начало <code>ot</code> получает свободную букву X. Конец по-прежнему взят у Рака. В <a href="#test/3">варианте 3</a> результат другой.`}</p></div></div>`:''}
 <div class="col"><h3>Что получается и что ожидалось</h3>
 <div class="small">Слева от черты ответ таблицы. Справа цель. Последний столбец показывает, где назначены буквы. «Свободно» означает заполнение по алфавиту. Ссылки открывают фото в отдельном опыте с полными таблицами.</div>
 <div class="scroll"><table><thead><tr><th>Место</th><th>Разрез</th><th>Знак</th><th>Месяц</th><th>Откуда буквы</th></tr></thead><tbody>${can.map(line).join('')}</tbody></table></div></div>
 <details><summary>Остальные ${untouched.length} подписей на скрытых рисунках</summary>
 <div class="scroll"><table><tbody>${untouched.map(line).join('')}</tbody></table></div></details>
 <details><summary>Десять подписей, которым дали значения</summary><div class="scroll"><table><thead><tr><th>Место</th><th>Разрез</th><th>Знак</th><th>Месяц</th></tr></thead><tbody>${fitted.map(training).join('')}</tbody></table></div></details>
 <div class="pair"><div class="col"><h3>Как часто это случайность</h3><p>Если поменять местами десять названий, в 961 680 из 3 628 800 перестановок хотя бы одно совпадение возникает где-нибудь в четырёх вариантах и двух списках. Это около 26,5 %. Для единственного места <code>f71v.7</code> в третьем варианте по знакам доля равна 14 из 90. Сразу оба рисунка с одной таблицей не прошли ни разу.</p></div>
 <div class="col"><h3>Что тест может пропустить</h3><p>У <i>Aries</i> и первая A, и вторая R на своих местах в списке знаков больше нигде не встречаются. Для нового написания не хватит заданных букв. В четырёх искусственных примерах с известным ключом верно прочитаны все 20 повторов и сочетаний заданных частей, но ни одно из 52 написаний с незаданной буквой. Этого опыта недостаточно, чтобы исключить все шифры такого вида.</p></div></div>`;
}
function near(){
 const view=(id,a,b,label='')=>`<figure class="col">${picture(id)}<div class="spread"><span>${records[id]?link(id):`<span class="id">${id}</span>`} ${txt(label)}</span><code>${txt(a)}</code></div>${b?`<div class="small">${b}</div>`:''}</figure>`;
 root.innerHTML=`<h2>Похожие места на листах</h2><p class="lead">Проверьте сходство по чернилам. Здесь важны границы записи и её место на рисунке. Приблизительные углы зависят от того, где выбран центр всей схемы.</p>
 <div class="block"><h3>Два Тельца</h3><div class="pair">
 ${view('f71v.7','otaiin','Подпись отдельной группы. Фигура со звездой.')}
 ${view('f72r1.9','otaiin otain','Та же группа в начале более длинной подписи.')}
 ${view('f71v.1','okeodaly','Круговая строка. Группа 28 в ZL.')}
 ${view('f72r1.1','okeodaly','Круговая строка. Группа 10 в ZL.')}
 </div><p>Среди согласованных групп зодиакальной серии <code>okeodaly</code> встречается только на этих двух рисунках. В круговых строках <code>otaiin</code> есть ещё у пяти знаков. У двух Овнов нет ни одной одинаковой согласованной группы в подписях. Оба Тельца нарисованы рядом на одном развороте. Общая тема и копирование дают здесь похожие прогнозы.</p><div class="spread"><a href="#test/3">Почему получилось TA →</a>${yale('f71v')}</div></div>
 <div class="block"><h3>Рыбы · два соседних места</h3><div class="pair">
 ${view('f70v2.21','otar am','В круговой строке читается одинаково в обеих версиях.')}
 ${view('f70v2.22','otar am / sar am','У фигуры со звездой сгиб мешает рассмотреть начало. ZL и IT расходятся.')}
 </div><p>Такое соседство могло бы подсказать, что круговая строка повторяет имена. Два кадра взяты из разных участков одной страницы. Автоматическая разметка смешивала эти места. По одной спорной паре установить правило для остальных рисунков нельзя.</p></div>
 <div class="block"><h3>Лев · одинаковая запись в двух местах</h3><div class="pair">
 ${view('f72v3.9','okaly / okoly','Справа вверху, около двух часов по ZL.')}
 ${view('f72v3.17','okaly','Слева, около половины девятого по ZL.')}
 </div><p>В исходной карте рамки у этих двух подписей поменялись местами. У ZL запись одинаковая, а в IT одна буква различается. В атласе адреса сверены с порядком обхода круга и положением фигур.</p></div>`;
}
function plugReset(){
 const reset=$('#reset');
 if(reset)reset.onclick=()=>{
  books[setting]=JSON.parse(JSON.stringify(D.books[setting]));customMessage='';draw(false);
 };
}
function draw(up=true){
 const [route,token]=location.hash.slice(1).split('/');
 if(route==='area'){root.focus();return}
 let view=route;
 if(!['demo','all','label','panel','edited','back','test','book','near','about'].includes(view))view='demo';
 if(!['label','book'].includes(view))studyFrom=['panel','back','edited'].includes(view)?'all':view;
 if(view==='panel'&&pages.includes(token)){panel=token;query=subset='';view='all'}
 if(view==='all'&&route!=='panel'&&up){panel=query=subset=''}
 if(view==='edited'){subset='changed';query=panel='';view='all'}
 if(view==='back')view='all';
 if(view==='label'&&!ids.includes(token))view='all';
 if(view==='panel')view='all';
 if(view==='label'&&selected!==token)customMessage='';
 if(view==='demo')demo();
 if(view==='label')label(token);
 if(view==='book')matrix();
 if(view==='all')browse();
 if(view==='near')near();
 if(view==='test')unseen(Object.hasOwn(D.test,token)?token:'3');
 if(view==='about')root.replaceChildren($('#aboutText').content.cloneNode(true));
 plugReset();
 $$('nav a').forEach(el=>{
  if(el.dataset.view===(view==='label'?'all':view)){
   el.setAttribute('aria-current','page');
   const tab=el.getBoundingClientRect();
   if(tab.left<0||tab.right>innerWidth)$('nav').scrollLeft=el.offsetLeft-30;
  }else el.removeAttribute('aria-current');
 });
 if(up){window.scrollTo(0,0);root.focus({preventScroll:true})}
 lastView=view;
}
window.addEventListener('hashchange',()=>draw());
draw();
