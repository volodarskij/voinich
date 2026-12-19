# -*- coding: utf-8 -*-
"""
МАСТЕР-ПРОГОН: десятки гипотез дешифровки с автоверификацией.
1) Фингерпринт: h2/длина/доля гласных Войнича vs каждый язык -> кто ближе.
2) Многоязычный солвер подстановки x порядок чтения (identity/reverse-word).
3) Экзотика: стего-канал (первый/последний глиф), вертикальное чтение, гомофонные корни.
Автофлаг: любой скор, приблизившийся к языковому уровню.
Автофильтр: файлы-подделки (англ. под чужим именем) отсеиваются.
"""
import re, math, collections, os, random, json, unicodedata
random.seed(7)
from verify_lang import clean, LM
from subsolver import make_windows, score_mapping, hillclimb, tri_logp_avg
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

def load_all_langs(n=3):
    M={}
    for f in sorted(os.listdir(REF)):
        if not f.endswith('.txt'): continue
        raw=open(os.path.join(REF,f),encoding='utf-8',errors='ignore').read()
        c=clean(raw)
        if len(c)<80000: continue
        c=c[len(c)//10:len(c)//10+300000]
        M[f[:-4]]=(LM(c,n),c)
    return M

def fingerprint(text):
    """h2 (усл. энтропия), средняя длина слова, доля 'гласных' aeiouy."""
    words=text.split()
    wl=sum(len(w) for w in words)/len(words)
    # h2
    ctx=collections.Counter(); gram=collections.Counter()
    for i in range(len(text)-2):
        ctx[text[i:i+2]]+=1; gram[text[i:i+3]]+=1
    H=0;tot=sum(gram.values())
    for g,cg in gram.items():
        p=cg/tot; H-=p*math.log2(cg/ctx[g[:2]])
    vr=sum(text.count(v) for v in 'aeiouy')/max(1,sum(c.isalpha() for c in text))
    return H,wl,vr

def voynich_text(maxlen=40000):
    d=json.load(open(CORPUS,encoding='utf-8'))
    toks=[w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w]
    s=' '.join(toks)
    fr=collections.Counter(s); keep=set(c for c,k in fr.items() if k>=50 and c!=' ')
    s=''.join(c if (c in keep or c==' ') else '' for c in s); s=re.sub(r'\s+',' ',s)
    return s[:maxlen], sorted(keep), toks

def main():
    M=load_all_langs()
    # автофильтр подделок: если файл лучше скорит под english, чем под собой — пропустить
    eng=M.get('english',[None])[0]
    valid={}
    for name,(lm,c) in M.items():
        if name=='english': valid[name]=(lm,c); continue
        s=tri_logp_avg(lm,c[:15000]); e=tri_logp_avg(eng,c[:15000])
        if e>s+0.15:
            print(f"[фильтр] {name}: похоже английский (self {s:.2f} < eng {e:.2f}) — пропуск")
        else:
            valid[name]=(lm,c)
    print("Валидные языки:", list(valid))

    vtext,valpha,vtoks=voynich_text()
    # === 1) ФИНГЕРПРИНТ ===
    print("\n=== 1) ФИНГЕРПРИНТ (близость к Войничу) ===")
    vh,vwl,vvr=fingerprint(vtext)
    print(f"Войнич: h2={vh:.2f} длина={vwl:.2f} гласн={vvr:.2f}")
    rows=[]
    for name,(lm,c) in valid.items():
        h,wl,vr=fingerprint(c[:40000])
        dist=abs(h-vh)+0.3*abs(wl-vwl)+3*abs(vr-vvr)
        rows.append((dist,name,h,wl,vr))
    for dist,name,h,wl,vr in sorted(rows):
        print(f"  {name:11s} h2={h:.2f} длина={wl:.2f} гласн={vr:.2f}  |Δ|={dist:.2f}")

    # === 2) СОЛВЕР x ПОРЯДОК ===
    print("\n=== 2) СОЛВЕР ПОДСТАНОВКИ x ПОРЯДОК (лучший скор; цель=self, случайн~-5.6) ===")
    transforms={'identity':vtext,
                'reverse-word':' '.join(w[::-1] for w in vtext.split())}
    best_overall=(-1e9,'')
    for tname,txt in transforms.items():
        for name,(lm,c) in valid.items():
            self_sc=tri_logp_avg(lm,c[:15000])
            sc,mp=hillclimb(txt,lm,valpha,list('abcdefghijklmnopqrstuvwxyz'),restarts=3,iters=2500)
            flag='  <<< СИГНАЛ!' if sc>self_sc-0.6 else ''
            if sc>best_overall[0]: best_overall=(sc,f"{tname}/{name}")
            print(f"  [{tname:12s} {name:11s}] {sc:.2f} (self {self_sc:.2f}){flag}")
    print(f"  ЛУЧШИЙ: {best_overall[1]} = {best_overall[0]:.2f}")

    # === 3) ЭКЗОТИКА ===
    print("\n=== 3) ЭКЗОТИЧЕСКИЕ МЕХАНИЗМЫ (против латыни/итал./финского) ===")
    tgt={k:valid[k] for k in ('latin','italian','finnish') if k in valid}
    # 3a стего-канал: первый и последний глиф каждого слова
    for chan,fn in [('первый-глиф',lambda w:w[0] if w else ''),
                    ('последний-глиф',lambda w:w[-1] if w else '')]:
        s=''.join(fn(w) for w in vtoks)
        s=''.join(ch for ch in s if ch!=' ')[:20000]
        al=sorted(set(s))
        for name,(lm,c) in tgt.items():
            self_sc=tri_logp_avg(lm,c[:15000])
            sc,mp=hillclimb(s,lm,al,list('abcdefghijklmnopqrstuvwxyz'),restarts=3,iters=1500)
            print(f"  [стего {chan:14s} -> {name:8s}] {sc:.2f} (self {self_sc:.2f})"
                  f"{'  <<< СИГНАЛ!' if sc>self_sc-0.6 else ''}")
    # 3b вертикальное чтение: глиф j всех слов строки подряд
    d=json.load(open(CORPUS,encoding='utf-8'))
    vert=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        for j in range(6):
            for w in ws:
                if j<len(w): vert.append(w[j])
        vert.append(' ')
    s=re.sub(r'\s+',' ',''.join(vert))[:20000]
    al=sorted(set(s)-{' '})
    for name,(lm,c) in tgt.items():
        self_sc=tri_logp_avg(lm,c[:15000])
        sc,mp=hillclimb(s,lm,al,list('abcdefghijklmnopqrstuvwxyz'),restarts=3,iters=1500)
        print(f"  [вертикаль -> {name:8s}] {sc:.2f} (self {self_sc:.2f})"
              f"{'  <<< СИГНАЛ!' if sc>self_sc-0.6 else ''}")

if __name__=='__main__':
    main()
