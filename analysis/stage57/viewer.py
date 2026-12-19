from automata import *
info=json.loads((D/'fold0.json').read_text())
info['words']={b:vocab(b,0) for b in books}
info['examples']=[r for r in csv.DictReader((D/'proposals.tsv').open(),delimiter='\t') if r['fold']=='0' and int(r['rank'])<=12]
html="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Войнич · Проверка слова</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f4ec;color:#1c332f;font:16px/1.5 system-ui}main{max-width:980px;margin:auto;padding:36px 5%}header{font:13px monospace;letter-spacing:2px;color:#86522b}h1{font:normal clamp(32px,6vw,51px) Georgia;margin:15px 0}h2{font-size:19px;margin:26px 0 8px}p{margin:10px 0;color:#465651}section{border-block:1px solid #ccc9b8;padding:22px 0;margin-top:24px}.row{display:flex;flex-wrap:wrap;gap:14px}label{flex:1;min-width:190px;font-size:14px}input,select,button{background:#fffdf7;border:1px solid #bab8a8;border-radius:6px;color:inherit;padding:10px;font:inherit}input,select{width:100%;margin-top:5px;font:19px monospace;height:50px}button{cursor:pointer;margin:4px 5px 0 0;padding:5px 10px;font:16px monospace}button:hover,button:focus{border-color:#087761}#result{font-weight:bold;font-size:21px;color:#086455;margin-top:18px}.bad{color:#a03928!important}#path{display:flex;gap:6px;flex-wrap:wrap;align-items:center;font:17px monospace;padding:12px 0}.node{background:#dbebe2;border:1px solid #b5cfc4;padding:9px;border-radius:24px}.stop{background:#f4d8c9;border-color:#d99479}.arr{color:#785029}small{display:block;color:#546460;margin-top:14px}table{width:100%;border-collapse:collapse;font:15px monospace}td,th{padding:7px 3px;text-align:right;border-bottom:1px solid #ddd9ce}td:first-child,th:first-child{text-align:left}
</style><main><header>ВОЙНИЧ · 57 / РАЗБИЕНИЕ 0</header>
<h1>Как автомат читает слово</h1>
<p>Введите написание из транскрипции. Автомат начинает в состоянии 0 и переходит по одному знаку. Конечное состояние определяет, разрешено ли слово выбранными правилами.</p>
<section><div class="row"><label>Слово<input id="word" value="ckhedy" maxlength="40" autocapitalize="off" spellcheck="false"></label><label>Правила<select id="model"><option value="gram4">Четвёрки знаков</option><option value="gram3">Тройки знаков</option><option value="gram2">Пары знаков</option><option value="gram5">Пятёрки знаков</option><option value="thirds">Связанные трети</option><option value="ends">Крайние знаки</option><option value="hybrid">Трети и тройки</option><option value="dictionary">Словарь обучения</option></select></label></div>
<div id="result" aria-live="polite"></div><div id="path"></div><p id="facts"></p><div id="next"></div><small id="meta"></small></section>
<h2>Первые кандидаты модели</h2><div id="choices"></div>
<table><thead><tr><th>Написание</th><th>Ранг</th><th>ZL</th><th>IT</th></tr></thead><tbody id="list"></tbody></table>
<small>Числа ZL и IT показывают вхождения в отложенной части двух чтений одной рукописи. Ноль означает отсутствие в этой выборке. Модель обучена на остальных листах ZL. Минимальная длина — три знака. Нумерация состояний локальна для каждого автомата.</small></main>
<script>
const data=DATA, el=id=>document.getElementById(id);
function add(tag,parent,text,cls=''){let a=document.createElement(tag);a.textContent=text;a.className=cls;parent.append(a);return a}
function show(){
let key=el('model').value,m=data.models[key],s=el('word').value.trim().toLowerCase(),i=0,path=el('path'),result=el('result');
for(let id of ['path','facts','next','choices','list'])el(id).replaceChildren();
el('meta').textContent='Состояний '+m.states+' · Тупик '+m.dead+' · Алфавит '+data.alphabet;
let valid=[...s].every(c=>data.alphabet.includes(c));
if(valid){
add('span',path,'0','node');
for(let c of s){i=m.trans[i][data.alphabet.indexOf(c)];add('span',path,'─'+c+'→','arr');add('span',path,String(i),'node'+(i===m.dead?' stop':''));if(i===m.dead)break}
let accept=m.final.includes(i);
result.className=accept?'':'bad';result.textContent=accept?'Слово принято':i===m.dead?'Переход ведёт в тупик':'Слово пока не принято';
if(s.length>=3){let d=data.models.dictionary,j=0;for(let c of s)j=d.trans[j][data.alphabet.indexOf(c)];el('facts').textContent=(d.final.includes(j)?'Встречалось в обучении.':'В обучении отсутствовало.')+' Вхождений на проверке ZL — '+(data.words.ZL[s]||0)+', IT — '+(data.words.IT[s]||0)+'.'}
let options=[...data.alphabet].filter((c,j)=>m.trans[i][j]!==m.dead);
if(options.length){add('small',el('next'),'Допустимые продолжения');for(let c of options)add('button',el('next'),c).onclick=()=>pick(s+c)}
}else{result.textContent='Используйте только знаки алфавита ниже';result.className='bad'}
if(s)add('button',el('next'),'← Стереть знак').onclick=()=>pick(s.slice(0,-1));
for(let r of data.examples.filter(t=>t.model===key)){
let tr=add('tr',el('list'),'');add('button',add('td',tr,''),r.word).onclick=()=>pick(r.word);
for(let f of ['rank','ZL','IT'])add('td',tr,r[f])}
if(key==='dictionary')el('choices').textContent='Словарный автомат не предлагает новых слов.';
}
function pick(s){el('word').value=s;show()}
el('word').oninput=show;el('model').onchange=show;show()
</script></html>"""
(D/'viewer.html').write_text(html.replace('=DATA,','='+json.dumps(info,separators=(',',':'))+','))
