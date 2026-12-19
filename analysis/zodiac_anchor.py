# -*- coding: utf-8 -*-
"""
ОХОТА НА ЯКОРЬ в зодиаке (известная внешняя структура: 12 знаков, порядок, месяцы).
Извлекаем Lz-подписи по фолио(знаку) в порядке. Ищем:
 1) позиционно-устойчивые подписи (одинаковая подпись на одной позиции в разных знаках) — структурный якорь;
 2) знак-специфичный словарь (каждый знак свой набор) — тематический якорь;
 3) календарную непрерывность: соседние месяцы делят больше словаря, чем далёкие.
"""
import re, json, collections, itertools, statistics, random
random.seed(0)
SRC=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ZL3b-n.txt"
locus=re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+[a-z]?)[,;]([@&+*=])(L)z>')
# известный порядок знаков (месяцы) по фолио
SIGN_ORDER=['f70v2','f70v1','f71r','f71v','f72r1','f72r2','f72r3','f72v3','f72v2','f72v1','f73r','f73v']
SIGN_NAME={'f70v2':'Pisces/Mar','f70v1':'Aries/Apr','f71r':'Aries2','f71v':'Taurus/May',
 'f72r1':'Taurus2','f72r2':'Gemini/Jun','f72r3':'Cancer/Jul','f72v3':'Leo/Aug',
 'f72v2':'Virgo/Sep','f72v1':'Libra/Oct','f73r':'Scorpio/Nov','f73v':'Sagitt/Dec'}
def strip(s):
    s=re.sub(r'<[^>]*>','',s);s=re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]',r'\1',s)
    s=re.sub(r'\{[^}]*\}','',s);s=re.sub(r'@\d+;','?',s);return s
def load():
    rings=collections.defaultdict(list)
    for line in open(SRC,encoding='utf-8'):
        m=locus.match(line)
        if not m: continue
        fo=m.group(1); txt=strip(line[m.end():]).replace(',','.')
        for w in re.split(r'[.\s]+',txt.strip()):
            if w and '?' not in w: rings[fo].append(w)
    return rings
def main():
    rings=load()
    signs=[fo for fo in SIGN_ORDER if fo in rings]
    print("Знаки и число подписей:")
    for fo in signs: print(f"  {SIGN_NAME[fo]:14s} ({fo}): {len(rings[fo])}")
    # 1) позиционно-устойчивые подписи: для позиции k, повторяется ли слово across знаков?
    print("\n1) Позиционно-устойчивые подписи (одно слово на позиции k в >=3 знаках):")
    found=False
    K=max(len(rings[fo]) for fo in signs)
    for k in range(min(K,30)):
        col=[rings[fo][k] for fo in signs if k<len(rings[fo])]
        cnt=collections.Counter(col)
        top,n=cnt.most_common(1)[0]
        if n>=3: print(f"   позиция {k}: '{top}' в {n} знаках"); found=True
    if not found: print("   нет (ни одно слово не держит позицию across знаков)")
    # 2) знак-специфичный словарь: доля уникальных для знака слов
    print("\n2) Знак-специфичный словарь:")
    allw=collections.Counter(w for fo in signs for w in rings[fo])
    for fo in signs:
        uniq=sum(1 for w in set(rings[fo]) if allw[w]==sum(1 for x in rings[fo] if x==w))
        print(f"   {SIGN_NAME[fo]:14s}: {len(set(rings[fo]))} типов, уник.для знака {uniq}")
    # 3) календарная непрерывность: Jaccard соседних vs далёких знаков
    def jac(a,b):
        sa,sb=set(rings[a]),set(rings[b]); u=len(sa|sb); return len(sa&sb)/u if u else 0
    adj=[jac(signs[i],signs[i+1]) for i in range(len(signs)-1)]
    far=[jac(signs[i],signs[j]) for i in range(len(signs)) for j in range(len(signs)) if abs(i-j)>=5]
    print(f"\n3) Календарная непрерывность (Jaccard словаря):")
    print(f"   соседние знаки: {statistics.mean(adj):.3f} | далёкие (>=5 апарт): {statistics.mean(far):.3f}")
    print(f"   {'>> соседи ближе => календарная структура (якорь!)' if statistics.mean(adj)>statistics.mean(far)*1.4 else '   нет непрерывности'}")

if __name__=='__main__':
    main()
