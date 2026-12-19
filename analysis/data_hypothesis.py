# -*- coding: utf-8 -*-
"""
ГИПОТЕЗА №2: Войнич = структурированные ДАННЫЕ (таблица/записи), не проза.
Предсказания таблицы и их тесты:
 T1) Позиция в строке = 'колонка' с УСТОЙЧИВЫМ набором значений (поле).
     => словарь позиции k должен быть УЖЕ и стабильнее, чем в языке.
     Мера: энтропия слова на позиции k; доля 'своих' слов у позиции.
 T2) Enum-поля: у некоторых позиций мало разных значений, повторяющихся между записями.
 T3) Первое слово строки/абзаца = 'ключ записи' (индексное поле) — особый словарь.
 T4) Ширина записи: распределение числа слов в строке (регулярное у таблицы).
Сравнение с языком (латынь): в прозе позиция в предложении НЕ определяет словарь так жёстко.
"""
import re, json, collections, math, os
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"

def load_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    out=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if ws: out.append(ws)
    return out

def latin_lines():
    raw=open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read()
    import unicodedata
    t=unicodedata.normalize('NFKD',raw.lower())
    t=''.join(c for c in t if not unicodedata.combining(c))
    t=re.sub(r'[^a-z .]',' ',t)
    # 'строки' латыни = предложения (по точке), чтобы сравнить позиционность
    sents=re.split(r'[.]',t)
    out=[[w for w in s.split() if w] for s in sents]
    return [s for s in out if 3<=len(s)<=15]

def ent(counter):
    tot=sum(counter.values());
    return -sum((c/tot)*math.log2(c/tot) for c in counter.values()) if tot else 0

def positional_entropy(lines, maxpos=8):
    """энтропия словаря на каждой позиции; ниже = более 'полевая' (табличная)."""
    pos=collections.defaultdict(collections.Counter)
    for ws in lines:
        for k,w in enumerate(ws):
            if k<maxpos: pos[k][w]+=1
    return {k:(ent(pos[k]), len(pos[k]), sum(pos[k].values())) for k in sorted(pos)}

def field_stability(lines, maxpos=8):
    """доля 'своих' слов у позиции: топ-N слов позиции покрывают какую долю её вхождений?
    Высокая доля = enum-поле (мало значений). Мера табличности."""
    pos=collections.defaultdict(collections.Counter)
    for ws in lines:
        for k,w in enumerate(ws):
            if k<maxpos: pos[k][w]+=1
    res={}
    for k in sorted(pos):
        tot=sum(pos[k].values()); top10=sum(c for _,c in pos[k].most_common(10))
        res[k]=top10/tot
    return res

def main():
    V=load_lines(); L=latin_lines()
    print(f"Войнич: строк {len(V)} | Латынь: 'строк'(предложений) {len(L)}")
    # T4: ширина записи
    vw=collections.Counter(len(ws) for ws in V); lw=collections.Counter(len(ws) for ws in L)
    def spread(c):
        import statistics; data=[k for k,n in c.items() for _ in range(n)]
        return statistics.mean(data), statistics.pstdev(data)
    vm,vs=spread(vw); lm,ls=spread(lw)
    print(f"\nT4 ширина записи (слов в строке): Войнич {vm:.1f}±{vs:.1f} | Латынь {lm:.1f}±{ls:.1f}")

    print("\nT1 позиционная энтропия словаря (бит; НИЖЕ=полевая/табличная):")
    print(f"{'поз':>4} | {'Войнич H':>9} {'#типов':>7} | {'Латынь H':>9} {'#типов':>7}")
    ve=positional_entropy(V); le=positional_entropy(L)
    for k in range(8):
        if k in ve and k in le:
            print(f"{k:>4} | {ve[k][0]:9.2f} {ve[k][1]:7d} | {le[k][0]:9.2f} {le[k][1]:7d}")

    print("\nT2/T3 стабильность поля (доля вхождений позиции, покрытая её топ-10 словами):")
    vf=field_stability(V); lf=field_stability(L)
    print(f"{'поз':>4} | {'Войнич':>8} | {'Латынь':>8}")
    for k in range(8):
        if k in vf and k in lf:
            print(f"{k:>4} | {100*vf[k]:7.1f}% | {100*lf[k]:7.1f}%")
    print("\nЕсли у Войнича позиционная энтропия НИЖЕ и стабильность поля ВЫШЕ, чем у латыни —")
    print("позиция определяет 'поле' жёстче, чем в прозе => довод за табличную структуру.")

if __name__=='__main__':
    main()
