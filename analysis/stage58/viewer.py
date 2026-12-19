from compress import *
models=json.loads((D/'fold0.json').read_text())
for model in models.values():del model['dfa']
data=dict(models=models,alphabet=alphabet,train=vocab('ZL',0,True),ZL=vocab('ZL',0),IT=vocab('IT',0))
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Войнич · Два написания</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#183a36;background:#f6f3eb;font:16px/1.5 system-ui}main{max-width:1020px;margin:auto;padding:32px 4%}
header{color:#8a5329;letter-spacing:2px;font:14px monospace}h1{font:normal clamp(32px,5vw,52px) Georgia;margin:14px 0}p{margin:8px 0 18px}button,input{font:18px monospace;color:inherit;background:#fffdf7;border:1px solid #b5c5b9;border-radius:6px;padding:8px 14px}button{cursor:pointer}button[aria-pressed=true]{background:#14584e;color:white}nav{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 18px}.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}article{padding:18px;border:1px solid #d5d6c6;background:white;border-radius:12px}input{display:block;width:100%;margin:5px 0;font-size:23px}small{display:block;color:#54615c;font-size:14px}table{width:100%;border-collapse:collapse;font:15px monospace}td,th{text-align:right;border-bottom:1px solid #e6e5dc;padding:8px 2px}td:first-child,th:first-child{text-align:left}.score{font:26px Georgia;margin:18px 0 5px}.bad{color:#983f20}#verdict{margin:14px 0;padding:14px;background:#dfece4;border-radius:6px;font-weight:600}td:last-child{background:linear-gradient(to right,#f1d8ba var(--w),transparent var(--w))}footer{margin-top:20px}@media(max-width:740px){.pair{grid-template-columns:1fr}article{padding:12px}table{font-size:14px}}
</style>
<main><header>ВОЙНИЧ · 58 / РАЗБИЕНИЕ 0</header>
<h1>Два написания</h1>
<p>Сравните слово из рукописи и вариант с перестановкой двух соседних знаков. Меняйте написания и число состояний. Чем меньше бит требуется модели, тем выше она оценивает вероятность слова.</p>
<small>Размер модели с учётом тупика</small><nav id="sizes"></nav>
<div class="pair"><article><label>Первое слово<input id="a" value="ckhedy" maxlength="24" autocapitalize="off" spellcheck="false"></label><div id="aout"></div></article>
<article><label>Второе слово<input id="b" value="ckhdey" maxlength="24" autocapitalize="off" spellcheck="false"></label><div id="bout"></div></article></div>
<div id="verdict" aria-live="polite"></div><small>Другие примеры</small><nav id="examples"></nav>
<footer><p>Знак ^ обозначает начало слова, * — общий контекст, $ — завершение. Закрашенная часть ячейки показывает стоимость шага по шкале до 12 бит. Красным отмечены переходы, которых не было в обучении.</p>
<small>Разрешение пути проверяется строго. Для вероятностей к каждому счётчику добавлено 0,1. После неизвестного знаку модели перехода расчёт продолжается с наиболее частого состояния для этого знака. Вхождения в ZL и IT относятся только к отложенным листам. Отсутствие слова в выборке не доказывает его невозможность.</small></footer></main>
<script>
const data=DATA, el=id=>document.getElementById(id);
let key='64';
function add(p,tag,s,cls=''){let e=document.createElement(tag);e.textContent=s;e.className=cls;p.append(e);return e}
function evaluate(id){
let w=el(id).value.trim().toLowerCase(),out=el(id+'out'),m=data.models[key];out.replaceChildren();
if(w.length<3||[...w].some(c=>!data.alphabet.includes(c))){add(out,'p','Введите от трёх знаков алфавита '+data.alphabet);return null}
add(out,'small','Обучение ZL — '+(data.train[w]||0)+' · Проверка ZL — '+(data.ZL[w]||0)+', IT — '+(data.IT[w]||0));
let score=add(out,'div','','score'),msg=add(out,'p',''),table=add(out,'table',''),head=add(table,'tr','');
for(let h of ['Контекст','Шаг','Шанс','Бит'])add(head,'th',h);
let i=0,total=0,ok=true;
for(let c of w+'$'){
 let row=m.counts[i],n=row[c]||0,p=(n+.1)/(Object.values(row).reduce((a,b)=>a+b,0)+2),cost=-Math.log2(p);
 total+=cost;if(!n)ok=false;
 let tr=add(table,'tr','',n?'':'bad');
 add(tr,'td',key=='full'?'№'+i:(m.contexts[i]||'*'));add(tr,'td','→ '+c);add(tr,'td',(100*p).toFixed(2)+'%');add(tr,'td',cost.toFixed(2)).style.setProperty('--w',Math.min(100,cost*100/12)+'%');
 if(c!='$')i=n?m.edges[i][c]:m.escape[c];
}
score.textContent=total.toFixed(2)+' бит';msg.textContent=ok?'Путь разрешён':'Строгий автомат отклоняет';msg.className=ok?'':'bad';return total}
function run(){
 for(let button of el('sizes').children)button.setAttribute('aria-pressed',String(button.dataset.k===key));
 let a=evaluate('a'),b=evaluate('b'),d=Math.abs(a-b);
 el('verdict').textContent=a===null||b===null?'Нужны два слова':d<.005?'Оценки совпадают':(a<b?'Первое':'Второе')+' слово вероятнее по модели. Разница — '+d.toFixed(2)+' бит.'}
for(let k of Object.keys(data.models)){let btn=add(el('sizes'),'button',k==='full'?'Полная':k);btn.dataset.k=k;btn.onclick=()=>{key=k;run()}}
for(let [a,b] of [['ckhedy','ckhdey'],['cheain','chaein'],['pchy','phcy']])add(el('examples'),'button',a+' / '+b).onclick=()=>{el('a').value=a;el('b').value=b;run()};
el('a').oninput=el('b').oninput=run;run()
</script></html>"""
(D/'compare.html').write_text(page.replace('=DATA,','='+json.dumps(data,separators=(',',':'))+',').replace('После неизвестного знаку модели перехода','После перехода, которого не было в обучении,'))
