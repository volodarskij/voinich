# -*- coding: utf-8 -*-
"""
Углубление: два «декоративных» канала — несут ли они СТРУКТУРУ/содержание?
 (1) Последовательность параграф-начальных ГАЛЬЮСОВ (p/t/k/f) — квартернарный канал.
     Тесты: энтропия (<2 бит?), периодичность (автокорреляция), связь с разделом/языком A/B.
 (2) Параграф-КОНЕЧНЫЕ «подписи»: обогащение редкими словами — это КОНТЕНТ или просто
     LAAFU (line-final)? Контроль: сравнить с ОБЫЧНЫМИ line-final словами (не конец параграфа).
"""
import re, os, sys, collections, math, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
SRC=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ZL3b-n.txt"
locus=re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+[a-z]?),([@+*=&~])([A-Za-z])(\d)>')
def clean(s):
    s=re.sub(r'<![^>]*>','',s); s=re.sub(r'<[^>]*>','',s)
    s=re.sub(r'\[([^\]:|]*)[:|][^\]]*\]',r'\1',s); s=re.sub(r'\{[^}]*\}','',s); s=re.sub(r'@\d+;','',s)
    return s
def sec(folio):
    n=int(re.match(r'f(\d+)',folio).group(1))
    return 'herbalA' if n<=25 else 'herbalB' if n<=66 else 'astro' if n<=73 else 'bio' if n<=84 else 'cosmo' if n<=86 else 'pharma' if n<=102 else 'recipes'
def parse():
    out=[]
    for ln in open(SRC,encoding='utf-8'):
        m=locus.match(ln)
        if not m: continue
        folio,lno,flag,_,_=m.groups()
        txt=clean(ln[m.end():])
        ws=[w for w in re.split(r'[.,\s]+',txt.strip()) if w and '?' not in w and '*' not in w and all(c in 'oeaydiklrtnqshcpfmg' for c in w)]
        if ws: out.append((folio,flag,ws))
    return out

def main():
    L=parse()
    allw=[w for _,_,ws in L for w in ws]; gen=collections.Counter(allw)
    # блоки-параграфы
    blocks=[]; cur=None; curfol=None
    for folio,flag,ws in L:
        if flag=='@':
            if cur: blocks.append((curfol,cur))
            cur=[]; curfol=folio
        if cur is None: cur=[]; curfol=folio
        cur.extend(ws)
    if cur: blocks.append((curfol,cur))
    pfirst=[(f,b[0]) for f,b in blocks if b]; plast=[b[-1] for f,b in blocks if b]

    # (1) квартернарный канал гальюсов
    GAL='ptkf'
    seq=[w[0] for f,w in pfirst if w[0] in GAL]
    print(f"Параграфов: {len(blocks)} | из них начинаются с гальюса: {len(seq)}")
    c=collections.Counter(seq); n=len(seq); H=-sum((v/n)*math.log2(v/n) for v in c.values())
    print(f"(1) ГАЛЬЮС-канал p/t/k/f: {dict(c)} | энтропия={H:.2f} бит (макс 2.0)")
    # автокорреляция: доля совпадений на лаге k
    print("    автокорреляция (доля совпадений символа с предыдущим на лаге):")
    for lag in [1,2,3,4,5]:
        match=sum(1 for i in range(len(seq)-lag) if seq[i]==seq[i+lag])/(len(seq)-lag)
        print(f"      лаг {lag}: {match:.3f} (случайно ~{sum((v/n)**2 for v in c.values()):.3f})")
    # связь с разделом: распределение гальюсов по разделам
    bysec=collections.defaultdict(collections.Counter)
    for (f,w) in pfirst:
        if w[0] in GAL: bysec[sec(f)][w[0]]+=1
    print("    гальюс по разделам (несёт ли раздел свой маркер?):")
    for s,cc in bysec.items():
        tot=sum(cc.values()); print(f"      {s:9s}: "+" ".join(f"{g}={cc[g]/tot:.0%}" for g in GAL))

    # (2) конечные подписи: контент или LAAFU?
    # обычные line-final слова (последнее слово КАЖДОЙ строки), НЕ обязательно конец параграфа
    line_final=[ws[-1] for _,_,ws in L if ws]
    def rare_rate(seq): return sum(1 for w in seq if gen[w]<=3)/len(seq)
    print(f"\n(2) редкие слова (<=3x):")
    print(f"    параграф-КОНЕЧНЫЕ (подписи): {rare_rate(plast)*100:.0f}%")
    print(f"    обычные line-final:          {rare_rate(line_final)*100:.0f}%")
    print(f"    все слова (базлайн):         {rare_rate(allw)*100:.0f}%")
    print(f"    -> если параграф-конечные >> line-final, подпись = отдельный канал (не LAAFU).")
    # длина подписей vs обычных
    print(f"    ср.длина подписей={sum(len(w) for w in plast)/len(plast):.2f} vs line-final={sum(len(w) for w in line_final)/len(line_final):.2f} vs все={sum(len(w) for w in allw)/len(allw):.2f}")

if __name__=='__main__':
    main()
