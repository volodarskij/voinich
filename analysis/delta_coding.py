# -*- coding: utf-8 -*-
"""
СВЕЖИЙ РЕВРЕЙМ: дельта-кодирование. Сообщение — в ПРАВКАХ между соседними словами,
а не в словах. Извлекаем операции правки (позиция+тип+глиф) между w_i и w_{i+1},
строим поток операций и проверяем: несёт ли он структуру, которой НЕТ у случайных
правок (=у генератора). Если поток операций языкоподобнее слов — там сигнал.
"""
import json, collections, math, random, statistics
random.seed(0)
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
MULTI=['cth','ckh','cph','cfh','ch','sh']
def units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i):o.append(m);i+=len(m);break
        else:o.append(w[i]);i+=1
    return o
def load_seq():
    d=json.load(open(CORPUS,encoding='utf-8')); seq=[]
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            seq.append(w)
    return seq

def edit_ops(a,b):
    """простые операции превращения a->b (по единицам). Возвращаем список токенов-операций."""
    ua,ub=units(a),units(b)
    # выравнивание по LCS-подобной DP
    n,m=len(ua),len(ub)
    dp=[[0]*(m+1) for _ in range(n+1)]
    for i in range(1,n+1):
        for j in range(1,m+1):
            dp[i][j]=dp[i-1][j-1]+1 if ua[i-1]==ub[j-1] else max(dp[i-1][j],dp[i][j-1])
    ops=[]; i,j=n,m
    while i>0 or j>0:
        if i>0 and j>0 and ua[i-1]==ub[j-1]: i-=1;j-=1  # copy (не операция-сигнал)
        elif j>0 and (i==0 or dp[i][j-1]>=dp[i-1][j]): ops.append('INS_'+ub[j-1]); j-=1
        else: ops.append('DEL_'+ua[i-1]); i-=1
    return ops[::-1]

def stream_stats(ops, name):
    fr=collections.Counter(ops)
    n=len(ops); H1=-sum((c/n)*math.log2(c/n) for c in fr.values())
    # условная энтропия H2 потока операций
    ctx=collections.Counter(); bi=collections.Counter()
    for a,b in zip(ops,ops[1:]): ctx[a]+=1; bi[(a,b)]+=1
    H2=-sum((c/sum(bi.values()))*math.log2(c/ctx[a]) for (a,b),c in bi.items())
    # доля повторяющихся 3-грамм (структура/паттерны)
    tri=collections.Counter(tuple(ops[i:i+3]) for i in range(len(ops)-2))
    rep=sum(c for t,c in tri.items() if c>=3)/max(1,len(ops)-2)
    print(f"  {name:18s}: операций {n}, типов {len(fr)}, H1={H1:.2f}, H2(усл)={H2:.2f}, повтор.3-грамм={rep:.3f}")
    return H1,H2,rep

def main():
    seq=load_seq()
    # реальный поток операций
    real_ops=[]
    for a,b in zip(seq,seq[1:]):
        # только близкие пары (иначе операции = полная замена, шум)
        real_ops.extend(edit_ops(a,b))
    print("Дельта-поток операций правки между соседними словами:")
    stream_stats(real_ops[:30000],"РЕАЛ Войнич")
    # baseline: перемешать порядок слов -> операции случайных пар
    sh=seq[:]; random.shuffle(sh)
    sh_ops=[]
    for a,b in zip(sh,sh[1:]): sh_ops.extend(edit_ops(a,b))
    stream_stats(sh_ops[:30000],"ПЕРЕМЕШАННЫЙ")
    print("\nЕсли у РЕАЛА H2(операций) НИЖЕ и повторность ВЫШЕ, чем у перемешанного —")
    print("поток правок структурирован => кандидат в скрытое сообщение (дельта-код).")
    # сравнение с энтропией самих СЛОВ (глифов)
    allg=[]
    for w in seq: allg.extend(units(w)); allg.append('.')
    ctx=collections.Counter();bi=collections.Counter()
    for a,b in zip(allg,allg[1:]): ctx[a]+=1;bi[(a,b)]+=1
    H2w=-sum((c/sum(bi.values()))*math.log2(c/ctx[a]) for (a,b),c in bi.items())
    print(f"\nДля сравнения: H2 самих глифов-слов = {H2w:.2f}")

if __name__=='__main__':
    main()
