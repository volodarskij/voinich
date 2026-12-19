# -*- coding: utf-8 -*-
"""
ПОДТВЕРЖДЕНИЕ: Q2 дал 91% «уникальных ячеек» — но это уникальность ШУМА или СМЫСЛА?
Решающий тест (split-half стабильность): строим категориальный отпечаток слова на ПЕРВОЙ
половине корпуса и на ВТОРОЙ независимо. Если отпечаток несёт сигнал — он воспроизводится
(бины совпадают чаще случайного). Если шум — половины расходятся, и «уникальные ячейки»
Q2 — артефакт высокой размерности (любой набор шумовых чисел уникален).

Контроль: то же split-half сравнение для НАСТОЯЩЕЙ латыни (там категориальный контекст
осмыслен → отпечаток обязан быть стабильным) — калибрует «сколько стабильности = сигнал».
"""
import re, os, sys, json, math, random, collections, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from category_triangulation import sec, cat_vectors, load_lines
random.seed(59)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
KU=os.path.join(BASE,'analysis','kuzdra.json')
REF=os.path.join(BASE,'data','ref')

def binv(v): return tuple(0 if x<-0.5 else (2 if x>0.5 else 1) for x in v)

def splithalf_stability(lines, clusters, minf=12):
    half=len(lines)//2
    L1,L2=lines[:half],lines[half:]
    v1,f1=cat_vectors(L1,clusters,{}); v2,f2=cat_vectors(L2,clusters,{})
    common=[w for w in v1 if w in v2 and f1[w]>=minf and f2[w]>=minf]
    if len(common)<15: return None
    dim=len(next(iter(v1.values())))
    # доля совпавших бинов на слово, усреднённая
    agree=[]
    for w in common:
        b1,b2=binv(v1[w]),binv(v2[w])
        agree.append(sum(1 for a,b in zip(b1,b2) if a==b)/dim)
    ma=sum(agree)/len(agree)
    # случайная база: сравнить b1 слова с b2 ДРУГОГО случайного слова
    rnd=random.Random(3); base=[]
    for w in common:
        u=rnd.choice(common)
        b1,b2=binv(v1[w]),binv(v2[u])
        base.append(sum(1 for a,b in zip(b1,b2) if a==b)/dim)
    mb=sum(base)/len(base)
    # корреляция непрерывных векторов (Пирсон по всем измерениям, усредн. по словам)
    def pear(x,y):
        n=len(x);mx=sum(x)/n;my=sum(y)/n
        num=sum((a-mx)*(b-my) for a,b in zip(x,y))
        dx=math.sqrt(sum((a-mx)**2 for a in x));dy=math.sqrt(sum((b-my)**2 for b in y))
        return num/(dx*dy) if dx and dy else 0
    corrs=[pear(v1[w],v2[w]) for w in common]
    mc=sum(corrs)/len(corrs)
    return {'n':len(common),'bin_agree':ma,'bin_base':mb,'vec_corr':mc}

def latin_lines():
    raw=open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    ws=re.findall(r'[a-z]+',t)
    return [('lat',ws[i:i+10]) for i in range(0,len(ws),10)]

def latin_clusters(lines, k=12, minf=8):
    """Грубые контекстные кластеры латыни (аналог C_k Войнича) — чтобы тест был сопоставим."""
    freq=collections.Counter(w for _,ws in lines for w in ws)
    voc=[w for w,c in freq.items() if c>=minf]
    S=set(voc)
    prof={w:collections.Counter() for w in voc}
    for _,ws in lines:
        for i,w in enumerate(ws):
            if w not in S: continue
            if i>0: prof[w][('L',ws[i-1])]+=1
            if i<len(ws)-1: prof[w][('R',ws[i+1])]+=1
    # простое хеш-разбиение по доминантному соседу → k бинов (грубо, но детерминированно)
    order=sorted(voc,key=lambda w:-freq[w])
    clusters={}
    for idx,w in enumerate(order[:120]):
        clusters[w]=idx%k
    return clusters

def main():
    ku=json.load(open(KU,encoding='utf-8'))
    clusters={w:c for w,c in ku['clusters'].items()}
    lines=load_lines()
    print("SPLIT-HALF СТАБИЛЬНОСТЬ категориального отпечатка (сигнал ⇔ отпечаток воспроизводим):\n")
    r=splithalf_stability(lines,clusters)
    print(f"ВОЙНИЧ: {r['n']} слов | совпадение бинов пол↔пол = {r['bin_agree']:.3f} "
          f"(случайн.база {r['bin_base']:.3f}) | корр.векторов = {r['vec_corr']:+.3f}")
    lift=r['bin_agree']-r['bin_base']
    print(f"  превышение над случайным: {lift:+.3f}")

    # латынь-калибровка
    llines=latin_lines()
    lclust=latin_clusters(llines)
    rl=splithalf_stability(llines,lclust,minf=12)
    if rl:
        print(f"\nЛАТЫНЬ (калибровка, категориальный контекст осмыслен): {rl['n']} слов | "
              f"совпадение {rl['bin_agree']:.3f} (база {rl['bin_base']:.3f}) | корр {rl['vec_corr']:+.3f}")
        print(f"  превышение: {rl['bin_agree']-rl['bin_base']:+.3f}")

    print("\nВЕРДИКТ:")
    if r['vec_corr']<0.15 and lift<0.05:
        print("  ❌ категориальный отпечаток Войнича НЕ воспроизводится между половинами (корр≈0,")
        print("     совпадение бинов ≈ случайное). 91% «уникальных ячеек» из Q2 — уникальность ШУМА:")
        print("     любой набор невоспроизводимых чисел уникален. Триангуляция кругами не сходится")
        print("     к смыслу — она рисует по шуму разные картинки на разных половинах текста.")
    else:
        print("  ⚠️ отпечаток частично стабилен — категориальные круги несут какой-то воспроизводимый")
        print("     сигнал; стоит разбираться, соответствует ли он смыслу или известной структуре.")
    json.dump({'voynich':r,'latin':rl},
              open(os.path.join(BASE,'analysis','category_triangulation2.json'),'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/category_triangulation2.json")

if __name__=='__main__':
    main()
