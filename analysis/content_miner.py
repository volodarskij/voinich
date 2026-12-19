# -*- coding: utf-8 -*-
"""
НОВЫЙ УГОЛ №2+№4: майнер контентных терминов по листам.
Для каждого листа травника (одно растение) ищем слова, которые:
  - редки глобально (не служебные),
  - сконцентрированы на этом листе (высокий TF-IDF / burstiness).
Это кандидаты в 'термины/название' конкретного растения.
Затем: (а) сеть — какие кандидаты повторяются на РАЗНЫХ листах (общие свойства);
       (б) очистка от LAAFU — исключаем слова, чья позиция в строке предсказуема.
"""
import re, json, collections, math
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def section(folio):
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    return 'herbal' if n<=66 else ('pharma' if 87<=n<=102 else 'other')

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    folio_words=collections.defaultdict(list); allw=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            folio_words[ln['folio']].append(w); allw.append(w)
    return folio_words, allw

def main():
    fw, allw=load()
    N=len(fw); gfreq=collections.Counter(allw); total=len(allw)
    # df: на скольких листах встречается слово
    df=collections.Counter()
    for fo,ws in fw.items():
        for w in set(ws): df[w]+=1
    herb=[fo for fo in fw if section(fo)=='herbal']
    print(f"Листов травника: {len(herb)}; всего листов {N}")
    # для каждого листа — топ кандидатов по tf-idf, среди НЕ-служебных (df<=8)
    cand_by_folio={}
    for fo in sorted(herb, key=lambda x:int(re.match(r'f(\d+)',x).group(1)))[:18]:
        ws=fw[fo]; tf=collections.Counter(ws)
        scored=[]
        for w,c in tf.items():
            if len(w)<3 or df[w]>10: continue     # отсечь служебные/сверхчастые
            idf=math.log(N/df[w])
            scored.append((c*idf, w, c, df[w]))
        scored.sort(reverse=True)
        cand_by_folio[fo]=[w for _,w,_,_ in scored[:5]]
        top=', '.join(f"{w}(лист{c}/книг{d})" for _,w,c,d in scored[:5])
        print(f"  {fo:7s}: {top}")
    # сеть: кандидаты, повторяющиеся на РАЗНЫХ листах (общие термины-свойства)
    allcand=collections.Counter(w for lst in cand_by_folio.values() for w in lst)
    shared=[(w,c) for w,c in allcand.items() if c>=2]
    print("\nКандидаты, общие для НЕСКОЛЬКИХ листов (термины-свойства?):")
    for w,c in sorted(shared,key=lambda x:-x[1])[:15]:
        folios=[fo for fo,lst in cand_by_folio.items() if w in lst]
        print(f"  {w:10s} на {c} листах: {', '.join(folios)}")
    print("\nИдея следующего шага: сопоставить общие кандидаты с ВИЗУАЛЬНЫМ сходством")
    print("растений на этих листах (форма листа/корня) — первый тест текст<->образ.")

if __name__=='__main__':
    main()
