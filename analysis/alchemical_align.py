# -*- coding: utf-8 -*-
"""
АЛХИМИЧЕСКИЙ ТРАВНИК (Segre Rutz, 98 растений, фикс. порядок; Beasley 2025 связывает с Voynich
Herbal A). Ранее «фальсифицирован» по признаку (нет зооморф. корней), но ВЫРАВНИВАНИЕ ПОРЯДКА
не проверяли. Тест повторяющихся названий: если Войнич Herbal A копирует этот травник ПО ПОРЯДКУ,
то войничские фолио, попавшие на ПОВТОРНЫЕ названия (Lunaria=69,79,86; Antolla=1,24,25; Angalles=
13,39; Pionia/Pionica=64,96; Consolida=97,98), должны делить общее СЛОВО (название растения).

Метод: гербарные фолио (Currier A) по порядку -> 1:1 с 98 названиями. Для каждой группы повторного
названия — есть ли общее редкое слово? Нуль — случайные группы того же размера. (Грубое 1:1; уточнится
привязкой Beasley, но повторы-названия дают проверяемое предсказание уже сейчас.)
"""
import os, sys, json, collections, random, re
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')

ALCH=["Antolla_minor","Bortines","Torogas","Nigras","Stellaria","Bonifatia","Betonega","Instanutia",
"Canalaritas_romana","Rena","Triacho","Bososilles","Angalles","Toros","Grancia","Tortorollis",
"Lingua_cornena","Trifolio","Ariola","Superna","Faba_inversa","Paris","Ciloga","Antollas",
"Antolla_lupanas","Cofflesanas","Canceallis","Toffanas","Brancha_lupina","Salsifica","Sabastrela",
"Amorsu_serpentis","Teodorixe","Lucea","Ditimo_bianco","Riquilizie","Illocharias","Folleas","Angalles",
"Luza_mandragora","Illiloris","Tilles","Paroiscas","Corborelis","Cipolla_marina","Palma_Christi",
"Bazea_minor","Folio","Rigogolla","Pane_porcino","Artetica_montaria","Mulla_campana","Zinzana",
"Oculus_Domini","Sancta_Maria","Lunaria_greca","Capalias","Nascurso","Belletolis","Metries","Ystatoris",
"Polexinas","Serpentina","Pionica","Ruga_salvatica","Caspetres","Brancha","Spigonarda","Lunaria",
"Rigano","Sigillo_de_Santa_Maria","Rapillis","Bustania","Forus","Capalarices","Luminellas","Ruschasia",
"Scudaria","Lunaria","Tunegi","Lactica","Barbaria","Tura","Gerbia","Bruza","Lunaria_tertia","Attillia",
"Victoria","Rondella","Genesiana","Fiorina","Capillaria","Giralia","Gratilia","Granelaria","Pionia",
"Consolida_major","Consolida_minor"]

def base(n):  # базовое имя для группировки повторов
    return n.split('_')[0]

def herbal_A_folios(fw, lang):
    def num(fo):
        m=re.match(r'f(\d+)',fo); return int(m.group(1)) if m else 999
    fol=[fo for fo in fw if num(fo)<=57 and lang.get(fo)=='A' and len(fw[fo])>=3]
    # порядок: по номеру фолио и стороне r<v
    def key(fo):
        m=re.match(r'f(\d+)([rv])(\d?)',fo); return (int(m.group(1)), 0 if m.group(2)=='r' else 1, m.group(3))
    return sorted(fol, key=key)

def main():
    d=json.load(open(CORPUS,encoding='utf-8'))
    fw=collections.defaultdict(set); lang={}; lv=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        fo=ln['folio']; lv[fo][ln.get('lang')]+=1
        for w in ln['words']:
            if w and all(c in EVA for c in w): fw[fo].add(w)
    for fo,c in lv.items(): lang[fo]=c.most_common(1)[0][0]
    Afol=herbal_A_folios(fw,lang)
    print(f"Гербарных фолио Currier A по порядку: {len(Afol)}")
    print(f"Первые 16: {Afol[:16]}\n")
    # 1:1 назначение
    assign={Afol[i]: ALCH[i] for i in range(min(len(Afol),len(ALCH)))}
    # частота слова по A-фолио
    dfreq=collections.Counter()
    for fo in assign:
        for w in fw[fo]: dfreq[w]+=1
    # группы повторных базовых названий
    byname=collections.defaultdict(list)
    for fo,nm in assign.items(): byname[base(nm)].append(fo)
    reps={k:v for k,v in byname.items() if len(v)>=2}
    print(f"Повторные названия среди назначенных: {[(k,len(v)) for k,v in reps.items()]}\n")
    herbal=list(assign.keys())
    for nm,folios in reps.items():
        common=set.intersection(*[fw[fo] for fo in folios])
        if not common:
            print(f"{nm} {folios}: общих слов НЕТ"); continue
        cand=sorted(common, key=lambda w:dfreq[w])
        w=cand[0]; df=dfreq[w]
        # нуль
        k=len(folios); hits=0; N=3000
        for _ in range(N):
            grp=random.sample(herbal,k)
            cm=set.intersection(*[fw[fo] for fo in grp])
            if any(dfreq[x]<=df for x in cm): hits+=1
        p=hits/N
        print(f"{nm} {folios}: общих={len(common)}, лучший редкий '{w}' (в {df} A-фолио), нуль p={p:.3f}"
              +("  ⭐ЗНАЧИМО" if p<0.02 else ""))
    print("\nВердикт: если группа повторного названия делит РЕДКОЕ слово с p<0.02 — якорь код→название.")
    print("(Грубое 1:1; при выравнивании Beasley уточнить сдвиг. Повторы-названия — сильный тест порядка.)")

if __name__=='__main__':
    main()
