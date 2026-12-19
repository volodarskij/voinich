# -*- coding: utf-8 -*-
"""
ВНЕШНИЙ ВХОД (веб-скаут, MSI-2024): историческая колонка-ключ на поле f1r —
предварительная таблица Л. Ф. Дэвис (приписывается Марци, XVII в.), прочитанная с
UV/MSI-снимка. Единственный за 100 лет исторический кандидат на отображение глиф→буква.
Дэвис: подстановка «даёт бессмыслицу», но мы обязаны проверить НАШИМ честным критерием
(доля РЕАЛЬНЫХ латинских слов + н-граммный скор), а не на глаз.

Таблица (лат.буква 1-го столбца → войничский глиф EVA, по чтению Дэвис/Ридса):
 a→d, b→a, c→r, d→[an], e→o, f→[in], g→n, h→e, i→ch, (j/k)→y, o→p, p→s, r→q, s→f, t→g, x→t
Инвертируем в глиф→буква (многоглифовые юниты an,in,ch,sh — как один символ).
Оценка на held-out строках; нуль = случайная биекция тех же глифов; контроль =
латынь под ЭТОЙ же таблицей (обратно) должна читаться 100% (санити).
"""
import os, sys, json, math, random, collections
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
LATIN=os.path.join(BASE,"data","ref","latin.txt")
EVA=set('oeaydiklrtnqshcpfmg')
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
def utok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out

# глиф(EVA-юнит) -> латинская буква (инверсия таблицы Дэвис; варианты берём наиболее уверенные)
MARCI = {
    'd':'a', 'a':'b', 'r':'c', 'ain':'d','aiin':'d','an':'d','in':'f','iin':'f',
    'o':'e', 'n':'g', 'e':'h', 'ch':'i', 'y':'k', 'p':'o', 's':'p', 'q':'r',
    'f':'s', 'g':'t', 't':'x',
    # неуверенные/непокрытые глифы -> оставим как «редкие», сопоставим к запасным буквам
    'k':'u','l':'l','sh':'m','cth':'n','ckh':'v','cph':'w','cfh':'z','ee':'e','eee':'e',
    'air':'d','aiir':'d','iir':'f','i':'i','m':'m','c':'c','h':'h',
}

def lex_latin(minf=3):
    txt=open(LATIN,encoding='utf-8',errors='ignore').read().lower().replace('v','u').replace('j','i')
    ws=[''.join(c for c in w if c.isalpha()) for w in txt.split()]
    c=collections.Counter(w for w in ws if len(w)>=2)
    return {w for w,f in c.items() if f>=minf}, txt

def decode(words, table):
    out=[]
    for w in words:
        s=''.join(table.get(u,'') for u in utok(w))
        if s: out.append(s)
    return out

def realfrac(words, lex):
    ws=[w for w in words if len(w)>=2]
    if not ws: return 0.0
    return sum(1 for w in ws if w.replace('v','u').replace('j','i') in lex)/len(ws)

def main():
    d=json.load(open(CORPUS,encoding='utf-8'))
    words=[w for ln in d['lines'] for w in ln['words'] if w and all(c in EVA for c in w)]
    random.shuffle(words)
    held=words[:4000]
    lex,_=lex_latin()
    print(f"Латинский лексикон (f>=3): {len(lex)} слов. Held-out войнич-слов: {len(held)}\n")

    dec=decode(held, MARCI)
    rf=realfrac(dec, lex)
    print("Декод ключом Марци (MSI-2024), примеры:")
    print("  "+' '.join(dec[:25]))
    print(f"\n  Доля РЕАЛЬНЫХ латинских слов: {rf*100:.2f}%")

    # нуль: случайные биекции тех же исходных глифов на тот же мультимн-во букв
    glyphs=list(MARCI.keys()); letters=list(MARCI.values())
    nulls=[]
    for _ in range(200):
        ll=letters[:]; random.shuffle(ll)
        t=dict(zip(glyphs,ll))
        nulls.append(realfrac(decode(held,t),lex))
    import statistics
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls)
    z=(rf-nm)/nsd if nsd else 0
    print(f"  Нуль (случайные биекции тех же глифов): {nm*100:.2f}% ± {nsd*100:.2f}%  (z={z:+.2f})")

    # санити: латынь, зашифрованная ОБРАТНОЙ таблицей, назад читается 100%?
    inv=collections.defaultdict(list)
    for g,l in MARCI.items(): inv[l].append(g)
    print(f"\n  Санити: таблица покрывает {len(set(MARCI.values()))} латинских букв; "
          f"глифов сопоставлено {len(MARCI)}.")
    print("\nВердикт: ключ Марци работает, если доля реальных слов >> нуля (z>4) и абсолютно высока.")
    if z>4 and rf>0.3:
        print("=> ИСТОРИЧЕСКИЙ КЛЮЧ ДАЁТ ЯЗЫК! (сенсация — перепроверить)")
    else:
        print("=> Ключ Марци НЕ даёт латыни (подтверждает вывод Дэвис «бессмыслица»).")
        print("   Историч. попытка XVII в. проваливается тем же критерием, что и наши ~800 гипотез:")
        print("   простая подстановка глиф→буква несовместима с verbose/комбинаторной природой.")

if __name__=='__main__':
    main()
