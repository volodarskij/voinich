# -*- coding: utf-8 -*-
"""
ЧТО ВСЕ СЧИТАЮТ ДЕКОРОМ (совет критика): гальюс/параграф-начальные глифы и параграф-КОНЕЧНЫЕ
«подписи» (справа-выключенные слова, «как имя автора» — прим. ZL к f1r) могут быть ОТДЕЛЬНЫМ
каналом (акростих/индекс/ключ/нуль-шифр). Извлекаем их и проверяем на СТРУКТУРУ:
 - параграф-начальные первые глифы: рестрикт-алфавит? повтор/периодичность (ключ)? язык-подобны?
 - параграф-конечные слова: отличны ли от бегущего текста (отдельный лексикон = отдельный канал)?
Сравнение с нулём (случайные слова/глифы того же числа).
"""
import re, os, sys, collections, math, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
SRC=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ZL3b-n.txt"
locus=re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+[a-z]?),([@+*=&~])([A-Za-z])(\d)>')

def clean(s):
    s=re.sub(r'<![^>]*>','',s); s=re.sub(r'<%>|<\$>|<->|<~>','',s)
    s=re.sub(r'<[^>]*>','',s)
    s=re.sub(r'\[([^\]:|]*)[:|][^\]]*\]',r'\1',s)  # [a:b]->a
    s=re.sub(r'\{[^}]*\}','',s); s=re.sub(r'@\d+;','',s)
    return s

def parse():
    lines=[]  # (folio, line, flag, words)
    for ln in open(SRC,encoding='utf-8'):
        m=locus.match(ln)
        if not m: continue
        folio,lno,flag,_,_=m.groups()
        txt=clean(ln[m.end():])
        ws=[w for w in re.split(r'[.,\s]+',txt.strip()) if w and '?' not in w and '*' not in w
            and all(c in 'oeaydiklrtnqshcpfmg' for c in w)]
        if ws: lines.append((folio,lno,flag,ws))
    return lines

def para_units(lines):
    """параграф-начальные (флаг @) и параграф-конечные слова."""
    para_first=[]; para_last=[]; cur=None
    blocks=[]
    for folio,lno,flag,ws in lines:
        if flag=='@':               # новый параграф
            if cur: blocks.append(cur)
            cur=[]
        if cur is None: cur=[]
        cur.extend(ws)
    if cur: blocks.append(cur)
    for b in blocks:
        if b: para_first.append(b[0]); para_last.append(b[-1])
    return para_first, para_last, blocks

def line_first(lines): return [ws[0] for *_,ws in lines if ws]

def entropy(seq):
    c=collections.Counter(seq); n=len(seq)
    return -sum((v/n)*math.log2(v/n) for v in c.values())

def analyze(name, seq, allwords):
    n=len(seq); types=len(set(seq)); H=entropy(seq)
    fg=collections.Counter(w[0] for w in seq)
    # нуль: случайные слова из корпуса
    randseq=[random.choice(allwords) for _ in range(n)]
    Hr=entropy(randseq)
    print(f"\n=== {name} (n={n}) ===")
    print(f"  типов={types} TT={types/n:.3f} | энтропия слова={H:.2f} (случайно {Hr:.2f})")
    print(f"  топ первых глифов: {dict(fg.most_common(6))}")
    print(f"  топ слов: {[w for w,_ in collections.Counter(seq).most_common(8)]}")
    return H, fg

def main():
    lines=parse()
    allw=[w for *_,ws in lines for w in ws]
    pf, pl, blocks = para_units(lines)
    lf = line_first(lines)
    print(f"Строк: {len(lines)} | параграфов: {len(blocks)} | слов всего: {len(allw)}")

    # 1) параграф-начальные первые глифы — рестрикт-алфавит? ключ?
    Hpf,fgpf = analyze("Параграф-НАЧАЛЬНЫЕ слова", pf, allw)
    # периодичность первого глифа (ключ-подобная)?
    seqg=[w[0] for w in pf]
    print("  последовательность первых глифов параграфов:")
    print("   ", ''.join(seqg))

    # 2) параграф-конечные «подписи»
    Hpl,fgpl = analyze("Параграф-КОНЕЧНЫЕ слова (подписи)", pl, allw)
    # отличается ли лексикон конечных от общего?
    endset=collections.Counter(pl); gen=collections.Counter(allw)
    # доля конечных слов, редких в общем тексте
    rare=sum(1 for w in pl if gen[w]<=3)/len(pl)
    print(f"  доля 'подписей', редких в тексте (<=3×): {rare*100:.0f}%  (случайно ~{sum(1 for w in random.sample(allw,len(pl)) if gen[w]<=3)/len(pl)*100:.0f}%)")

    # 3) строк-начальные глифы — известный LAAFU, но есть ли ПЕРИОДИЧНОСТЬ (ключ по строкам)?
    Hlf,fglf = analyze("Строк-НАЧАЛЬНЫЕ слова", lf, allw)

    print("\nЧТЕНИЕ:")
    print("  - Если параграф-начальные глифы дают НИЗКУЮ энтропию/периодичность и рестрикт-алфавит,")
    print("    сильно ниже случайного — это структурный/ключевой канал, не текст.")
    print("  - Если параграф-конечные 'подписи' — отдельный редкий лексикон (много редких слов),")
    print("    это отдельный канал (имена/колофоны/ключи), достойный отдельной дешифровки.")
    print("  - Иначе инициали/концовки — часть того же порождающего процесса (не отдельный канал).")

if __name__=='__main__':
    main()
