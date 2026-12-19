# -*- coding: utf-8 -*-
"""
НОВЫЙ ПОДХОД (рекомендация эксперта): пробелы Войнича = границы ФРАГМЕНТОВ слов, не слов.
Склеиваем поток глифов, отображаем глиф->буква (гомофонно допустимо), и оптимизируем
ГЛОБАЛЬНОЕ ПОКРЫТИЕ потока реальными словами (DP-сегментация против словаря),
взвешенное по длине слова. Held-out на второй половине.
Это глобальный связно-текстовый объектив -> устойчив к пословным ложным хитам.
"""
import re, os, json, collections, random, unicodedata
random.seed(0)
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
MULTI=['cth','ckh','cph','cfh','ch','sh']
def units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i):o.append(m);i+=len(m);break
        else:o.append(w[i]);i+=1
    return o
def glyph_stream():
    d=json.load(open(CORPUS,encoding='utf-8'))
    s=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            s.extend(units(w))   # склеиваем БЕЗ пробелов -> фрагменты сливаются
    return s
def latin_lex():
    t=unicodedata.normalize('NFKD',open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read().lower())
    W=collections.Counter(w for w in re.findall(r'[a-z]+',t) if 2<=len(w)<=12)
    return set(w for w,c in W.items() if c>=2)  # слова, встретившиеся >=2 раз
def coverage(letters, lex, maxw=12):
    """DP: макс. доля символов, покрытая реальными словами (взвеш. длиной^1.5)."""
    n=len(letters); dp=[0.0]*(n+1)
    for i in range(1,n+1):
        dp[i]=dp[i-1]  # пропуск символа (не в слове)
        for L in range(2,min(maxw,i)+1):
            w=letters[i-L:i]
            if w in lex:
                val=dp[i-L]+L**1.5
                if val>dp[i]: dp[i]=val
    return dp[n]/ (n)  # нормируем
def decode(stream, mp): return ''.join(mp.get(u,'') for u in stream)
def main():
    stream=glyph_stream()
    alpha=sorted(set(stream))
    lex=latin_lex()
    print(f"Глифов в потоке: {len(stream)} | единиц {len(alpha)} | латинских слов в лексиконе {len(lex)}")
    train=stream[:6000]; test=stream[6000:11000]
    pool=list('abcdefghijklmnopqrstuvwxyz'); best=-1;bm=None
    for r in range(4):
        random.shuffle(pool); mp={u:pool[i%26] for i,u in enumerate(alpha)}
        s=coverage(decode(train,mp),lex)
        for _ in range(1200):
            a,b=random.sample(alpha,2); mp[a],mp[b]=mp[b],mp[a]
            n=coverage(decode(train,mp),lex)
            if n>=s: s=n
            else: mp[a],mp[b]=mp[b],mp[a]
        if s>best: best=s;bm=dict(mp)
    ho=coverage(decode(test,bm),lex)
    # baseline: случайные отображения на held-out
    base=[coverage(decode(test[:3000],{u:random.choice('abcdefghijklmnopqrstuvwxyz') for u in alpha}),lex) for _ in range(8)]
    import statistics; bl=statistics.mean(base)
    print(f"\nПокрытие потока реальными латинскими словами (взвеш. длиной):")
    print(f"  train: {best:.3f} | HELD-OUT: {ho:.3f} | случайн: {bl:.3f}")
    print(f"\nДекод held-out (первые 200 симв): {decode(test,bm)[:200]}")
    print(f"\nЛучшее отображение: {bm}")
    print(f"{'>>> СИГНАЛ (held-out >> случайн)' if ho>bl*1.5 else 'нет чёткого сигнала'}")

if __name__=='__main__':
    main()
