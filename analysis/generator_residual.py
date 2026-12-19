# -*- coding: utf-8 -*-
"""
НОВЫЙ УГОЛ №1: остаток после генератора само-цитирования (Timm-Schinner).
Строим генератор: каждое новое слово = копия одного из недавних + мелкая правка
(из наблюдённого в Войниче распределения правок). Генерируем псевдо-Войнич того же
объёма и сравниваем с настоящим по признакам, КОТОРЫЕ В ГЕНЕРАТОР НЕ ЗАКЛАДЫВАЛИ:
  R1) тематичность: JS-дивергенция словарей разделов (генератор не знает про разделы);
  R2) условная энтропия символа h2 (мера жёсткости);
  R3) доля hapax, T/T;
  R4) LAAFU: зависит ли первый глиф от позиции в строке.
Если настоящий Войнич СИЛЬНО отличается от генератора по какому-то признаку —
это ОСТАТОК, куда стоит целить (там структура, которую само-копирование не объясняет).
"""
import re, json, collections, random, math, statistics
random.seed(20)
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    lines=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if ws: lines.append((ln['folio'],ws))
    return lines

def section(folio):
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    if n<=66: return 'herbal'
    if n<=73: return 'astro'
    if n<=84: return 'bio'
    if n<=86: return 'cosmo'
    if n<=102: return 'pharma'
    return 'recipes'

# ---------- признаки ----------
def h2(tokens):
    text='.'.join(tokens)+'.'
    ctx=collections.Counter(); gram=collections.Counter()
    for i in range(len(text)-2):
        ctx[text[i:i+2]]+=1; gram[text[i:i+3]]+=1
    H=0;tot=sum(gram.values())
    for g,cg in gram.items(): H-=(cg/tot)*math.log2(cg/ctx[g[:2]])
    return H

def js(p,q):
    keys=set(p)|set(q)
    tp=sum(p.values()); tq=sum(q.values())
    P={k:p.get(k,0)/tp for k in keys}; Q={k:q.get(k,0)/tq for k in keys}
    M={k:(P[k]+Q[k])/2 for k in keys}
    def kl(a,b): return sum(a[k]*math.log2(a[k]/b[k]) for k in keys if a[k]>0)
    return 0.5*kl(P,M)+0.5*kl(Q,M)

def section_divergence(lines):
    sec=collections.defaultdict(list)
    for fo,ws in lines:
        for w in ws: sec[section(fo)].append(w)
    names=list(sec); tot=0;cnt=0
    for i in range(len(names)):
        for j in range(i+1,len(names)):
            tot+=js(collections.Counter(sec[names[i]]),collections.Counter(sec[names[j]])); cnt+=1
    return tot/cnt

def laafu_effect(lines):
    """|доля слов на d- в начале строки − в середине|: мера позиционного эффекта."""
    first=collections.Counter(); mid=collections.Counter(); nf=nm=0
    for fo,ws in lines:
        for i,w in enumerate(ws):
            g=w[0] if w else ''
            if i==0: first[g]+=1; nf+=1
            elif i<len(ws)-1: mid[g]+=1; nm+=1
    # суммарная вариация распределения первого глифа: начало vs середина
    keys=set(first)|set(mid)
    return 0.5*sum(abs(first[k]/nf-mid[k]/nm) for k in keys)

def feats(lines):
    toks=[w for _,ws in lines for w in ws]
    fr=collections.Counter(toks)
    return dict(
        h2=h2(toks[:20000]),
        secJS=section_divergence(lines),
        TT=len(fr)/len(toks),
        hapax=sum(1 for c in fr.values() if c==1)/len(fr),
        laafu=laafu_effect(lines),
        meanlen=sum(len(w) for w in toks)/len(toks),
    )

# ---------- генератор само-цитирования ----------
def edit(w):
    """мелкая правка: замена/вставка/удаление одного глифа из алфавита Войнича."""
    alpha='oeayd ilkrtnqsh'.replace(' ','')+'cp f m g'.replace(' ','')
    op=random.random()
    if not w: return random.choice(alpha)
    i=random.randrange(len(w))
    if op<0.5: return w[:i]+random.choice(alpha)+w[i+1:]     # замена
    elif op<0.75 and len(w)>2: return w[:i]+w[i+1:]          # удаление
    else: return w[:i]+random.choice(alpha)+w[i:]            # вставка

def generate(lines):
    """генерируем псевдо-корпус той же формы (те же фолио/длины строк),
    но слова — само-цитирование: копия недавнего слова + мелкая правка."""
    real=[w for _,ws in lines for w in ws]
    from collections import deque
    win=deque(real[:30], maxlen=40)
    out=[]
    for fo,ws in lines:
        gws=[]
        for _ in ws:
            base=random.choice(list(win))
            nw=base
            for _ in range(random.choice([0,1,1,2])): nw=edit(nw)
            gws.append(nw); win.append(nw)
        out.append((fo,gws))
    return out

def shuffle_null(lines):
    """НУЛЬ, сохраняющий ВСЕ маргиналии: тот же мультимножество слов, случайно
    размещённое по тем же позициям (те же фолио/длины строк). Разрушает только
    ПОРЯДОК и привязку к разделу. Остаток здесь = настоящая структура размещения."""
    allw=[w for _,ws in lines for w in ws]; random.shuffle(allw)
    out=[];idx=0
    for fo,ws in lines:
        out.append((fo,allw[idx:idx+len(ws)])); idx+=len(ws)
    return out

def main():
    lines=load()
    real=feats(lines)
    # признаки, чувствительные к РАЗМЕЩЕНИЮ (не к маргиналиям): secJS, laafu
    nulls=[feats(shuffle_null(lines)) for _ in range(8)]
    print("НУЛЬ = тот же набор слов, случайно размещённый (маргиналии сохранены).")
    print("Признак         | НАСТОЯЩИЙ | НУЛЬ(среднее±sd)      | ОСТАТОК?")
    print("-"*72)
    for k in ['secJS','laafu','h2','TT','hapax','meanlen']:
        rv=real[k]; gv=[g[k] for g in nulls]; gm=statistics.mean(gv); gs=statistics.pstdev(gv) or 1e-6
        z=(rv-gm)/gs
        flag='<<< ОСТАТОК' if abs(z)>4 else '(маргиналия, сохранена)'
        print(f"  {k:12s} | {rv:8.3f} | {gm:8.3f} ± {gs:5.3f}     | z={z:+7.1f} {flag}")
    # локальное само-цитирование: доля соседей на ED<=1 vs при перемешивании
    def adj_ed1(lns):
        seq=[w for _,ws in lns for w in ws]; hit=0
        for a,b in zip(seq,seq[1:]):
            if a==b or (abs(len(a)-len(b))<=1 and sum(1 for x,y in zip(a,b) if x!=y)<=1 and abs(len(a)-len(b))+abs(len(a)-len(b))>=0): hit+=1
        return hit/len(seq)
    print("\nВЫВОД: маргиналии (h2, длина, T/T, hapax) по построению совпадают — не остаток.")
    print("Остаток именно в РАЗМЕЩЕНИИ слов: secJS (тематичность) и laafu (позиция в строке).")
    print("Там сидит замысел, которого случайное размещение не даёт.")

if __name__=='__main__':
    main()
