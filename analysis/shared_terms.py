# -*- coding: utf-8 -*-
"""Найти по всему травнику слова-кандидаты, общие для НЕСКОЛЬКИХ листов:
средней частоты, длиной>=4, не служебные (встречаются на 2-4 листах).
Это пары/группы листов для визуального теста 'текст<->растение'."""
import re, json, collections
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def sec(folio):
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    return n<=66  # herbal

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    fw=collections.defaultdict(list)
    for ln in d['lines']:
        if not sec(ln['folio']): continue
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            fw[ln['folio']].append(w)
    return fw

def main():
    fw=load()
    allw=[w for ws in fw.values() for w in ws]
    gf=collections.Counter(allw)
    # листы, где встречается слово
    wfol=collections.defaultdict(set)
    for fo,ws in fw.items():
        for w in set(ws): wfol[w].add(fo)
    # кандидаты: длина>=4, глоб.частота 3..25 (не hapax, не служебное), на 2-4 листах
    cands=[]
    for w,folset in wfol.items():
        if len(w)>=4 and 3<=gf[w]<=25 and 2<=len(folset)<=4:
            cands.append((len(folset),gf[w],w,sorted(folset)))
    cands.sort(reverse=True)
    print(f"Кандидатных общих слов (длина>=4, freq 3-25, на 2-4 листах): {len(cands)}")
    print("\nТОП пары/группы для визуального теста:")
    for nf,gfr,w,fols in cands[:25]:
        print(f"  {w:9s} freq={gfr:2d} на {nf} листах: {', '.join(fols)}")

if __name__=='__main__':
    main()
