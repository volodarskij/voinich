# -*- coding: utf-8 -*-
"""
Судья по ДОЛЕ РЕАЛЬНЫХ СЛОВ (правильный дискриминатор вместо триграмм).
Пере-оцениваем: тиронианское разворачивание и абджад — дают ли они настоящие
латинские/языковые слова, или латинообразный шум?
Контроль-потолок: зашифрованная латынь, декодированная верным ключом.
"""
import re, os, collections, unicodedata, random, math
random.seed(0)
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"

def dictionary(name):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    words=set(re.findall(r'[a-z]+',t))
    return words

def realfrac(tokens, D, minlen=2):
    toks=[w for w in tokens if len(w)>=minlen]
    if not toks: return 0,0
    ok=sum(1 for w in toks if w in D)
    return ok/len(toks), len(toks)

# ---- тиронианское ----
def judge_tironian():
    from tironian import EXP, expand
    import json
    d=json.load(open(r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json",encoding='utf-8'))
    toks=[w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w]
    dec=[expand(w,EXP) for w in toks]
    dec=[re.sub(r'[^a-z]','',w) for w in dec]
    D=dictionary('latin')
    rf,n=realfrac(dec,D)
    # потолок: доля реальных слов в самой латыни; пол: случайные буквенные строки той же длины
    latin_toks=open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read()
    lt=re.findall(r'[a-z]+',unicodedata.normalize('NFKD',latin_toks.lower()))
    ceil,_=realfrac(lt[:8000],D)
    lens=[len(w) for w in dec if w]
    rnd=[''.join(random.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(random.choice(lens))) for _ in range(4000)]
    floor,_=realfrac(rnd,D)
    print(f"ТИРОНИАНСКОЕ: доля реальных лат.слов = {rf:.1%} (n={n})")
    print(f"  потолок (сама латынь) {ceil:.1%} | пол (случайные строки) {floor:.1%}")
    print(f"  вердикт: {'СИГНАЛ — настоящие слова!' if rf>0.35 else 'шум (латинообразный, не слова)'}")
    print(f"  примеры: {dec[:10]}")

# ---- контроль: зашифрованная латынь верным ключом = 100% ----
def control():
    D=dictionary('latin')
    lt=re.findall(r'[a-z]+',unicodedata.normalize('NFKD',
        open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read().lower()))
    rf,_=realfrac(lt[:5000],D)
    print(f"КОНТРОЛЬ (латынь под своим словарём): {rf:.1%} (должно быть ~100%)")

if __name__=='__main__':
    control(); print(); judge_tironian()
