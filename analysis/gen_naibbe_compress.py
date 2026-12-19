# -*- coding: utf-8 -*-
"""
Шаг B: СЖИМАЮЩИЙ шифр (тест гипотез #2 номенклатор / #4 сокращения).
Вопрос: можно ли ОДНОВРЕМЕННО опустить meanlen->5 и h2->1.9 при СОХРАНЕНИИ смысла
(обратимости)? Наивный пословный verbose дал слова ВДВОЕ длиннее (12.1). Сжатие должно
это починить: кодируем не буквы, а ЮНИТЫ (слоги/частые n-граммы, BPE), каждый юнит ->
короткая C-V(-V) 'слоговая' группа. Строгое чередование согласная-гласная -> низкая h2.

Обратимость: коды над НЕПЕРЕСЕКАЮЩИМИСЯ множествами согласных/гласных глифов; декод
режет строку на слоги "согласная + гласные до следующей согласной" -> однозначно.
"""
import re, os, sys, random, collections
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
sys.path.insert(0, os.path.join(BASE,"analysis"))
from gen_battery import load, compute, generate, shuffle
from gen_naibbe import load_latin, NOMEN, NOMEN_REV

# ---------- BPE: выучить частые юниты латыни ----------
def bpe_train(words, n_merges=180):
    vocab=[tuple(w) for w in words]
    merges=[]
    for _ in range(n_merges):
        pairs=collections.Counter()
        for w in vocab:
            for i in range(len(w)-1): pairs[(w[i],w[i+1])]+=1
        if not pairs: break
        best=pairs.most_common(1)[0][0]
        if pairs[best]<20: break
        merges.append(best); a,b=best; ab=a+b
        nv=[]
        for w in vocab:
            i=0; nw=[]
            while i<len(w):
                if i<len(w)-1 and w[i]==a and w[i+1]==b: nw.append(ab); i+=2
                else: nw.append(w[i]); i+=1
            nv.append(tuple(nw))
        vocab=nv
    rank={p:i for i,p in enumerate(merges)}
    return rank

def bpe_encode(word, rank):
    w=list(word)
    while len(w)>1:
        pairs=[(rank.get((w[i],w[i+1]),1e9),i) for i in range(len(w)-1)]
        r,i=min(pairs)
        if r==1e9: break
        w[i:i+2]=[w[i]+w[i+1]]
    return w   # список юнитов

# ---------- назначить каждому юниту слоговой C-V(-V) код ----------
CONS=list('ktpfdsrlmngh')      # 12 согласных глифов (непересек. с гласными)
def build_codes(units_by_freq, vows, strict2):
    codes=[c+v for c in CONS for v in vows]                        # двухглифовые (Cv)
    if not strict2:
        codes+=[c+v1+v2 for c in CONS for v1 in vows for v2 in vows]  # трёхглифовые (Cvv)
    u2c={}; c2u={}
    for u,code in zip(units_by_freq, codes):
        u2c[u]=code; c2u[code]=u
    return u2c,c2u

def split_syllables(s, vows):
    """режем на слоги: согласная + гласные до следующей согласной."""
    out=[]; i=0
    while i<len(s):
        if s[i] in CONS:
            j=i+1
            while j<len(s) and s[j] in vows: j+=1
            out.append(s[i:j]); i=j
        else:
            i+=1   # мусор
    return out

# ---------- шифр ----------
def make_cipher(latin, n_merges=180, vows=list('oeay'), strict2=False):
    rank=bpe_train(latin, n_merges)
    freq=collections.Counter()
    for w in latin:
        for u in bpe_encode(w, rank): freq[u]+=1
    units_by_freq=[u for u,_ in freq.most_common()]
    cap=len(CONS)*len(vows)*(1 if strict2 else (1+len(vows)))
    u2c,c2u=build_codes(units_by_freq, vows, strict2)
    covered=set(u2c)
    def enc(pw):
        if pw in NOMEN: return NOMEN[pw]
        return ''.join(u2c.get(u,'') for u in bpe_encode(pw, rank))
    def dec(cw):
        if cw in NOMEN_REV: return NOMEN_REV[cw]
        return ''.join(c2u.get(s,'?') for s in split_syllables(cw, vows))
    return enc, dec, rank, len(units_by_freq), cap

def on_skeleton(lines, latin, enc):
    out=[]; k=0; N=len(latin)
    for fo,lang,ws in lines:
        cws=[]
        for _ in ws:
            cws.append(enc(latin[k%N]) or 'oy'); k+=1
        out.append((fo,lang,cws))
    return out

def main():
    lines=load(); latin=load_latin()
    real=compute(lines)
    print(f"REAL Войнич: h2={real['h2']:.2f}  meanlen={real['meanlen']:.2f}  TT={real['TT']:.3f}  laafu={real['laafu']:.3f}\n")

    # ФРОНТИР: можно ли ОДНОВРЕМЕННО h2->1.9 и meanlen->5 при обратимости?
    configs=[
      ("compress-180 (Cvv)",   dict(n_merges=180, vows=list('oeay'), strict2=False)),
      ("compress-120 (Cvv)",   dict(n_merges=120, vows=list('oeay'), strict2=False)),
      ("compress-60 (Cvv)",    dict(n_merges=60,  vows=list('oeay'), strict2=False)),
      ("strict-CV m40 v5",     dict(n_merges=40,  vows=list('oeayi'),strict2=True)),
      ("strict-CV m40 v3",     dict(n_merges=40,  vows=list('oey'),  strict2=True)),
      ("strict-CV m30 v3",     dict(n_merges=30,  vows=list('oey'),  strict2=True)),
    ]
    print("конфиг                | round | h2   | meanlen | TT    | laafu | покрытие")
    print("-"*78)
    best=None
    for name,kw in configs:
        enc,dec,rank,nunits,cap=make_cipher(latin, **kw)
        ok=sum(dec(enc(w))==w for w in latin[:2000])/2000
        nb=on_skeleton(lines, latin, enc)
        c=compute(nb)
        cover=f"{nunits}/{cap}" + ("!" if nunits>cap else "")
        print(f"  {name:20s}| {ok*100:4.0f}% | {c['h2']:.2f} | {c['meanlen']:6.2f}  | {c['TT']:.3f} | {c['laafu']:.3f} | {cover}")
        # цель: h2 близко к real и meanlen близко к real и round-trip высокий
        score=abs(c['h2']-real['h2'])+abs(c['meanlen']-real['meanlen'])/5
        if ok>0.9 and (best is None or score<best[0]): best=(score,name,c,ok)
    print()
    if best:
        _,name,c,ok=best
        print(f"ЛУЧШИЙ по (h2+meanlen) при обратимости>90%: {name}")
        print(f"  h2={c['h2']:.2f} (real {real['h2']:.2f})  meanlen={c['meanlen']:.2f} (real {real['meanlen']:.2f})  round-trip {ok*100:.0f}%")
    print()
    print("ВОПРОС ШАГА B: падают ли meanlen->5 и h2->1.9 ОДНОВРЕМЕННО при сохранении смысла?")

if __name__=='__main__':
    main()
