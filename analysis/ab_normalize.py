# -*- coding: utf-8 -*-
"""
Следствие из подтверждённого Parisel-switch (ch/sh→o в A, →e в B): если A/B различаются
в значительной мере ЭТИМ битом, то НОРМАЛИЗАЦИЯ гласной после ch/sh (o->e везде) должна
СБЛИЗИТЬ профили ядер A и B (снизить JS-дивергенцию). Это унифицирует регистры в один
корпус — правильный первый шаг перед любой атакой на ядро.

Тест: JS(ядро A ~ ядро B) ДО и ПОСЛЕ замены ch o->ch e, sh o->sh e (и контроль: случайная
замена той же частоты не должна сближать). Плюс: сколько A-ядер после нормализации СОВПАДАЮТ
с B-ядрами (рост покрытия).
"""
import os, sys, json, collections, math, re
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')

def normalize(w):
    # гласная после ch/sh: o->e (привести к режиму B)
    w=re.sub(r'(ch|sh)o', r'\1e', w)
    return w
def normalize_ctrl(w):
    # контроль: та же замена, но после НЕ-диграфной t/k (частая, не связана со switch)
    w=re.sub(r'(t|k)o', r'\1e', w)
    return w

def js(p,q):
    keys=set(p)|set(q); sp=sum(p.values()) or 1; sq=sum(q.values()) or 1
    P={k:p.get(k,0)/sp for k in keys}; Q={k:q.get(k,0)/sq for k in keys}
    M={k:(P[k]+Q[k])/2 for k in keys}
    def kl(a,b): return sum(a[k]*math.log2(a[k]/b[k]) for k in keys if a[k]>0)
    return (kl(P,M)+kl(Q,M))/2

def cores(words, norm=None):
    c=collections.Counter()
    for w in words:
        if norm: w=norm(w)
        st=seg(w)[1]
        if st: c[st]+=1
    return c

def main():
    d=json.load(open(CORPUS,encoding='utf-8'))
    A=[w for ln in d['lines'] if ln.get('lang')=='A' for w in ln['words'] if w and all(c in EVA for c in w)]
    B=[w for ln in d['lines'] if ln.get('lang')=='B' for w in ln['words'] if w and all(c in EVA for c in w)]
    cA,cB=cores(A),cores(B)
    js0=js(cA,cB)
    cAn,cBn=cores(A,normalize),cores(B,normalize)
    js1=js(cAn,cBn)
    cAc,cBc=cores(A,normalize_ctrl),cores(B,normalize_ctrl)
    js2=js(cAc,cBc)
    # покрытие A-ядер среди B
    def cov(src,tgt):
        t=sum(src.values()); ok=sum(v for k,v in src.items() if k in tgt); return ok/t
    print(f"JS(ядро A ~ ядро B):")
    print(f"  ДО нормализации:                {js0:.4f}   покрытие A->B: {cov(cA,set(cB))*100:.1f}%")
    print(f"  ПОСЛЕ ch/sh o->e (Parisel-бит):  {js1:.4f}   покрытие A->B: {cov(cAn,set(cBn))*100:.1f}%")
    print(f"  КОНТРОЛЬ t/k o->e (не switch):   {js2:.4f}   покрытие A->B: {cov(cAc,set(cBc))*100:.1f}%")
    print(f"\n  Сближение от Parisel-бита: ΔJS={js0-js1:+.4f} ({(js0-js1)/js0*100:.0f}% снижения)")
    print(f"  Сближение от контроля:     ΔJS={js0-js2:+.4f} ({(js0-js2)/js0*100:.0f}% снижения)")
    if (js0-js1) > 2*(js0-js2) and (js0-js1)>0.01:
        print("\n=> Parisel-бит РЕАЛЬНО унифицирует A/B (сильнее контроля) — регистры сближены,")
        print("   ch/sh-гласная = орфографический/шифр-переключатель, а не лексическое различие.")
    else:
        print("\n=> Нормализация ch/sh-бита не сближает A/B сверх контроля — различие A/B глубже одного бита.")

if __name__=='__main__':
    main()
