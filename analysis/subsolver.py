# -*- coding: utf-8 -*-
"""
Автоматический взломщик простой подстановки (hill-climbing по n-грамм модели).
КОНТРОЛЬ: шифруем латынь случайной подстановкой -> солвер обязан её вскрыть.
ТЕСТ: тот же солвер на Войниче. Если на контроле выходит на языковой скор,
а на Войниче застревает у случайного уровня — Войнич != простая подстановка.
"""
import re, math, collections, os, random, json, unicodedata
from verify_lang import clean, LM, REF

random.seed(12345)
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

# ---------- модели языков (order 3) ----------
def load_models(n=3):
    M={}
    for f in os.listdir(REF):
        if not f.endswith('.txt'): continue
        raw=open(os.path.join(REF,f),encoding='utf-8',errors='ignore').read()
        c=clean(raw); c=c[len(c)//10:len(c)//10+400000]
        M[f[:-4]]=(LM(c,n),c)
    return M

def tri_logp(lm,g):
    num=lm.gram.get(g,0)+1; den=lm.ctx.get(g[:-1],0)+lm.V
    return math.log2(num/den)

# ---------- солвер ----------
def make_windows(text, n=3):
    """агрегируем текст в счётчик n-грамм (по символам-шифрам)."""
    c=collections.Counter()
    for i in range(len(text)-n+1):
        c[text[i:i+n]]+=1
    return c

def score_mapping(cipher_ngrams, mapping, lm, n=3):
    tot=0.0; cnt=0
    for g,c in cipher_ngrams.items():
        pg=''.join(mapping.get(ch,ch) for ch in g)
        tot+=tri_logp(lm,pg)*c; cnt+=c
    return tot/cnt

def hillclimb(cipher_text, lm, cipher_alpha, plain_pool, n=3, restarts=6, iters=4000):
    ng=make_windows(cipher_text,n)
    best_map=None; best_sc=-1e9
    for r in range(restarts):
        plains=plain_pool[:]; random.shuffle(plains)
        mp={' ':' '}
        for i,c in enumerate(cipher_alpha): mp[c]=plains[i%len(plains)]
        sc=score_mapping(ng,mp,lm,n)
        for it in range(iters):
            a,b=random.sample(cipher_alpha,2)
            mp[a],mp[b]=mp[b],mp[a]
            nsc=score_mapping(ng,mp,lm,n)
            if nsc>sc: sc=nsc
            else: mp[a],mp[b]=mp[b],mp[a]
        if sc>best_sc: best_sc=sc; best_map=dict(mp)
    return best_sc,best_map

# ---------- данные Войнича ----------
def voynich_text(lang=None, maxlen=40000):
    d=json.load(open(CORPUS,encoding='utf-8'))
    toks=[]
    for ln in d['lines']:
        if lang and ln['lang']!=lang: continue
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            toks.append(w)
    s=' '.join(toks)
    # оставить только частые глифы (freq>=50), редкие удалить
    fr=collections.Counter(s); keep=set(c for c,n in fr.items() if n>=50 and c!=' ')
    s=''.join(c if (c in keep or c==' ') else '' for c in s)
    s=re.sub(r'\s+',' ',s)
    return s[:maxlen], sorted(keep)

def latin_sample(M, maxlen=40000):
    c=M['latin'][1][:maxlen]
    alpha=sorted(set(c)-{' '})
    return c, alpha

def enc_substitution(text, alpha):
    perm=alpha[:]; random.shuffle(perm)
    mp={a:perm[i] for i,a in enumerate(alpha)}; mp[' ']=' '
    return ''.join(mp.get(ch,ch) for ch in text), mp

def accuracy(found, true_enc_map, alpha):
    # true_enc_map: plain->cipher ; found: cipher->plain
    inv={v:k for k,v in true_enc_map.items() if k!=' '}
    ok=sum(1 for c in found if c!=' ' and found[c]==inv.get(c))
    return ok/len(alpha)

def main():
    M=load_models(3)
    print("Само-скоры языков (эталон под своей моделью):")
    for name,(lm,c) in M.items():
        print(f"  {name}: {tri_logp_avg(lm,c[:20000]):.3f} бит/симв")

    # === КОНТРОЛЬ: латынь под случайной подстановкой ===
    print("\n=== КОНТРОЛЬ: вскрытие зашифрованной латыни ===")
    lat,alpha=latin_sample(M)
    enc,truemap=enc_substitution(lat,alpha)
    lm=M['latin'][0]
    plain_pool=sorted(set(lat)-{' '})
    sc0=score_mapping(make_windows(enc),{c:c for c in alpha},lm)
    print(f"  скор шифртекста ДО взлома (как есть): {sc0:.3f}")
    sc,mp=hillclimb(enc,lm,alpha,plain_pool,restarts=5,iters=3500)
    acc=accuracy(mp,truemap,alpha)
    dec=''.join(mp.get(ch,ch) for ch in enc[:120])
    print(f"  скор ПОСЛЕ взлома: {sc:.3f} (цель ~-2.9) | точность букв: {100*acc:.0f}%")
    print(f"  расшифровка[:120]: {dec}")

    # === ТЕСТ: Войнич ===
    print("\n=== ТЕСТ: Войнич (весь текст) под каждой языковой моделью ===")
    vtext,valpha=voynich_text()
    print(f"  символов-шифров: {len(valpha)} -> {valpha}")
    plain_pool='abcdefghijklmnopqrstuvwxyz'
    for name,(lm,c) in M.items():
        sc,mp=hillclimb(vtext,lm,valpha,list(plain_pool),restarts=5,iters=3500)
        dec=''.join(mp.get(ch,ch) for ch in vtext[:110])
        print(f"  [{name}] лучший скор: {sc:.3f}  (цель ~{tri_logp_avg(lm,c[:20000]):.2f}, случайн ~-5.6)")
        print(f"     -> {dec}")

def tri_logp_avg(lm,s,n=3):
    tot=0;cnt=0
    for i in range(len(s)-n+1):
        tot+=tri_logp(lm,s[i:i+n]);cnt+=1
    return tot/cnt if cnt else -99

if __name__=='__main__':
    main()
