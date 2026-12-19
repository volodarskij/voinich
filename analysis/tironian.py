# -*- coding: utf-8 -*-
"""
Гипотеза: Войнич = латынь в тиронианской скорописи (сокращения/суспензии).
Виселицы и суффиксальные глифы = стандартные бревиграфы XV в.
Разворачиваем EVA-единицы в латинские фрагменты, проверяем на латинскость
(триграммный скор + доля валидных латинских окончаний) vs случайная таблица.
"""
import re, math, collections, os, random, json
random.seed(1)
from verify_lang import clean, LM
from subsolver import tri_logp_avg
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

# гипотетическая таблица бревиграфов (историко-правдоподобная)
EXP=[('qo','qu'),('q','qu'),('cth','con'),('ckh','per'),('cph','pro'),('cfh','pre'),
     ('ch','c'),('sh','s'),('eedy','etur'),('edy','tur'),('eey','eus'),('dy','tus'),
     ('aiin','ium'),('ain','am'),('iin','um'),('in','n'),('ol','orum'),('or','oris'),
     ('al','alis'),('ar','aris'),('ok','oc'),('ot','ot'),('ee','e'),('ey','ei'),
     ('k','t'),('t','t'),('p','p'),('f','f'),('d','d'),('l','l'),('r','r'),('s','s'),
     ('y','us'),('o','o'),('e','e'),('a','a'),('i','i'),('n','n'),('m','m')]
EXP=sorted(EXP,key=lambda x:-len(x[0]))
LAT_ENDINGS=('us','um','is','em','er','or','ur','tur','ium','arum','orum','ibus',
             'ae','os','as','es','it','at','ent','unt','o','a','e','i','am','tus')

def expand(w, table):
    out='';i=0
    while i<len(w):
        for a,b in table:
            if w.startswith(a,i): out+=b;i+=len(a);break
        else: out+=w[i];i+=1
    return out

def main():
    d=json.load(open(CORPUS,encoding='utf-8'))
    toks=[w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w]
    raw=open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read()
    c=clean(raw); c=c[len(c)//10:len(c)//10+300000]; lm=LM(c,3)
    selfsc=tri_logp_avg(lm,c[:15000])

    # реальная таблица
    dec=[expand(w,EXP) for w in toks[:8000]]
    s=' '.join(dec); s=re.sub(r'[^a-z ]','',s)
    sc=tri_logp_avg(lm,s[:20000])
    endok=sum(1 for w in dec if w.endswith(LAT_ENDINGS))/len(dec)

    # контроль: случайные таблицы того же вида
    base_sc=[]; base_end=[]
    keys=[a for a,_ in EXP]; vals=[b for _,b in EXP]
    for _ in range(30):
        vv=vals[:]; random.shuffle(vv)
        tb=sorted(zip(keys,vv),key=lambda x:-len(x[0]))
        dd=[expand(w,tb) for w in toks[:4000]]
        ss=re.sub(r'[^a-z ]','',' '.join(dd))
        base_sc.append(tri_logp_avg(lm,ss[:15000]))
        base_end.append(sum(1 for w in dd if w.endswith(LAT_ENDINGS))/len(dd))
    import statistics
    bm=statistics.mean(base_sc); bs=statistics.pstdev(base_sc)
    bem=statistics.mean(base_end)
    print("=== Тиронианская гипотеза (Войнич -> латынь через бревиграфы) ===")
    print(f"Пример: qokeedy->{expand('qokeedy',EXP)}, chedy->{expand('chedy',EXP)}, "
          f"daiin->{expand('daiin',EXP)}, qokaiin->{expand('qokaiin',EXP)}")
    print(f"Латынь-триграмм скор: реальная таблица {sc:.2f} | цель(латынь) {selfsc:.2f} | "
          f"случайные таблицы {bm:.2f}±{bs:.2f}")
    print(f"Доля 'валидных лат. окончаний': реальная {endok:.2%} | случайные {bem:.2%}")
    z=(sc-bm)/bs if bs else 0
    print(f"z(скор над случайными таблицами)={z:+.2f}  "
          f"{'<<< СИГНАЛ' if z>4 and sc>selfsc-0.6 else '— нет сигнала (таблица не лучше случайной / не латынь)'}")

if __name__=='__main__':
    main()
