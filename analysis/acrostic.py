# -*- coding: utf-8 -*-
"""
ИДЕЯ ПАНЕЛИ (криптоаналитик, К4): ВЕРТИКАЛЬНАЯ избыточность (акростих/колонки).
Столбец ПЕРВЫХ глифов строк (и первых слов абзацев) может нести отдельный текст.
Известно: line-initial глифы Войнича сильно смещены (LAAFU: y-, gallows) — поэтому
тест должен сравнивать НЕ с равномерностью, а с line-FINAL столбцом (тот же LAAFU-слой),
и искать язык, а не просто неоднородность.

Тесты по столбцам страницы:
 (1) первые-глифы vs последние-глифы: энтропия, гласн/согласн-структура (Сухотин),
 (2) первые-СЛОВА абзацев как текст: доля реальных n-грамм языка? (нет якоря — пропускаем)
 (3) индекс совпадений столбца первых глифов между страницами (периодичный ключ?).
Успех: столбец первых глифов статистически ОТЛИЧИМ от столбца последних И от случайных
позиций, в сторону языкоподобия. Иначе — вертикального канала нет (LAAFU объясняет всё).
"""
import os, sys, re, math, collections, random, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
import json
EVA=set('oeaydiklrtnqshcpfmg')
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
def first_unit(w):
    for m in MULTI:
        if w.startswith(m): return m
    return w[0] if w else ''
def last_unit(w):
    for m in MULTI:
        if w.endswith(m): return m
    return w[-1] if w else ''

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    pages=collections.OrderedDict()
    for ln in d['lines']:
        ws=[w for w in ln['words'] if w and all(c in EVA for c in w)]
        if ws: pages.setdefault(ln['folio'],[]).append(ws)
    return pages

def H(seq):
    c=collections.Counter(seq); n=len(seq)
    return -sum((v/n)*math.log2(v/n) for v in c.values()) if n else 0

def H2(seq):
    bi=collections.Counter(zip(seq,seq[1:])); uni=collections.Counter(seq[:-1]); m=sum(bi.values())
    return -sum((c/m)*math.log2(c/uni[a]) for (a,b),c in bi.items()) if m else 0

def main():
    pages=load()
    # столбцы: первый глиф каждой строки (по всей рукописи, в порядке), и последний глиф
    first_col=[]; last_col=[]; firstword_col=[]
    for fo,lines in pages.items():
        for ws in lines:
            first_col.append(first_unit(ws[0])); last_col.append(last_unit(ws[-1]))
            firstword_col.append(ws[0])
    # случайный столбец: случайное слово из строки -> его первый глиф
    rng=random.Random(1)
    rand_col=[]
    for fo,lines in pages.items():
        for ws in lines: rand_col.append(first_unit(rng.choice(ws)))
    print(f"Строк (столбцов): {len(first_col)}\n")
    print("Столбец                H1(бит)  H2(бит)  типов")
    for name,col in [("первые глифы строк",first_col),("последние глифы строк",last_col),
                     ("случайные позиции",rand_col)]:
        print(f"  {name:22s} {H(col):.3f}   {H2(col):.3f}   {len(set(col))}")
    # Сухотин: гласные vs согласные разделение на столбце первых глифов (языкоподобие=чёткое дел.)
    # индекс совпадений столбца первых глифов
    def IC(seq):
        c=collections.Counter(seq); n=len(seq)
        return sum(v*(v-1) for v in c.values())/(n*(n-1)) if n>1 else 0
    print(f"\nИндекс совпадений столбцов:")
    print(f"  первые глифы:   {IC(first_col):.4f}")
    print(f"  последние глифы:{IC(last_col):.4f}")
    print(f"  случайные:      {IC(rand_col):.4f}")
    # первые слова абзацев: несут ли они отличную от текста статистику?
    # H2 столбца первых глифов vs bootstrap случайных столбцов той же длины
    boots=[]
    allfirst=[first_unit(w) for fo,lines in pages.items() for ws in lines for w in ws]
    for _ in range(500):
        s=[rng.choice(allfirst) for _ in range(len(first_col))]
        boots.append(H2(s))
    bm=statistics.mean(boots); bsd=statistics.pstdev(boots)
    z=(H2(first_col)-bm)/bsd if bsd else 0
    print(f"\nH2 столбца первых глифов={H2(first_col):.3f} vs bootstrap-случайные {bm:.3f}±{bsd:.3f} (z={z:+.2f})")
    print("Вердикт: вертикальный канал есть, если столбец первых глифов ЯЗЫКОПОДОБНЕЕ (ниже H2,")
    print("выше IC) последних И случайных. Если первые≈последние — это LAAFU-слой, а не акростих.")

if __name__=='__main__':
    main()
