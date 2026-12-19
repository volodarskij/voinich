import re,itertools,csv
from collections import Counter
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
src=(D.parents[1]/'data/ZL3b-n.txt').read_text()
rings={}
for i,s in re.findall(r'^<fRos\.(\d+),@Cc> *(.*)$',src,re.M):
    s=re.sub('<!.*?>','',s).replace('{','').replace('}','')
    rings[int(i)]=[w for w in re.split(r'[.,]|<->',s) if re.fullmatch('[a-z]+',w)]
ids=[2,47,94,20,62,122,35,87,133]
order=[1,4,7,8,9,6,3,2]
edges=[list(zip(order,order[1:]+order[:1])),[(5,j) for j in order[1::2]],[(5,j) for j in order[::2]],list(zip(order[:4],order[4:]))]
p=np.insert(np.array(list(itertools.permutations([1,2,3,4,6,7,8,9]))),4,5,axis=1)-1
assert len(p)==40320 and list(p[0])==list(range(9))
def features(words,mode):
    if mode=='word':return Counter(words)
    if mode=='pair':return Counter(w[i:i+2] for w in words for i in range(len(w)-1))
    return Counter(w[0] if mode=='first' else w[-1] for w in words)
def cosine(a,b):
    return sum(v*b[k] for k,v in a.items())/(sum(v*v for v in a.values())*sum(v*v for v in b.values()))**.5
rows=[]; top=np.full(len(p),-np.inf)
for spiral in [0,1]:
    texts=[rings[i]+(rings[36] if spiral and i==35 else []) for i in ids]
    for mode in ['word','pair','first','last']:
        f=[features(t,mode) for t in texts]
        sim=np.array([[cosine(a,b) for b in f] for a in f])
        groups=[sum(sim[p[:,a-1],p[:,b-1]] for a,b in g) for g in edges]
        for mask in range(1,16):
            sel=[i for i in range(4) if mask>>i&1]
            score=sum(groups[i] for i in sel)/sum(len(edges[i]) for i in sel)
            if score.std()<1e-10:continue
            z=np.round((score-score.mean())/score.std(),9)
            top=np.maximum(top,z)
            rows.append([spiral,mode,''.join('PADO'[i] for i in sel),score[0],score.mean(),z[0],np.mean(z>=z[0])])
rows.sort(key=lambda r:-r[5])
with (D/'scores.tsv').open('w') as out:
    w=csv.writer(out,delimiter='\t',lineterminator='\n')
    w.writerow('spiral feature edges observed null_mean z p p_max'.split())
    for r in rows:w.writerow(r+[np.mean(top>=r[5])])
print(len(rows),[len(rings[i]) for i in ids],sum(top>=top[0]))
# Separate labels, grouped only by explicit Petersen identifiers.
labels=[[] for _ in ids]
for node,s in re.findall(r'^<fRos\.\d+,@L0> +<!([1-9]):\d+>(.*)$',src,re.M):
    labels[int(node)-1].extend(w for w in re.split(r'[.,]|<->',re.sub('<!.*?>','',s).replace('{','').replace('}','')) if re.fullmatch('[a-z]+',w))
print([len(x) for x in labels])
if all(labels):
    f=[features(t,'first') for t in labels]
    sim=np.array([[cosine(a,b) for b in f] for a in f])
    s=sum(sim[p[:,a-1],p[:,b-1]] for i in [0,1,3] for a,b in edges[i])/16
    print(s[0],s.mean(),np.mean(s>=s[0]-1e-10))
import json,base64
records=list(csv.DictReader((D/'scores.tsv').open(),delimiter='\t'))
(D/'map.html').write_text('''<!doctype html><meta charset=utf-8><title>Девять розеток</title>
<style>body{background:#f8f4eb;color:#153637;font:17px/1.5 system-ui;margin:3%}main{display:grid;grid-template-columns:58% auto;gap:3%}img{width:100%}svg{width:100%;max-height:350px}label,select{display:block;margin:6px}h1{font:40px Georgia} @media(max-width:800px){main{display:block}}</style>
<h1>Девять розеток · 112 проверок</h1><main><div><img src="data:image/jpeg;base64,'''+base64.b64encode((D/'ros.jpg').read_bytes()).decode()+'''"><a href="https://collections.library.yale.edu/iiif/2/1006231/full/full/0/default.jpg">Скан Йеля в полном размере</a></div>
<div><svg viewBox="0 0 360 330"></svg>
<label><input checked type=checkbox value=P>Периметр</label>
<label><input checked type=checkbox value=A>Оси через центр</label>
<label><input type=checkbox value=D>Диагонали к центру</label>
<label><input checked type=checkbox value=O>Противоположные пары (пунктир)</label>
<select><option value=first>Первые знаки</option><option value=last>Последние знаки</option><option value=pair>Пары знаков внутри слов</option><option value=word>Слова</option></select>
<label><input checked type=checkbox id=spiral>Добавить спираль розетки 7</label>
<p id=result></p>Чем меньше p, тем реже случайная расстановка даёт такое же или большее сходство. Линии показывают проверяемые связи. Пунктир проходит мимо центра, чтобы отличить прямую пару от двух связей с центром.</div></main>
<script>const edges='''+json.dumps(edges)+''',rows='''+json.dumps(records)+''';
function draw(){
let shape='',k='',pt=i=>[50+130*Math.floor((i-1)/3),35+130*((i-1)%3)];
document.querySelectorAll('input[value]').forEach((box,i)=>{
if(!box.checked)return;k+=box.value;
for(let [a,b] of edges[i]){
let [x,y]=pt(a),[u,v]=pt(b);
let path=i==3?'Q'+(180+(v-y)*.23)+' '+(165+(x-u)*.23)+' ':'L';
shape+='<path d="M'+x+' '+y+path+u+' '+v+'" stroke="'+['#126458','#c06922','#3953ac','#99335d'][i]+'" stroke-width="4" fill="none" stroke-dasharray="'+(i==3?'7 5':'none')+'"/>'}})
for(let i=1;i<=9;i++){let [x,y]=pt(i);shape+='<circle cx="'+x+'" cy="'+y+'" r="20" fill="#153637"/><text x="'+x+'" y="'+(y+6)+'" fill="white" text-anchor="middle">'+i+'</text>'}
document.querySelector('svg').innerHTML=shape;
let r=rows.find(t=>t.edges==k&&t.feature==document.querySelector('select').value&&+t.spiral==+document.querySelector('#spiral').checked);
let n=x=>Number(x).toFixed(4).replace('.',',');
document.querySelector('#result').textContent=r?'Сходство '+n(r.observed)+' · случайное среднее '+n(r.null_mean)+' · p = '+n(r.p)+' · с поправкой p = '+n(r.p_max):k?'Все восемь связей с центром сохраняются при перестановке.':'Выберите связи.'}
document.onchange=draw;draw()</script>''')
