# -*- coding: utf-8 -*-
"""РЕШАЮЩИЙ ТЕСТ ключа Бэкса (без подгонки): применяем его ФИКСИРОВАННУЮ таблицу глиф→звук
ко всему корпусу и сравниваем долю реальных слов со СЛУЧАЙНЫМИ фиксированными ключами.
Настоящий ключ должен бить случайные. Языки: латынь/итал/окситан + скелеты (Бэкс: абджад)."""
import json,collections,random,re,unicodedata,os,sys
sys.path.insert(0,'.')
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
SCR=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad"
d=json.load(open(os.path.join(BASE,'analysis','corpus.json'),encoding='utf-8'))
voy=[w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w and all(c in 'oeaydiklrtnqshcpfmg' for c in w)]

# ПРАВИЛЬНЫЙ ключ Бэкса (Figures 36-37): y=n, d=t, n=r, a=o, e=o, o=a, iin=ur, in=ir
BAX={'iin':'ur','in':'ir','ee':'oo','ch':'x','sh':'x','o':'a','a':'o','e':'o',
     'y':'n','d':'t','n':'r','m':'r','r':'r','k':'k','s':'s','t':'t','i':'i',
     'l':'l','q':'','p':'p','f':'f'}
DIG=['iin','in','ee','ch','sh']
def apply_key(w,key):
    i=0;out=''
    while i<len(w):
        for dg in DIG:
            if w.startswith(dg,i): out+=key.get(dg,''); i+=len(dg); break
        else: out+=key.get(w[i],''); i+=1
    return out

def load_lang(name):
    if name in ('occitan','arabic'):
        fn='occitan_clean.txt' if name=='occitan' else 'arabic_clean.txt'
        raw=open(os.path.join(SCR,fn),encoding='utf-8').read()
    else:
        r=open(os.path.join(BASE,'data','ref',name+'.txt'),encoding='utf-8',errors='ignore').read()
        raw=unicodedata.normalize('NFKD',r.lower()); raw=''.join(c for c in raw if not unicodedata.combining(c))
    ws=set(re.findall(r'[a-z]+',raw))
    skel=set(re.sub(r'[aeiou]','',w) for w in ws if w)
    return ws,skel

langs={n:load_lang(n) for n in ['latin','italian','occitan','arabic']}
allw=set(voy); sample=[w for w in voy][:8000]
def realfrac(key):
    dec=[apply_key(w,key) for w in sample]
    res={}
    for name,(ws,skel) in langs.items():
        rw=sum(1 for x in dec if x and x in ws)/len(dec)
        sk=sum(1 for x in dec if x and re.sub(r'[aeiou]','',x) in skel)/len(dec)
        res[name]=(rw,sk)
    return res

# случайные ключи того же вида (перемешать целевые буквы)
alph='oeaydiklrtnqshcpfmg'
def random_key():
    vals=list('aeiourtknlsdpfmx')+['','','']
    k={}
    for g in alph: k[g]=random.choice(vals)
    for dg in DIG: k[dg]=random.choice(vals)
    return k

bax=realfrac(BAX)
nulls={n:[] for n in langs}; nulls_sk={n:[] for n in langs}
for _ in range(50):
    r=realfrac(random_key())
    for n in langs: nulls[n].append(r[n][0]); nulls_sk[n].append(r[n][1])
import statistics as st
print("Ключ Бэкса vs 50 случайных ключей (доля реальных слов, held-out=весь корпус):\n")
print(f"{'язык':10s} | {'БЭКС реал':>10} | {'случайн реал':>13} | {'БЭКС скелет':>12} | {'случ скелет':>12}")
print("-"*66)
for n in langs:
    z=(bax[n][0]-st.mean(nulls[n]))/(st.pstdev(nulls[n])+1e-9)
    zs=(bax[n][1]-st.mean(nulls_sk[n]))/(st.pstdev(nulls_sk[n])+1e-9)
    print(f"{n:10s} | {bax[n][0]*100:9.1f}% | {st.mean(nulls[n])*100:6.1f}% (z={z:+.1f}) | {bax[n][1]*100:11.1f}% | {st.mean(nulls_sk[n])*100:6.1f}% (z={zs:+.1f})")
print()
# конкретные слова-якоря Бэкса под ключом
print("Слова-якоря Бэкса под его ключом (ядра):")
from paradigm import seg
for w,claim in [('poror','arar/juniper'),('kydainy','kantaron/centaury'),('koaiin','kaur/hellebore'),('keedey','kooton/cotton'),('ksor','saffron')]:
    p,st_,sf=seg(w)
    print(f"   {w:10s} (ядро={st_ or '∅'}) -> все:{apply_key(w,BAX):8s} ядро:{apply_key(st_,BAX) if st_ else '-':8s}  заявл:{claim}")
print("\nВЫВОД: если БЭКС не бьёт случайные ключи (z<2) — его ключ не генерализует = не настоящий.")
