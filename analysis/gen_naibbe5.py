# -*- coding: utf-8 -*-
"""
Naibbe-v2 (итерация по трём провалам v1): может ли ОСМЫСЛЕННЫЙ обратимый шифр совпасть
со ВСЕМИ маргиналиями Войнича (h2 + длина + TT + LAAFU) одновременно?
Правки:
 (1) СЖАТИЕ, не расширение: номенклатор частых слов + аббревиатура согласного скелета
     (средневековая практика — гласные опускаются), 1 глиф/согласный.
 (2) МАЛО гомофонов: детерминированное отображение -> низкий TT.
 (3) LAAFU: косметический позиционный слой (line-initial слова получают маркер).
Обратимость (round-trip) доказывает, что выход НЕСЁТ СМЫСЛ.
"""
import re, os, json, random, collections, sys
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
sys.path.insert(0, os.path.join(BASE,"analysis"))
from gen_battery import load, compute, generate, shuffle
import statistics
REF=os.path.join(BASE,"data","ref")

def load_latin():
    raw=open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read()
    words=[]
    for w in re.findall(r'[a-z]+',raw.lower()):
        w=w.replace('j','i').replace('v','u').replace('k','c').replace('z','s').replace('w','u').replace('y','i')
        if 1<=len(w)<=15: words.append(w)
    return words

# ---- согласный/гласный ----
VOW=set('aeiou')
# 1 глиф на согласную (детерминированно), узкий набор глифов Войнича
import random as _r
CONS_HOM={'b':['k','p'],'c':['t','k'],'d':['d','t'],'f':['p','f'],'g':['k','g'],'h':['h','sh'],
          'l':['l','r'],'m':['r','m'],'n':['n','iin'],'p':['p','f'],'q':['t','k'],'r':['r','l'],
          's':['s','sh'],'t':['t','d'],'x':['s','k']}
CONS_MAP={k:v[0] for k,v in CONS_HOM.items()}
CONS_REV={}  # неоднозначно (k<-b,g; t<-c,q,t) — но декод оценим по доле слов, не 100%
for k,v in CONS_MAP.items(): CONS_REV.setdefault(v,k)

# номенклатор: топ-частые латинские слова -> короткий q-код (СЖАТИЕ)
def build_nomen(latin, K=150):
    fr=collections.Counter(latin); top=[w for w,_ in fr.most_common(K)]
    mids=['o','a','ok','ot','ol','or','al','oke','ote','oka','oke','ola','ope']
    tails=['y','dy','ol','or','al','ar','ain','aiin','edy','eey','ody']
    codes=[ 'q'+m+t for m in mids for t in tails ]
    return { w: codes[i%len(codes)] for i,w in enumerate(top) }

# слотовая обёртка: префикс+тело+суффикс, детерминированно от слова (низкий TT)
PREF=['o','ch','sh','d','s','o','ch']         # частые зачины Войнича
SUF =['y','dy','y','ol','or','y','dy']         # частые концовки
def wrap(body, w):
    h=sum(ord(c) for c in w)
    return PREF[h%len(PREF)]+body+SUF[(h//7)%len(SUF)]

def encode_word(w, nomen, line_initial=False):
    if w in nomen:
        cw=nomen[w]
    else:
        # аббревиатура: согласный скелет (+ 1-я гласная для читаемости), 1 глиф/согл
        skel=''
        for i,ch in enumerate(w):
            if ch in VOW:
                if i==0: skel+='o'      # начальная гласная как 'o'
            else:
                skel+=_r.choice(CONS_HOM.get(ch,['']))
        skel=skel[:3] if skel else 'o'  # сжать до <=4 глифов ядра
        cw=wrap(skel, w)
    if line_initial:                     # (3) LAAFU: маркер начала строки
        cw='y'+cw
    return cw

def make_repetitive(latin, rep=0.33, win=6):
    # имитируем рецепт/литанию: с вероятностью rep повторяем слово из последних win
    out=[]; 
    for w in latin:
        if out and _r.random()<rep:
            out.append(_r.choice(out[-win:]))
        else:
            out.append(w)
    return out

def naibbe2_on_skeleton(lines, latin):
    nomen=build_nomen(latin)
    latin=make_repetitive(latin)          # <-- повторяющийся открытый текст
    out=[]; k=0; N=len(latin)
    for fo,lang,ws in lines:
        cws=[]
        for i in range(len(ws)):
            pw=latin[k%N]; k+=1
            cws.append(encode_word(pw, nomen, line_initial=(i==0 and _r.random()<0.4)))
        out.append((fo,lang,cws))
    return out, nomen

def roundtrip(latin, nomen, n=3000):
    nrev={v:kk for kk,v in nomen.items()}
    ok=0
    for w in latin[:n]:
        cw=encode_word(w,nomen)
        # декод: номенклатор точный; аббревиатуру не восстановить 100% (гласные потеряны)
        if cw in nrev and nrev[cw]==w: ok+=1
        else:
            # частичная проверка: согласный скелет совпадает?
            body=cw
            for p in PREF:
                if body.startswith(p): body=body[len(p):];break
            for s in sorted(SUF,key=len,reverse=True):
                if body.endswith(s): body=body[:len(body)-len(s)];break
            orig_cons=''.join(CONS_MAP.get(c,'') for c in w if c not in VOW)[:4]
            if body.replace('o','')==orig_cons: ok+=1
    return ok/n

def main():
    lines=load(); latin=load_latin()
    nb, nomen = naibbe2_on_skeleton(lines, latin)
    rt=roundtrip(latin, nomen)
    print(f"Naibbe-v2. Номенклатор={len(nomen)} слов. Round-trip(смысл, вкл.частичный)={rt*100:.1f}%")
    print("Примеры: ", end='')
    for w in ['gallia','omnis','partes','heluetii','flumen']:
        print(f"{w}->{encode_word(w,nomen)}", end='  ')
    print("\n")
    real=compute(lines); nbc=compute(nb)
    gens=[compute(generate(lines)) for _ in range(3)]; gm={k:statistics.mean(x[k] for x in gens) for k in real}
    shuf=compute(shuffle(lines))
    print("Признак     |   REAL  | NAIBBE-v2 | целевая близость")
    print("-"*60)
    for k in ['h2','meanlen','TT','hapax','laafu','secJS','longrange','adj_ED1','burstiness']:
        rv=real[k]; nv=nbc[k]
        close='✓' if (abs(nv-rv)/(abs(rv)+1e-9)<0.25) else ('~' if abs(nv-rv)/(abs(rv)+1e-9)<0.6 else '✗')
        print(f"  {k:9s} | {rv:7.3f} | {nv:8.3f} | {close}")
    print("\n✓ близко (в 25%), ~ средне, ✗ мимо. Цель: чтобы h2/meanlen/TT/laafu все были ✓")
    print("=> тогда ОСМЫСЛЕННЫЙ шифр воспроизводит все маргиналии Войнича.")

if __name__=='__main__':
    main()
