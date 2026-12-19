import csv,json
from pathlib import Path
P=Path(__file__).resolve().parent
def read(n):
 with (P/(n+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
cs=read('classes');r=read('blocks');d=[[t[k].replace('.','') if k not in ('line','start') else t[k] for k in 'line start hidden lengthKnown left actual right best alt2 alt3 alt4 alt5'.split()] for t in read('predictions') if t['model']=='compact']
html="""<!doctype html><html lang=ru><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Переходы · f113–114</title>
<style>body{font:17px/1.5 system-ui;color:#183641;background:#faf8ef;max-width:960px;margin:3vw auto;padding:0 3vw}table{border-spacing:4px;width:100%;font-size:15px;text-align:center}th,td{padding:10px;border-radius:5px}th{font-family:monospace}td{cursor:pointer}td:hover{outline:2px solid #183641}td small{display:block}section{overflow:auto}article{background:white;padding:16px;margin:12px 0}button,select{font:inherit;padding:5px;margin:4px;border:1px solid #84989b;border-radius:5px;background:white;cursor:pointer}strong{color:#136d5b}code{font-size:19px}h2{margin-top:1.6em}</style>
<h1>Войнич · границы слов</h1><p>По вертикали — последняя буква слева, по горизонтали — первая справа. Коэффициент выше единицы означает, что переход встречается чаще фонового прогноза. Малые числа в ячейках показывают количество примеров в обучении. Нажмите ячейку, чтобы увидеть примеры с f113 и f114.</p><section><table></table></section><article id=examples></article>
<h2>Восстановление цепочек</h2><p>Модель видит по одному слову слева и справа. Выберите размер пропуска и доступные подсказки.</p>
<select id=n><option value=2>Два слова<option value=3>Три слова<option value=1>Одно слово</select>
<select id=len><option value=1>Длины известны<option value=0>Длины неизвестны</select>
<select id=filter><option value=all>Все примеры<option value=hit>Точный ответ<option value=five>В первой пятёрке<option value=miss>Вне пятёрки</select>
<article id=detail></article><button id=prev>← Назад</button><button id=next>Далее →</button>
<script>const [cs,r,d]=DATA,q=s=>document.querySelector(s),groups=cs.map(t=>t.glyphs);
q('table').innerHTML='<tr><th>конец ↓</th>'+groups.slice(6).map(t=>'<th>'+t+'</th>').join('')+'</tr>'+groups.slice(0,6).map((a,i)=>'<tr><th>'+a+'</th>'+r.slice(6*i,6*i+6).map((b,j)=>'<td onclick="pick('+i+','+j+')" style="background:rgba('+(b.lift>1?'26,157,122':'228,128,65')+','+Math.min(.65,Math.abs(Math.log(b.lift))*.44)+')">'+Number(b.lift).toFixed(2)+'×<small>'+b.n+'</small></td>').join('')+'</tr>').join('');
function pick(i,j){const b=r[i*6+j];q('#examples').textContent=groups[i]+' → '+groups[j+6]+' · '+b.n+' переходов на учебных сторонах. '+(b.examples||'Нет примеров на контрольных сторонах.')}
let cursor=0;
function show(){let f=q('#filter').value,a=d.filter(t=>t[2]==q('#n').value&&t[3]==q('#len').value&&(f=='all'||(f=='hit'?t[5]==t[7]:t.slice(7).includes(t[5])==(f=='five'))));
if(!a.length){q('#detail').textContent='Таких примеров нет.';return}
cursor=(cursor+a.length)%a.length;let t=a[cursor];q('#detail').innerHTML=(cursor+1)+' / '+a.length+' · '+t[0]+' · слово '+t[1]+'<p><code>'+t[4]+'　[ '+t[7]+' ]　'+t[6]+'</code></p>В транскрипции <strong>'+t[5]+'</strong><br>Варианты по убыванию оценки <ol>'+t.slice(7).filter(Boolean).map(u=>'<li>'+(u==t[5]?'<strong>'+u+'</strong>':u)+'</li>').join('')+'</ol>'}
q('#prev').onclick=()=>{cursor--;show()};q('#next').onclick=()=>{cursor++;show()};document.querySelectorAll('select').forEach(s=>s.onchange=()=>{cursor=0;show()});pick(5,2);show()</script></html>"""
from tokens import *
for b in r:
 e=cs[int(b['endClass'])]['glyphs'].split();s=cs[6+int(b['startClass'])]['glyphs'].split()
 ex=[names[i]+' '+show(w)+' → '+show(v) for i in np.where(split==2)[0] for w,v in zip(S[i],S[i][1:]) if w and v and signs[w[-1]] in e and signs[v[0]] in s]
 if ex:b['examples']=' · '.join(ex[:4])
(P/'map.html').write_text(html.replace('DATA',json.dumps([cs,r,d])))
