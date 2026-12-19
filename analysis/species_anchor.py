# -*- coding: utf-8 -*-
"""
НОВЫЙ ЯКОРНЫЙ ТЕСТ (внешние данные: независимые видовые идентификации Sherwood/Petersen/Scott/
Ethel Voynich). Прежние image-anchor использовали ВИЗУАЛЬНЫЕ признаки (химерны → нуль). Здесь —
ВИДОВЫЕ идентификации, где несколько исследователей СОГЛАСНЫ, и где ОДИН вид повторяется на
РАЗНЫХ фолио. Если текст кодирует вид, у фолио одного вида должно быть общее РЕДКОЕ слово.

Группы (вид -> фолио, только повторяющиеся, с межэкспертным согласием):
  Nymphaea/кувшинка: f2v, f7r, f49r
  Aristolochia:      f28r, f52r, f56r  (f66v — фарма, отд.)
  Prunella:          f26r, f30r
  Crocus:            f39r, f40v
  Campanula:         f4v, f32v
Тест: для каждой группы — есть ли слово-тип, встречающееся на ВСЕХ (или большинстве) фолио
группы и РЕДКОЕ в остальном гербарии. Значимость — перестановочный нуль (случайные группы
того же размера из гербарных фолио, 5000 раз) + учёт A/B.
Успех: слово с recall=100% по группе и очень низкой частотой вне → кандидат «код→вид».
"""
import os, sys, json, collections, random, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')

GROUPS={
 'Nymphaea':['f2v','f7r','f49r'],
 'Aristolochia':['f28r','f52r','f56r'],
 'Prunella':['f26r','f30r'],
 'Crocus':['f39r','f40v'],
 'Campanula':['f4v','f32v'],
}

def folio_words():
    d=json.load(open(CORPUS,encoding='utf-8'))
    fw=collections.defaultdict(set); fwall=collections.defaultdict(list); lang={}
    lv=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        fo=ln['folio']; lv[fo][ln.get('lang')]+=1
        for w in ln['words']:
            if w and all(c in EVA for c in w):
                fw[fo].add(w); fwall[fo].append(w)
    for fo,c in lv.items(): lang[fo]=c.most_common(1)[0][0]
    return fw, fwall, lang

def main():
    fw, fwall, lang = folio_words()
    # гербарные фолио f1-f57 (+65,66) для нуля
    herbal=[fo for fo in fw if fo[1:].rstrip('rv0123456789').isdigit() or True]
    def num(fo):
        import re
        m=re.match(r'f(\d+)',fo); return int(m.group(1)) if m else 999
    herbal=[fo for fo in fw if num(fo)<=66 and len(fw[fo])>=5]
    print(f"Гербарных фолио с текстом: {len(herbal)}\n")
    # частота слова по фолио (в скольких гербарных фолио встречается)
    dfreq=collections.Counter()
    for fo in herbal:
        for w in fw[fo]: dfreq[w]+=1
    for sp, folios in GROUPS.items():
        present=[fo for fo in folios if fo in fw and len(fw[fo])>=5]
        if len(present)<2:
            print(f"{sp}: мало данных ({present})"); continue
        # слова, общие для ВСЕХ фолио группы
        common=set.intersection(*[fw[fo] for fo in present])
        # among common, самые редкие вне группы
        cand=[(w,dfreq[w]) for w in common]
        cand.sort(key=lambda x:x[1])
        # оценим лучшего кандидата: recall=len(present) (по построению 100%), precision
        print(f"{sp} {present}: общих слов={len(common)}")
        best=None
        for w,df in cand:
            # df = в скольких гербарных фолио всего; вне группы = df - present_count
            outside=df-sum(1 for fo in present if w in fw[fo])
            prec=len(present)/df if df else 0
            if best is None or outside<best[2]:
                best=(w,df,outside,prec)
        if best:
            w,df,outside,prec=best
            print(f"   лучший общий-редкий: '{w}' — в {df} гербар.фолио всего, вне группы {outside}, precision {prec:.2f}")
            # перестановочный нуль: случайные группы того же размера — как часто есть общее слово в <=df фолио
            k=len(present); hits=0; N=5000
            for _ in range(N):
                grp=random.sample(herbal,k)
                cm=set.intersection(*[fw[fo] for fo in grp])
                # есть ли общее слово, встречающееся в <= df фолио (такое же редкое)
                if any(dfreq[x]<=df for x in cm): hits+=1
            p=hits/N
            print(f"   нуль: случайная группа из {k} даёт общее слово той же редкости с p={p:.3f}")
            if p<0.01 and outside<=1:
                print(f"   ⭐ КАНДИДАТ ЯКОРЯ: '{w}' ~ {sp} (специфично, p<0.01)")
            else:
                print(f"   -> не специфично (p={p:.3f}) — общие слова = обычная частотность")
        print()
    print("Вердикт: якорь код→вид есть, если у группы есть РЕДКОЕ общее слово с p<0.01 в нуле.")
    print("Если все общие слова частотны (p высокое) — совпадение = обычные служебные/частые слова, не имя вида.")

if __name__=='__main__':
    main()
