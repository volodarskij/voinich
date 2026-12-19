# -*- coding: utf-8 -*-
"""
Тест текст<->образ через опубликованные определения растений.
Гипотеза: если войничские слова листа связаны с изображённым растением, то листы с
ПОХОЖИМИ растениями (один вид/род/семейство) делят больше слов, чем случайные пары.
Стенд: считает Jaccard словарей листов; сравнивает 'похожие' пары vs случайные.
Данные определений (folio->группа) вставляются в PLANT_GROUPS (из агента).
"""
import re, json, collections, random, statistics, itertools
random.seed(1)
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

# folio -> род растения (по Tucker&Talbert 2013, единый авторский набор; берём роды с >=2 листами).
# Тест: делят ли листы ОДНОГО рода больше войничских слов, чем случайные пары?
PLANT_GROUPS={
 'f17v':'Dioscorea','f96v':'Dioscorea','f99r':'Dioscorea',   # ямс
 'f1v':'Ipomoea','f32v':'Ipomoea',                            # ипомея
 'f93v':'baneberry','f95r':'baneberry',                       # воронец
 'f5v':'Euphorb','f6v':'Euphorb',                             # молочайные (ятрофа/хайя)
 # документированные пары ОДИНАКОВОЙ подписи (voynichattacks, спекулятивно):
 'f99v':'lbl_okae','f88r':'lbl_okae',
}

def herbal(folio):
    return True  # берём ВСЕ листы (роды Tucker включают фарма-секцию f88-f100)

def load_folio_vocab():
    d=json.load(open(CORPUS,encoding='utf-8'))
    fw=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        if not herbal(ln['folio']): continue
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            fw[ln['folio']][w]+=1
    return fw

def jaccard(a,b):
    sa,sb=set(a),set(b); u=len(sa|sb)
    return len(sa&sb)/u if u else 0

def content_jaccard(a,b,gf,dfmax=8):
    """Jaccard только по КОНТЕНТНЫМ словам (глоб. df<=dfmax): служебные исключаем."""
    sa={w for w in a if gf[w]<=dfmax}; sb={w for w in b if gf[w]<=dfmax}
    u=len(sa|sb); return len(sa&sb)/u if u else 0

def main():
    fw=load_folio_vocab()
    folios=list(fw)
    # df: на скольких листах слово
    df=collections.Counter()
    for f,c in fw.items():
        for w in c: df[w]+=1
    print(f"Листов травника с текстом: {len(folios)}")
    # базовое распределение Jaccard по случайным парам
    allpairs=list(itertools.combinations(folios,2))
    random.shuffle(allpairs)
    samp=allpairs[:3000]
    jbase=[jaccard(fw[a],fw[b]) for a,b in samp]
    cbase=[content_jaccard(fw[a],fw[b],df) for a,b in samp]
    print(f"Случайные пары: Jaccard(все)={statistics.mean(jbase):.4f}±{statistics.pstdev(jbase):.4f}"
          f" | Jaccard(контент)={statistics.mean(cbase):.4f}±{statistics.pstdev(cbase):.4f}")

    if not PLANT_GROUPS:
        print("\n[PLANT_GROUPS пуст — жду данные агента о folio->растение.]")
        print("Как только вставлю группы: сравню 'одно растение/семейство' пары vs случайные.")
        return
    # пары внутри одной группы
    groups=collections.defaultdict(list)
    for f,g in PLANT_GROUPS.items():
        if f in fw: groups[g].append(f)
    same=[(a,b) for g,fs in groups.items() for a,b in itertools.combinations(fs,2)]
    if not same:
        print("Нет пар внутри групп."); return
    js=[jaccard(fw[a],fw[b]) for a,b in same]
    cs=[content_jaccard(fw[a],fw[b],df) for a,b in same]
    def z(x,base):
        m=statistics.mean(base); s=statistics.pstdev(base) or 1e-9
        return (statistics.mean(x)-m)/s
    print(f"\nПар 'похожее растение': {len(same)}")
    print(f"  Jaccard(все):     похожие={statistics.mean(js):.4f}  z={z(js,jbase):+.2f}")
    print(f"  Jaccard(контент): похожие={statistics.mean(cs):.4f}  z={z(cs,cbase):+.2f}")
    print("  z>3 => листы с похожими растениями делят больше слов => текст связан с образом (СМЫСЛ!)")

if __name__=='__main__':
    main()
