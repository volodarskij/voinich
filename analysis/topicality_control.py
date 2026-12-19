# -*- coding: utf-8 -*-
"""
КРИТИЧЕСКИЙ КОНТРОЛЬ: тематичность — это смысл или просто диалект A/B?
Тест 1: концентрация слов по листам ВНУТРИ ОДНОГО диалекта (Currier A) vs случайное
        размещение тех же A-слов по тем же A-листам. Если реальная концентрация >> нуля,
        у каждого листа СВОЙ словарь и внутри одного писца => это НЕ только диалект.
Тест 2: то же для Currier B.
Метрика: средняя доля вхождений слова на его 'богатейшем' листе (burstiness),
        по словам средней частоты (5..40), усреднённая.
"""
import re, json, collections, random, statistics
random.seed(3)
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    rows=[]  # (folio, lang, word)
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            rows.append((ln['folio'], ln['lang'], w))
    return rows

def burstiness(rows):
    """средняя доля вхождений слова на его топ-листе, по словам частоты 5..40."""
    wf=collections.Counter(w for _,_,w in rows)
    wfol=collections.defaultdict(collections.Counter)
    for fo,_,w in rows: wfol[w][fo]+=1
    vals=[]
    for w,c in wf.items():
        if 5<=c<=40:
            top=wfol[w].most_common(1)[0][1]
            vals.append(top/c)
    return statistics.mean(vals) if vals else 0, len(vals)

def shuffle_within(rows):
    """перемешать слова между листами ВНУТРИ того же набора (сохранив размеры листов)."""
    folios=[fo for fo,_,_ in rows]
    words=[w for _,_,w in rows]; random.shuffle(words)
    return [(folios[i],None,words[i]) for i in range(len(rows))]

def test(rows, lang, name):
    sub=[(fo,l,w) for fo,l,w in rows if l==lang]
    real,nw=burstiness(sub)
    nulls=[burstiness(shuffle_within(sub))[0] for _ in range(12)]
    nm=statistics.mean(nulls); ns=statistics.pstdev(nulls) or 1e-6
    z=(real-nm)/ns
    print(f"  {name:14s}: burstiness реал={real:.3f} vs случайн={nm:.3f}±{ns:.3f} "
          f"z={z:+.1f}  (слов в тесте {nw})  {'<<< СВОЙ словарь у листов' if z>4 else 'нет (было бы диалектом)'}")
    return z

def main():
    rows=load()
    langs=collections.Counter(l for _,l,_ in rows)
    print("Токенов по диалекту:", {k:v for k,v in langs.items()})
    print("\nЕсть ли у отдельных ЛИСТОВ свой словарь ВНУТРИ одного диалекта?")
    print("(если да — тематичность не сводится к разнице A/B, это контентный сигнал)")
    test(rows,'A','Currier A')
    test(rows,'B','Currier B')
    print("\nВывод: положительный z в ОБОИХ => каждый лист имеет индивидуальный словарь")
    print("внутри одного писца => тематичность реальна и НЕ артефакт диалекта.")

if __name__=='__main__':
    main()
