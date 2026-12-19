# -*- coding: utf-8 -*-
"""
Гипотеза: зодиакальные подписи (Lz) = счёт (дни 1..30 / градусы).
Проверяемое предсказание: если это порядковый ряд, то нимфы с одинаковым
номером в РАЗНЫХ знаках должны иметь ПОХОЖИЕ подписи (позиция k across signs),
а внутри знака подписи должны меняться систематически.
Тест: среднее внутри-позиционное сходство vs случайная перестановка.
"""
import re, json, collections, random, statistics
random.seed(3)
SRC=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ZL3b-n.txt"
locus=re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+[a-z]?)[,;]([@&+*=])(L)z>')

def strip(s):
    s=re.sub(r'<[^>]*>','',s); s=re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]',r'\1',s)
    s=re.sub(r'\{[^}]*\}','',s); s=re.sub(r'@\d+;','?',s); return s

def load_rings():
    rings=collections.OrderedDict()
    with open(SRC,encoding='utf-8') as f:
        for line in f:
            m=locus.match(line)
            if not m: continue
            folio=m.group(1)
            txt=strip(line[m.end():]).replace(',','.')
            ws=[w for w in re.split(r'[.\s]+',txt.strip()) if w and '?' not in w]
            rings.setdefault(folio,[]).extend(ws)
    return rings

def ed1(a,b):
    if a==b: return 0
    la,lb=len(a),len(b)
    if abs(la-lb)>1: return 2
    if la==lb: return sum(1 for x,y in zip(a,b) if x!=y)
    if la>lb: a,b=b,a
    i=j=0;sk=0
    while i<len(a) and j<len(b):
        if a[i]==b[j]: i+=1;j+=1
        else:
            sk+=1
            if sk>1: return 2
            j+=1
    return 1

def main():
    rings=load_rings()
    print("Зодиакальные кольца (фолио: число подписей):")
    for fo,ws in rings.items(): print(f"  {fo}: {len(ws)}")
    ringlist=[ws for ws in rings.values() if len(ws)>=10]
    # выравниваем по первым 15 позициям
    K=15
    pos=[[] for _ in range(K)]
    for ws in ringlist:
        for k in range(min(K,len(ws))): pos[k].append(ws[k])
    # внутри-позиционное сходство: доля пар с ED<=1 на одной позиции across signs
    def within_pos_sim(posarr):
        tot=0;cnt=0
        for col in posarr:
            for i in range(len(col)):
                for j in range(i+1,len(col)):
                    tot+= 1 if ed1(col[i],col[j])<=1 else 0; cnt+=1
        return tot/cnt if cnt else 0
    real=within_pos_sim(pos)
    # baseline: перемешать позиции внутри каждого кольца
    base=[]
    for _ in range(200):
        posr=[[] for _ in range(K)]
        for ws in ringlist:
            w2=ws[:K]; random.shuffle(w2)
            for k in range(len(w2)): posr[k].append(w2[k])
        base.append(within_pos_sim(posr))
    bmean=statistics.mean(base); bsd=statistics.pstdev(base)
    z=(real-bmean)/bsd if bsd else 0
    print(f"\nВнутри-позиционное сходство подписей (ED<=1) across знаков:")
    print(f"  РЕАЛЬНОЕ выравнивание по позиции: {real:.4f}")
    print(f"  Случайное (перемешка внутри кольца): {bmean:.4f} ± {bsd:.4f}")
    print(f"  z-score: {z:+.2f}")
    print("  Если ординальная гипотеза верна, real >> baseline (z сильно >0).")
    print("  z≈0 => подписи НЕ выстроены как согласованный счёт по позициям.")

if __name__=='__main__':
    main()
