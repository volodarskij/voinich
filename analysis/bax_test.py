# -*- coding: utf-8 -*-
"""Прямой тест отображения Бэкса на его же якорных словах + скор всего текста."""
import json, re, collections
from verify_lang import LM, clean, REF
import os

# отображение Бэкса EVA-глиф -> звук (латиница), с обработкой диграфов
BAX_MULTI=[('iin','ur'),('in','ir'),('ee','oo'),('sh','kh'),('ch','k')]
BAX_SINGLE={'o':'a','a':'o','e':'o','y':'n','d':'t','k':'k','r':'r','m':'r',
            'n':'r','s':'s','l':'l','t':'t','p':'p','f':'f','q':'q','i':'i','g':'g'}
def bax_decode(w):
    out=''; i=0
    while i<len(w):
        for a,b in BAX_MULTI:
            if w.startswith(a,i): out+=b; i+=len(a); break
        else:
            out+=BAX_SINGLE.get(w[i],w[i]); i+=1
    return out

ANCHORS=[('oror','arar','можжевельник (araar)'),
         ('doary','taur','Телец/Taurus'),
         ('keerodal','koratu','кориандр'),
         ('kydain','kantairon','василёк/Centaurea'),
         ('kchdy','?','контроль-частое'),
         ('qokeedy','?','контроль-частое'),
         ('chedy','?','контроль-частое')]

def main():
    print("=== Якорные слова Бэкса через ЕГО отображение ===")
    for w,claim,gloss in ANCHORS:
        print(f"  {w:10s} -> '{bax_decode(w):10s}'  (заявлено: {claim:10s} = {gloss})")
    # скор всего Войнича под моделью латыни/итал/нем, декодированного Бэксом
    d=json.load(open(r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json",encoding='utf-8'))
    toks=[w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w]
    dec=' '.join(bax_decode(w) for w in toks[:8000])
    dec=re.sub(r'[^a-z ]','',dec)
    print("\n=== Скор Войнича, декодированного Бэксом (бит/симв; язык~-2.8, случайн~-5.6) ===")
    for f in ['latin','italian','german','english']:
        raw=open(os.path.join(REF,f+'.txt'),encoding='utf-8',errors='ignore').read()
        c=clean(raw); c=c[len(c)//10:len(c)//10+300000]
        lm=LM(c,3)
        tot=0;cnt=0
        for i in range(len(dec)-2):
            g=dec[i:i+3]
            import math
            num=lm.gram.get(g,0)+1; den=lm.ctx.get(g[:2],0)+lm.V
            tot+=math.log2(num/den);cnt+=1
        print(f"  {f}: {tot/cnt:.3f}")
    # частота EVA-x (критика Чешира: редчайший глиф получил частый звук v)
    s=''.join(toks)
    fr=collections.Counter(s)
    print(f"\nЧастоты глифов (проверка критики Чешира): x={fr.get('x',0)}, "
          f"o={fr.get('o',0)}, e={fr.get('e',0)}, y={fr.get('y',0)} — "
          f"x встречается {fr.get('x',0)} раз (Чешир дал ему частый v/u).")

if __name__=='__main__':
    main()
