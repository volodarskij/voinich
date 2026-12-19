# -*- coding: utf-8 -*-
"""
ГИПОТЕЗА КРИПТОГРАФА (невыполненный тест из ДЕШИФРОВКА_статус.md, раунд «команда+веб»):
«LAAFU — это КЛЮЧ»: Войнич = гомофонная подстановка, где ВЫБОР гомофона зависит от
позиции (в строке × в слове). Тогда все позиционно-слепые солверы обязаны были падать.

ТЕСТ: HMM-дешифратор (Baum-Welch, скрытые состояния = буквы открытого языка + пробел,
переходы = фиксированная биграммная LM языка, эмиссии P(unit | letter, POSBIN) обучаются).
 - 9 позиционных бинов: (первое/среднее/последнее слово строки) × (первая/средняя/последняя
   единица слова) — ровно где живёт LAAFU.
 - Валидация инструмента: синтетический ПОЗИЦИОННО-гомофонный шифр латыни (34 юнита,
   выбор гомофона детерминирован бином) — дешифратор ОБЯЗАН его вскрыть.
 - Критерий (честный, после урока ложных хитов): доля РЕАЛЬНЫХ слов в Viterbi-декоде
   held-out строк (словарь = слова реф-корпуса с f>=3), НЕ триграммный скор.
 - Абляция: тот же EM с ОДНИМ бином (позиционно-слепой) — если позиционная версия не
   лучше слепой, гипотеза «LAAFU=ключ» мертва.
 - Нуль: декод при случайной таблице эмиссий без EM.
"""
import os, sys, json, math, random, collections
import numpy as np

try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026); np.random.seed(2026)

BASE = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS = os.path.join(BASE, "analysis", "corpus.json")
REF = {"latin": os.path.join(BASE, "data", "ref", "latin.txt"),
       "italian": os.path.join(BASE, "data", "ref", "italian.txt")}

MULTI = sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'], key=len, reverse=True)
EVA = set('oeaydiklrtnqshcpfmg')

def utok(w):
    out=[]; i=0
    while i < len(w):
        for m in MULTI:
            if w.startswith(m, i): out.append(m); i += len(m); break
        else: out.append(w[i]); i += 1
    return out

# ---------- позиционные бины ----------
def posbin(wi, nw, ui, nu):
    lp = 0 if wi == 0 else (2 if wi == nw-1 else 1)
    wp = 0 if ui == 0 else (2 if ui == nu-1 else 1)
    return lp*3 + wp

# ---------- загрузка Войнича: строки -> [(unit_id, bin)], пробел = отдельный символ ----------
def load_voynich(min_unit_count=25):
    d = json.load(open(CORPUS, encoding='utf-8'))
    lines=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if w and all(c in EVA for c in w)]
        if len(ws) >= 2: lines.append([utok(w) for w in ws])
    cnt=collections.Counter(u for ws in lines for w in ws for u in w)
    keep={u for u,c in cnt.items() if c >= min_unit_count}
    out=[]
    for ws in lines:
        if all(u in keep for w in ws for u in w):
            out.append(ws)
    vocab=sorted(keep)
    return out, vocab

# ---------- реф-язык: биграммная LM ----------
ABC = 'abcdefghijklmnopqrstuvwxyz'
def load_ref(path, max_chars=400000):
    txt=open(path, encoding='utf-8', errors='ignore').read().lower()
    txt=txt.replace('v','u').replace('j','i')
    out=[]; prev_sp=True
    for ch in txt:
        if ch in ABC: out.append(ch); prev_sp=False
        elif not prev_sp: out.append(' '); prev_sp=True
        if len(out) >= max_chars: break
    return ''.join(out)

def bigram_lm(text, alpha=0.1):
    S=len(ABC)+1  # +пробел, индекс S-1
    idx={c:i for i,c in enumerate(ABC)}; idx[' ']=S-1
    C=np.full((S,S), alpha)
    for a,b in zip(text, text[1:]):
        C[idx[a], idx[b]] += 1
    C[S-1,S-1]=alpha  # пробел-пробел запрещаем почти полностью
    T=C/C.sum(1, keepdims=True)
    pi=np.full(S, alpha);
    for w in text.split(' '):
        if w: pi[idx[w[0]]]+=1
    pi/=pi.sum()
    lex=collections.Counter(w for w in text.split(' ') if len(w)>=2)
    lexset={w for w,c in lex.items() if c>=3}
    return T, pi, idx, lexset

# ---------- сборка последовательностей: [(sym_id, bin)] на строку ----------
def build_seqs(lines, vocab):
    vi={u:i for i,u in enumerate(vocab)}
    SP=len(vocab)  # пробел-символ
    seqs=[]
    for ws in lines:
        s=[]
        nw=len(ws)
        for wi,w in enumerate(ws):
            nu=len(w)
            for ui,u in enumerate(w):
                s.append((vi[u], posbin(wi,nw,ui,nu)))
            if wi < nw-1: s.append((SP, 9))  # бин 9 = пробел
        seqs.append(np.array(s, dtype=np.int32))
    return seqs, SP

# ---------- HMM EM (переходы фиксированы = LM; эмиссии P(sym|state,bin) обучаются) ----------
def em_decoder(seqs, n_sym, SP, T, pi, n_bins, iters=35, restarts=3, heldout_frac=0.2, tag=""):
    S=T.shape[0]; SPST=S-1
    rng=np.random.RandomState(2026)
    order=rng.permutation(len(seqs))
    n_ho=int(len(seqs)*heldout_frac)
    ho=[seqs[i] for i in order[:n_ho]]; tr=[seqs[i] for i in order[n_ho:]]
    logT=np.log(T); best=None
    for rs in range(restarts):
        E=rng.dirichlet(np.ones(n_sym+1)*0.5, size=(S, n_bins+1)) + 1e-9
        # пробел жёстко: состояние-пробел эмитит только пробел-символ; никто другой пробел не эмитит
        E[:, :, SP]=1e-12; E[SPST, :, :]=1e-12
        E[SPST, n_bins, SP]=1.0
        E/=E.sum(-1, keepdims=True)
        for it in range(iters):
            Cnt=np.full((S, n_bins+1, n_sym+1), 1e-3)
            ll=0.0
            for s in tr:
                sym=s[:,0]; b=s[:,1]
                Tn=len(sym)
                Bm=E[:, b, sym].T  # (Tn, S)
                al=np.zeros((Tn,S)); sc=np.zeros(Tn)
                al[0]=pi*Bm[0]; sc[0]=al[0].sum(); al[0]/=sc[0]
                for t in range(1,Tn):
                    al[t]=(al[t-1]@T)*Bm[t]; sc[t]=al[t].sum()+1e-300; al[t]/=sc[t]
                be=np.zeros((Tn,S)); be[-1]=1.0
                for t in range(Tn-2,-1,-1):
                    be[t]=(T@(Bm[t+1]*be[t+1]))/sc[t+1]
                g=al*be; g/=g.sum(1, keepdims=True)+1e-300
                ll+=np.log(sc).sum()
                np.add.at(Cnt, (slice(None), b, sym), g.T)
            E=Cnt/Cnt.sum(-1, keepdims=True)
            E[:, :, SP]=1e-12; E[SPST, :, :]=1e-12; E[SPST, n_bins, SP]=1.0
            E/=E.sum(-1, keepdims=True)
        # held-out LL
        hll=0.0; ntok=0
        for s in ho:
            sym=s[:,0]; b=s[:,1]; Tn=len(sym)
            Bm=E[:, b, sym].T
            al=pi*Bm[0]; ssum=al.sum(); al/=ssum; hll+=math.log(ssum);
            for t in range(1,Tn):
                al=(al@T)*Bm[t]; ssum=al.sum()+1e-300; al/=ssum; hll+=math.log(ssum)
            ntok+=Tn
        hll/=ntok
        if best is None or hll>best[0]: best=(hll, E)
        print(f"    [{tag}] restart {rs+1}/{restarts}: held-out LL/tok = {hll:.4f}")
    return best

def viterbi_decode(seqs, E, T, pi):
    S=T.shape[0]; logT=np.log(T+1e-300); logpi=np.log(pi+1e-300)
    outs=[]
    for s in seqs:
        sym=s[:,0]; b=s[:,1]; Tn=len(sym)
        logB=np.log(E[:, b, sym].T+1e-300)
        dp=logpi+logB[0]; bp=np.zeros((Tn,S), dtype=np.int32)
        for t in range(1,Tn):
            m=dp[:,None]+logT
            bp[t]=m.argmax(0); dp=m.max(0)+logB[t]
        path=[int(dp.argmax())]
        for t in range(Tn-1,0,-1): path.append(int(bp[t][path[-1]]))
        outs.append(path[::-1])
    return outs

def realword_frac(paths, lexset, S):
    chars=ABC+' '
    words=[]
    for p in paths:
        txt=''.join(chars[i] for i in p)
        words += [w for w in txt.split(' ') if len(w)>=2]
    if not words: return 0.0, []
    ok=[w for w in words if w in lexset]
    return len(ok)/len(words), words[:30]

# ---------- синтетический позиционно-гомофонный шифр (валидация инструмента) ----------
def make_synthetic(ref_text, n_units=34, n_lines=1500):
    # распределяем юниты по буквам пропорционально частоте
    freq=collections.Counter(c for c in ref_text if c!=' ')
    letters=[c for c,_ in freq.most_common()]
    total=sum(freq.values())
    homs={}; uid=0
    for c in letters:
        k=max(1, round(n_units*freq[c]/total))
        homs[c]=list(range(uid, uid+k)); uid+=k
        if uid>=n_units: break
    for c in letters:
        if c not in homs: homs[c]=[uid-1]
    n_sym=uid
    words=[w for w in ref_text.split(' ') if 2<=len(w)<=10]
    lines=[]; wi=0
    rng=random.Random(7)
    for _ in range(n_lines):
        nw=rng.randint(4,9)
        if wi+nw>len(words): break
        ws=words[wi:wi+nw]; wi+=nw
        enc=[]
        for wj,w in enumerate(ws):
            u=[]
            for ci,c in enumerate(w):
                b=posbin(wj,len(ws),ci,len(w))
                hl=homs[c]; u.append(hl[b % len(hl)])  # выбор гомофона = функция БИНА
            enc.append((u,w))
        lines.append(enc)
    seqs=[]; plains=[]
    for enc in lines:
        s=[]; nw=len(enc)
        for wj,(u,w) in enumerate(enc):
            for ci,uu in enumerate(u): s.append((uu, posbin(wj,nw,ci,len(u))))
            if wj<nw-1: s.append((n_sym, 9))
        seqs.append(np.array(s,dtype=np.int32)); plains.append(' '.join(w for _,w in enc))
    return seqs, n_sym, plains

def run_config(name, seqs, n_sym, SP, T, pi, lexset, n_bins):
    print(f"\n=== {name} (бинов: {n_bins}) ===")
    hll, E = em_decoder(seqs, n_sym, SP, T, pi, n_bins, tag=name)
    rng=np.random.RandomState(2026); order=rng.permutation(len(seqs)); n_ho=int(len(seqs)*0.2)
    ho=[seqs[i] for i in order[:n_ho]]
    paths=viterbi_decode(ho, E, T, pi)
    rw, sample = realword_frac(paths, lexset, T.shape[0])
    print(f"    held-out LL/tok={hll:.4f}  |  РЕАЛЬНЫХ СЛОВ (held-out): {rw*100:.1f}%")
    print(f"    примеры декода: {' '.join(sample[:15])}")
    return rw, hll

def main():
    print("Загрузка...")
    lines, vocab = load_voynich()
    seqs, SP = build_seqs(lines, vocab)
    print(f"Войнич: {len(seqs)} строк, {sum(len(s) for s in seqs)} токенов, юнитов {len(vocab)}")
    ref = load_ref(REF['latin'])
    T, pi, idx, lexset = bigram_lm(ref)
    print(f"Латынь LM: {len(ref)} симв., лексикон {len(lexset)} слов")

    # 1) ВАЛИДАЦИЯ ИНСТРУМЕНТА на синтетике
    ss, sn, plains = make_synthetic(ref)
    print(f"\nСинтетика: {len(ss)} строк (позиционно-гомофонный шифр латыни, {sn} юнитов)")
    rw_syn, _ = run_config("СИНТЕТИКА позиционный EM", ss, sn, sn, T, pi, lexset, 9)
    rw_syn_blind = None
    ss_blind=[np.column_stack([s[:,0], np.where(s[:,1]==9, 1, 0)]) for s in ss]
    rw_syn_blind, _ = run_config("СИНТЕТИКА слепой EM (абляция)", ss_blind, sn, sn, T, pi, lexset, 1)

    # 2) ВОЙНИЧ: позиционный vs слепой
    rw_pos, hll_pos = run_config("ВОЙНИЧ позиционный EM", seqs, len(vocab), SP, T, pi, lexset, 9)
    seqs_blind=[np.column_stack([s[:,0], np.where(s[:,1]==9, 1, 0)]) for s in seqs]
    rw_blind, hll_blind = run_config("ВОЙНИЧ слепой EM (абляция)", seqs_blind, len(vocab), SP, T, pi, lexset, 1)

    # 3) НУЛЬ: случайная таблица без EM
    rng=np.random.RandomState(1)
    S=T.shape[0]
    E0=rng.dirichlet(np.ones(len(vocab)+1)*0.5, size=(S,10))+1e-9
    E0[:,:,len(vocab)]=1e-12; E0[S-1,:,:]=1e-12; E0[S-1,9,len(vocab)]=1.0
    E0/=E0.sum(-1,keepdims=True)
    order=rng.permutation(len(seqs)); ho=[seqs[i] for i in order[:int(len(seqs)*0.2)]]
    rw_null,_=realword_frac(viterbi_decode(ho, E0, T, pi), lexset, S)
    print(f"\nНУЛЬ (случайные эмиссии, без EM): реальных слов {rw_null*100:.1f}%")

    print("\n================= ВЕРДИКТ =================")
    print(f"Инструмент (синтетика): позиционный {rw_syn*100:.1f}% vs слепой {rw_syn_blind*100:.1f}% (валиден, если поз. >> слеп. и >50%)")
    print(f"Войнич: позиционный {rw_pos*100:.1f}% vs слепой {rw_blind*100:.1f}% vs нуль {rw_null*100:.1f}%")
    if rw_syn>0.5 and rw_pos>0.5 and rw_pos>rw_blind+0.15:
        print("=> СИГНАЛ: позиционная гомофония вскрывается — LAAFU был ключом!")
    elif rw_syn>0.5:
        print("=> Инструмент валиден, но Войнич НЕ вскрывается позиционным EM -> гипотеза «LAAFU=ключ (гомофон по позиции)» ОТВЕРГНУТА для латыни.")
    else:
        print("=> Инструмент не прошёл валидацию на синтетике — вывод по Войничу делать нельзя.")

if __name__ == '__main__':
    main()
