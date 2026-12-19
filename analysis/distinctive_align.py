# -*- coding: utf-8 -*-
"""
Целевой тест выравнивания по ОТЛИЧИТЕЛЬНЫМ признакам (алхимический травник, известные позиции):
 поз.22 Paris quadrifolia = мутовка 4 листьев (whorled) + корневище
 поз.21 Faba inversa = белладонна (тёмные ягоды, простой лист)
 поз.40 Luza Mandragora = раздвоенный «антропоморфный» корень (forked)
 поз.45 Cipolla marina = морской лук = ЛУКОВИЦА (bulb)
 поз.69/79/86 Lunaria = гроздовник (форма луны/сегменты)
У нас редкие признаки: leaf_shape='whorled' (1 фолио!), root_type='bulb' (1), 'tuber','forked'.
Если Войнич Herbal A копирует травник ПО ПОРЯДКУ, отличит. признак Войнича должен лечь на
соответствующую отличит. позицию. Проверяем позиционную близость (нуль: случайная позиция).
"""
import os, sys, json, collections, re, statistics, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
FEAT=os.path.join(BASE,"analysis","herbal_features.json")
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')

def herbalA_order():
    d=json.load(open(CORPUS,encoding='utf-8'))
    fw=collections.defaultdict(set); lv=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        fo=ln['folio']; lv[fo][ln.get('lang')]+=1
        for w in ln['words']:
            if w and all(c in EVA for c in w): fw[fo].add(w)
    lang={fo:c.most_common(1)[0][0] for fo,c in lv.items()}
    def num(fo):
        m=re.match(r'f(\d+)',fo); return int(m.group(1)) if m else 999
    fol=[fo for fo in fw if num(fo)<=57 and lang.get(fo)=='A' and len(fw[fo])>=3]
    def key(fo):
        m=re.match(r'f(\d+)([rv])(\d?)',fo); return (int(m.group(1)),0 if m.group(2)=='r' else 1,m.group(3))
    return sorted(fol,key=key)

# отличит. позиции травника (1-индекс) -> (признак-поле, значение) в нашей номенклатуре
DISTINCT={22:('leaf_shape','whorled'), 45:('root_type','bulb'), 40:('root_type','forked'),
          21:('flower_color','red')}  # belladonna: тёмно-фиол/red-ish ягоды

def main():
    feat=json.load(open(FEAT,encoding='utf-8'))
    order=herbalA_order()
    n=len(order)
    print(f"Гербарных A-фолио по порядку: {n}\n")
    # где в нашей классиф. редкие признаки
    for fld,val in [('leaf_shape','whorled'),('root_type','bulb'),('root_type','tendril_thin')]:
        who=[fo for fo in order if feat.get(fo,{}).get(fld)==val]
        print(f"фолио с {fld}={val}: {who} (позиции по порядку: {[order.index(fo)+1 for fo in who]})")
    print()
    # тест: для каждой отличит. позиции травника — есть ли у фолио на этой позиции нужный признак?
    scale = n/98.0
    print("Проверка отличит. позиций (позиция травника -> ожид. фолио Войнича по порядку):")
    hits=0; tot=0
    for pos,(fld,val) in DISTINCT.items():
        idx=int(round((pos-0.5)*scale))
        if idx>=n: continue
        fo=order[idx]; got=feat.get(fo,{}).get(fld)
        tot+=1; ok=(got==val)
        hits+=ok
        print(f"  травник №{pos} ({fld}={val}) -> Войнич поз {idx+1} = {fo}: {fld}={got}  {'✓' if ok else '✗'}")
    # нуль: случайное соответствие
    exp=0
    for pos,(fld,val) in DISTINCT.items():
        cnt=sum(1 for fo in order if feat.get(fo,{}).get(fld)==val)
        exp+=cnt/n
    print(f"\nПопаданий: {hits}/{tot}; ожидание при случайности ~{exp:.2f}")
    print("Вердикт: если попаданий заметно больше случайного — порядок травника подтверждается,")
    print("отличит. признаки якорят фолио↔позицию. Если ~случайно — выравнивание не работает.")

if __name__=='__main__':
    main()
