# -*- coding: utf-8 -*-
"""
Алгоритм Сухотина: без словаря делит алфавит на гласные/согласные,
исходя из того, что гласные чаще соседствуют с согласными и наоборот.
Применяем к глифам EVA (лигатуры как единицы). Если выделяется чистый
'вокалический' класс — слот-структура похожа на CV-фонотактику языка.
"""
import json, collections
CORPUS = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
MULTI=['cth','ckh','cph','cfh','ch','sh']
def glyphs(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o
def load():
    with open(CORPUS,encoding='utf-8') as f: d=json.load(f)
    seq=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            seq.append(glyphs(w))
    return seq

def sukhotin(words, minfreq=50):
    # матрица смежности (внутри слова, симметрично); редкие глифы отбросим
    adj=collections.defaultdict(lambda: collections.Counter())
    freq=collections.Counter()
    for g in words:
        freq.update(g)
        for a,b in zip(g,g[1:]):
            if a==b: continue
            adj[a][b]+=1; adj[b][a]+=1
    alpha=[x for x in freq if freq[x]>=minfreq]
    # канонический Сухотин: S_x = сумма смежностей; берём max как гласный,
    # затем S_y -= 2*adj[x][y]; стоп когда max S <= 0.
    S={x:sum(adj[x][y] for y in alpha if y!=x) for x in alpha}
    vowels=set(); remaining=set(alpha)
    while remaining:
        x=max(remaining,key=lambda z:S[z])
        if S[x]<=0: break
        vowels.add(x); remaining.discard(x)
        for y in remaining: S[y]-=2*adj[x][y]
    return alpha, vowels

def main():
    words=load()
    alpha,vowels=sukhotin(words)
    cons=[a for a in alpha if a not in vowels]
    freq=collections.Counter(g for w in words for g in w)
    def fmt(s): return ', '.join(f"{x}({freq[x]})" for x in sorted(s,key=lambda z:-freq[z]))
    print("ГЛАСНЫЕ (по Сухотину):", fmt(vowels))
    print("СОГЛАСНЫЕ:            ", fmt(cons))
    # проверка: доля слов вида (согл/гл чередование)? посчитаем среднюю длину 'вокал.' цепочек
    print("\nКомментарий: в EVA 'вокалическими' статистически выходят связки-'клей',")
    print("а виселицы/бенчи — 'согласные'. Это согласуется со слотовой моделью,")
    print("но НЕ доказывает звуковой язык: то же даёт позиционный шаблон.")

if __name__=='__main__':
    main()
