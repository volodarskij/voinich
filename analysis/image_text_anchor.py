# -*- coding: utf-8 -*-
"""
ПУТЬ №1 к расшифровке: привязка текста к ИЗОБРАЖЕНИЯМ (единственный Tier-1 путь к якорю).
Пилот: 5 гербарных фолио классифицированы по морфологии зрением (сканы archive.org).
Механизм поиска якоря: если растения с общим признаком (напр. СИНИЙ цветок) делят РЕДКОЕ
слово, это кандидат в значение признака ('синий'/'цветок') — первая точка отображения код->смысл.

Привязка скан->фолио установлена: 003=f1r, +1 на сторону (в гербарии f1-57 нет разворотов).
ЭТО ПИЛОТ (5 фолио) — демонстрация метода. Настоящий прогон: весь гербарий (~110 фолио).
"""
import os, sys, json, collections
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")

# --- визуальная классификация (мной, по сканам) ---
FEATURES={
 'f2r': dict(flower_color='tan',  flower='thistle', leaf='divided_fan',   root='forked_curly'),
 'f3r': dict(flower_color='none', flower='none',    leaf='pinnate_large',  root='fibrous'),
 'f3v': dict(flower_color='blue', flower='round',   leaf='palmate_star',   root='rhizome_seg'),
 'f4r': dict(flower_color='tan',  flower='buds',    leaf='whorled_small',  root='fibrous_spider'),
 'f4v': dict(flower_color='blue', flower='bell',    leaf='crescent',       root='tuber_bulb'),
}

def load_folio_text():
    d=json.load(open(CORPUS,encoding='utf-8'))
    by=collections.defaultdict(list); allw=[]
    for ln in d['lines']:
        fo=ln['folio']
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            by[fo].append(w); allw.append(w)
    return by, collections.Counter(allw), len(allw)

def main():
    by, gfreq, Ntot = load_folio_text()
    print("Текст пилотных фолио (токенов):")
    for fo in FEATURES:
        print(f"  {fo}: {len(by.get(fo,[]))} токенов, {len(set(by.get(fo,[])))} типов")
    print()

    # группы по каждому признаку
    for feat in ['flower_color','leaf','root']:
        groups=collections.defaultdict(list)
        for fo,fe in FEATURES.items(): groups[fe[feat]].append(fo)
        print(f"=== признак «{feat}» ===")
        for val,fols in groups.items():
            if len(fols)<2: continue
            # слова, встречающиеся в НЕСКОЛЬКИХ фолио группы
            wc=collections.Counter()
            for fo in fols:
                for w in set(by.get(fo,[])): wc[w]+=1
            shared=[(w,c) for w,c in wc.items() if c>=2]
            # ранжируем по РЕДКОСТИ в корпусе (редкое+общее в группе = кандидат в значение)
            shared.sort(key=lambda x:(-x[1], gfreq[x[0]]))
            cand=[(w,gfreq[w]) for w,c in shared]
            print(f"  «{val}» ({', '.join(fols)}): общих слов={len(shared)}")
            if cand:
                # кандидаты-якоря: общие в группе, но не топ-частотные глобально
                anchors=[(w,f) for w,f in cand if f< Ntot*0.005][:6]  # реже 0.5% корпуса
                print(f"     кандидаты (общее в группе, редкое в корпусе): "
                      + (", ".join(f"{w}[×{f}]" for w,f in anchors) if anchors else "нет редких общих"))
        print()

    print("ЧТЕНИЕ: кандидат-якорь = слово, общее у растений с ОДНИМ признаком и редкое вообще.")
    print("На 5 фолио это лишь ДЕМОНСТРАЦИЯ (мало данных, общие слова скорее частотные).")
    print("Сигнал ищется на ПОЛНОМ гербарии: если у всех N синецветковых есть общее редкое слово,")
    print("а у прочих нет — это кандидат в 'синий/цветок', проверяемый на удержанных фолио.")

if __name__=='__main__':
    main()
