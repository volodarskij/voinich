# -*- coding: utf-8 -*-
"""
РАЗГОН гипотезы «осмысленный ПОВТОРЯЮЩИЙСЯ текст» (рецепты/травник/литания — жанр рукописи).
v5/НАХОДКА держится на том, что открытый текст сам повторяющийся. Прямой тест:
повторяет ли Войнич многословные ФРАЗЫ дословно? Реальный структурный текст (рецепты,
«возьми X, вскипяти Y») повторяет n-граммы слов; чистое локальное порождение — почти нет.
Сравнение на РАВНОМ размере: Войнич | Naibbe(шифр реальной латыни) | латынь | генератор | шафл.
Метрика: доля повторных n-грамм слов (тип встречается >=2 раза) и самая длинная повторная фраза.
"""
import os, sys, json, collections, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
sys.path.insert(0, os.path.join(BASE,"analysis"))
from gen_battery import load, generate, toks
NAIBBE=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad\naibbe-cipher\encrypted\nathist_output_ciphertext_respaced.txt"

def voy_seq(): return toks(load())
def naibbe_seq():
    raw=open(NAIBBE,encoding='utf-8').read()
    return [w for w in raw.split() if w and '?' not in w]
def latin_seq(n):
    import re,unicodedata
    raw=open(os.path.join(BASE,"data","ref","latin.txt"),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    return [w for w in re.sub(r'[^a-z ]',' ',t).split() if w][:n]

def repeat_stats(seq, ns=(2,3,4,5)):
    out={}
    for n in ns:
        grams=collections.Counter(tuple(seq[i:i+n]) for i in range(len(seq)-n+1))
        total=sum(grams.values()); rep_types=sum(1 for c in grams.values() if c>=2)
        rep_tokens=sum(c for c in grams.values() if c>=2)
        out[n]=(rep_types, rep_tokens/total if total else 0, max(grams.values()) if grams else 0)
    return out

def longest_repeat(seq, cap=40):
    """самая длинная дословно повторяющаяся фраза (грубо, до cap слов)."""
    best=0; sample=None
    for n in range(2,cap):
        seen=set(); found=False
        for i in range(len(seq)-n+1):
            g=tuple(seq[i:i+n])
            if g in seen: best=n; sample=g; found=True; break
            seen.add(g)
        if not found: break
    return best, sample

def main():
    voy=voy_seq(); N=len(voy)
    corpora={
        'ВОЙНИЧ': voy,
        'Naibbe (шифр латыни)': naibbe_seq()[:N],
        'латынь (реальная)': latin_seq(N),
        'генератор Тимма': toks(generate(load()))[:N],
    }
    sh=voy[:]; random.shuffle(sh); corpora['перемешанный Войнич']=sh
    print(f"Равный размер: до {N} токенов\n")
    print(f"{'корпус':22s} | {'повт.2-гр%':>10} {'повт.3-гр%':>10} {'повт.4-гр%':>10} | {'длин.фраза':>10}")
    print("-"*76)
    for name,seq in corpora.items():
        st=repeat_stats(seq); lr,samp=longest_repeat(seq)
        r2=st[2][1]*100; r3=st[3][1]*100; r4=st[4][1]*100
        print(f"{name:22s} | {r2:9.1f}% {r3:9.1f}% {r4:9.1f}% | {lr:>6} слов")
    print()
    # показать примеры повторных фраз Войнича
    print("Примеры повторных 3-грамм Войнича (топ по частоте):")
    g3=collections.Counter(tuple(voy[i:i+3]) for i in range(len(voy)-2))
    for g,c in g3.most_common(8):
        print(f"   {c}× : {' '.join(g)}")
    lr,samp=longest_repeat(voy)
    print(f"\nСамая длинная дословно повторяющаяся фраза Войнича: {lr} слов")
    if samp: print(f"   -> {' '.join(samp)}")
    print()
    print("ЧТЕНИЕ: если Войнич повторяет фразы КАК латынь/Naibbe (>> генератора/шафла) —")
    print("это структурный повторяющийся текст (довод за осмысленный жанр рецептов/литании).")
    print("Если КАК генератор/шафл — дословных фраз нет, 'повторяющийся текст' не подтверждён.")

if __name__=='__main__':
    main()
