# -*- coding: utf-8 -*-
"""
НОВАЯ АТАКА: схлопывание гомофонов через контекстное выравнивание.
Логика: главный убийца всех частотных/последовательных атак — ГОМОФОНИЯ (одно
открытое слово → много шифро-типов). Но гомофоны одного слова обязаны иметь
ОДИНАКОВОЕ контекстное распределение (одни соседи). Значит их можно найти
распределённо: контекст-векторы (PPMI по соседям) + жадное слияние по косинусу.

Если Войнич гомофонный, слияние по контексту должно:
 (1) сжать словарь СИЛЬНЕЕ, чем частотно-сопоставленный случайный нуль-мердж;
 (2) ПОДНЯТЬ избыточность порядка слов (ΔMI) сверх того же нуля —
     именно ту избыточность, которой не хватило core_crack.

Валидация инструмента: шифртекст Naibbe (Greshko) — ЗАВЕДОМО гомофонный.
Контроль «языка»: латынь (слова-соседи по распределению = один POS, но сжатие/
профиль другие). Нуль: слияние случайных частотно-сопоставленных слов с тем же
профилем размеров классов (5 тиражей).
"""
import os, sys, json, math, random, collections
import numpy as np

try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026); np.random.seed(2026)

BASE = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS = os.path.join(BASE, "analysis", "corpus.json")
NAIBBE = r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad\naibbe-cipher\encrypted\nathist_output_ciphertext_respaced.txt"
LATIN = os.path.join(BASE, "data", "ref", "latin.txt")
EVA = set('oeaydiklrtnqshcpfmg')

def load_voynich():
    d = json.load(open(CORPUS, encoding='utf-8'))
    return [[w for w in ln['words'] if w and all(c in EVA for c in w)]
            for ln in d['lines'] if len(ln['words']) >= 2]

def load_naibbe():
    raw=[l for l in open(NAIBBE, encoding='utf-8').read().split('\n') if l.strip()]
    return [[w for w in l.split() if w and '?' not in w and '*' not in w] for l in raw]

def load_latin(n_tok=40000):
    txt=open(LATIN, encoding='utf-8', errors='ignore').read().lower()
    ws=[''.join(c for c in w if c.isalpha()) for w in txt.split()]
    ws=[w for w in ws if w][:n_tok]
    return [ws[i:i+8] for i in range(0, len(ws), 8)]

# ---------- ΔMI порядка слов (тот же, что в laafu_strip) ----------
def H2(sq):
    bi=collections.Counter(zip(sq, sq[1:])); uni=collections.Counter(sq[:-1]); m=sum(bi.values())
    return -sum((c/m)*math.log2(c/uni[a]) for (a,b),c in bi.items()) if m else 0.0
def dMI(stream, n_shuf=3):
    base=H2(stream); vals=[]
    for _ in range(n_shuf):
        sh=list(stream); random.shuffle(sh); vals.append(H2(sh))
    return sum(vals)/len(vals) - base

# ---------- контекст-векторы и слияние ----------
def context_merge(lines, min_freq=5, n_ctx=300, tau=0.7):
    stream=[w for l in lines for w in l]
    f=collections.Counter(stream)
    ctx_words=[w for w,_ in f.most_common(n_ctx)]
    ci={w:i for i,w in enumerate(ctx_words)}
    targets=[w for w,c in f.items() if c>=min_freq]
    ti={w:i for i,w in enumerate(targets)}
    M=np.zeros((len(targets), 2*n_ctx))
    for l in lines:
        for j,w in enumerate(l):
            if w not in ti: continue
            if j>0 and l[j-1] in ci: M[ti[w], ci[l[j-1]]]+=1
            if j<len(l)-1 and l[j+1] in ci: M[ti[w], n_ctx+ci[l[j+1]]]+=1
    # PPMI
    tot=M.sum(); rs=M.sum(1,keepdims=True)+1e-9; cs=M.sum(0,keepdims=True)+1e-9
    P=np.maximum(0, np.log2((M*tot)/(rs*cs)+1e-12))
    norm=np.linalg.norm(P,axis=1,keepdims=True); norm[norm==0]=1
    Pn=P/norm
    S=Pn@Pn.T
    # жадное слияние: union-find по парам с cos>=tau (исключаем пары, где мало данных)
    parent=list(range(len(targets)))
    def find(x):
        while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    pairs=[]
    iu,ju=np.where(np.triu(S,1)>=tau)
    for i,j in zip(iu,ju):
        if f[targets[i]]>=min_freq and f[targets[j]]>=min_freq: pairs.append((S[i,j],i,j))
    pairs.sort(reverse=True)
    for _,i,j in pairs:
        ri,rj=find(i),find(j)
        if ri!=rj: parent[rj]=ri
    cls=collections.defaultdict(list)
    for i,w in enumerate(targets): cls[find(i)].append(w)
    mapping={}
    for r,ws in cls.items():
        rep='|'.join(sorted(ws)[:1])+f"~{len(ws)}" if len(ws)>1 else ws[0]
        for w in ws: mapping[w]=rep
    merged_types=sum(1 for ws in cls.values() if len(ws)>1)
    words_merged=sum(len(ws) for ws in cls.values() if len(ws)>1)
    sizes=sorted((len(ws) for ws in cls.values() if len(ws)>1), reverse=True)
    return mapping, targets, f, sizes, words_merged

def apply_map(lines, mapping):
    return [[mapping.get(w,w) for w in l] for l in lines]

def null_merge(lines, targets, f, sizes, seed):
    """слить СЛУЧАЙНЫЕ частотно-сопоставленные слова с тем же профилем размеров классов"""
    rng=random.Random(seed)
    byf=sorted(targets, key=lambda w:-f[w])
    idx=list(range(len(byf))); pool=set(idx)
    mapping={}
    for k,sz in enumerate(sizes):
        if len(pool)<sz: break
        seedw=rng.choice(sorted(pool)); band=[i for i in pool if abs(i-seedw)<=25]
        take=rng.sample(band, min(sz,len(band)))
        for i in take: pool.discard(i); mapping[byf[i]]=f"NUL{k}"
    return mapping

def eval_corpus(name, lines, tau=0.7):
    stream=[w for l in lines for w in l]
    f=collections.Counter(stream)
    V=len(f); N=len(stream)
    base_dmi=dMI(stream)
    mapping, targets, f2, sizes, wm = context_merge(lines, tau=tau)
    merged=apply_map(lines, mapping)
    mstream=[w for l in merged for w in l]
    m_dmi=dMI(mstream); mV=len(set(mstream))
    # нуль: случайные мерджи того же профиля
    null_dmis=[];
    for s in range(5):
        nm=null_merge(lines, targets, f2, sizes, seed=100+s)
        ns=[mapping and nm.get(w,w) or w for w in stream]
        ns=[nm.get(w,w) for w in stream]
        null_dmis.append(dMI(ns))
    nd=sum(null_dmis)/len(null_dmis)
    print(f"\n--- {name}: N={N}, V={V}, базовый ΔMI={base_dmi:.3f} ---")
    print(f"  слито слов в классы: {wm} ({wm/V*100:.1f}% словаря), классов>1: {len(sizes)}, топ-размеры {sizes[:8]}")
    print(f"  словарь {V} -> {mV} (сжатие {100*(1-mV/V):.1f}%)")
    print(f"  ΔMI: до {base_dmi:.3f} -> после {m_dmi:.3f} (прирост {m_dmi-base_dmi:+.3f})")
    print(f"  НУЛЬ-мердж (случ., тот же профиль): ΔMI {nd:.3f} (прирост {nd-base_dmi:+.3f})")
    gain=(m_dmi-base_dmi)-(nd-base_dmi)
    print(f"  ЧИСТЫЙ сигнал (контекст − нуль): {gain:+.3f}")
    # примеры классов
    cls=collections.defaultdict(list)
    for w,r in mapping.items():
        if '~' in r: cls[r].append(w)
    ex=sorted(cls.items(), key=lambda kv:-len(kv[1]))[:6]
    for r,ws in ex: print(f"    класс {r}: {', '.join(sorted(ws)[:8])}")
    return gain, m_dmi, base_dmi

def main():
    for tau in (0.75, 0.6):
        print(f"\n===================== ПОРОГ КОСИНУСА tau={tau} =====================")
        g_n,_,_ = eval_corpus("NAIBBE (заведомо гомофонный шифр, валидация)", load_naibbe(), tau)
        g_l,_,_ = eval_corpus("ЛАТЫНЬ (открытый язык, контроль)", load_latin(), tau)
        g_v,_,_ = eval_corpus("ВОЙНИЧ", load_voynich(), tau)
        print(f"\n  СВОДКА tau={tau}: чистый сигнал Naibbe={g_n:+.3f}, латынь={g_l:+.3f}, Войнич={g_v:+.3f}")
        print("  Интерпретация: если Войнич ~ Naibbe >> нуль — гомофония распределённо ВИДНА,")
        print("  собранные классы можно скормить core_crack. Если Войнич ~ 0 — гомофоны (если есть)")
        print("  контекстно неразличимы -> и эта избыточность отсутствует.")

if __name__ == '__main__':
    main()
