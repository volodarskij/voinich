# -*- coding: utf-8 -*-
"""
Колонки одиночных глифов (f66r.M, f49v.L, f76r.L, f57v.R2) — структурированный КЛЮЧ автора
или обычный текстовый материал (pen-trials/список)? Ключ был бы статистически ОСОБЫМ:
 - иной частотный профиль глифов, чем бегущий текст (спец-набор), ИЛИ
 - порядок = осмысленный (частотный ранг / перестановка полного алфавита без повторов).
Обычный материал = профиль как у текста + повторы частых глифов.

Тест: (1) повторяемость (перестановка-алфавит НЕ имеет повторов; список/текст — имеет);
(2) JS-дивергенция профиля колонки от профиля бегущего текста (0=как текст => не спец-ключ);
(3) покрытие: сколько уникальных глифов из полного инвентаря (алфавит-ключ ~полный).
"""
import os, sys, json, collections, math
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
def utok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out

# колонки (по данным агента, нечитаемые '*' убраны)
COLS={
 'f66r.M':['y','o','s','sh','y','d','o','f','x','air','d','sh','y','f','f','y','o','d','r','f','c','r','x','t','o','l','r','t','o','x','p','d'],
 'f49v.L':['f','o','r','y','e','k','s','p','o','y','e','p','o','y','e','d','y','s','k','y'],
 'f76r.L':['s','d','q','s','o','l','k','r','s'],
 'f57v.R2':['o','l','d','r','v','x','k','m','f','t','r','y','c'],  # базовый блок (спорн. символы)
}

def profile(units):
    c=collections.Counter(units); n=sum(c.values())
    return {k:v/n for k,v in c.items()}, c

def js(p,q):
    keys=set(p)|set(q); M={k:(p.get(k,0)+q.get(k,0))/2 for k in keys}
    def kl(a): return sum(a[k]*math.log2(a[k]/M[k]) for k in keys if a.get(k,0)>0)
    return (kl(p)+kl(q))/2

def main():
    d=json.load(open(CORPUS,encoding='utf-8'))
    txt=[u for ln in d['lines'] for w in ln['words'] if w and all(c in EVA for c in w) for u in utok(w)]
    tp,_=profile(txt)
    print(f"Бегущий текст: {len(set(txt))} типов глифов\n")
    print(f"{'колонка':10s} {'длина':>5s} {'уник':>5s} {'повторы':>8s} {'JS от текста':>12s}  вердикт")
    for name,col in COLS.items():
        c=collections.Counter(col); n=len(col); uniq=len(c)
        reps=sum(v-1 for v in c.values())  # число повторов
        cp,_=profile(col)
        j=js(cp,tp)
        # алфавит-ключ: мало повторов, много уникальных, покрывает инвентарь
        verdict=""
        if reps==0 and uniq>=15: verdict="возможен алфавит-ключ (перестановка)"
        elif j<0.15: verdict="профиль КАК У ТЕКСТА => обычный материал/pen-trials"
        else: verdict="спец-набор?"
        print(f"{name:10s} {n:5d} {uniq:5d} {reps:8d} {j:12.3f}  {verdict}")
    print("\nВердикт: если у всех колонок много повторов частых глифов И JS от текста мала —")
    print("это НЕ структурированный ключ-алфавит, а вертикально записанные обычные глифы")
    print("(перо-пробы/список/декор). Ключ автора требовал бы перестановки без повторов или спец-набора.")

if __name__=='__main__':
    main()
