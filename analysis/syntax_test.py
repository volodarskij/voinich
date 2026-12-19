# -*- coding: utf-8 -*-
"""
ЧТО МЫ УПУСКАЛИ: мы мерили МОРФОЛОГИЮ слова, но не СИНТАКСИС (порядок слов).
Настоящий закодированный ЯЗЫК несёт грамматику порядка: следующее слово предсказуемо
из предыдущего (высокая взаимная информация смежных слов). Бессмысленная генерация —
нет. Это СИГНАТУРА СМЫСЛА, которую нельзя подделать подгонкой ключа (ключа тут нет).

Мера: R = H1_word - H2_word  (снижение энтропии слова при знании предыдущего = сила
синтаксиса). Сравниваем на РАВНОМ числе токенов:
  Войнич | Naibbe-эталон (кодирует РЕАЛЬНУЮ латынь -> обязан иметь синтаксис) |
  генератор Тимма (без синтаксиса) | перемешанный (R=0).
Если R(Войнич) ≈ R(Naibbe) >> R(генератор/шафл) — в Войниче ЕСТЬ синтаксис (довод за смысл).
Если R(Войнич) ≈ R(генератор) — синтаксиса нет (довод за порождение).
"""
import os, sys, json, math, collections, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
sys.path.insert(0, os.path.join(BASE,"analysis"))
from gen_battery import load, generate, shuffle, toks
NAIBBE=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad\naibbe-cipher\encrypted\nathist_output_ciphertext_respaced.txt"

def H1(seq):
    c=collections.Counter(seq); n=len(seq)
    return -sum((v/n)*math.log2(v/n) for v in c.values())

def H2_cond(seq):
    """условная энтропия слова при известном предыдущем (по бигерам)."""
    bi=collections.Counter(zip(seq,seq[1:])); uni=collections.Counter(seq[:-1])
    n=sum(bi.values())
    H=0.0
    for (a,b),c in bi.items():
        p_ab=c/n; p_b_a=c/uni[a]
        H-=p_ab*math.log2(p_b_a)
    return H

def R_syntax(seq):
    """взаимная информация смежных слов = H1 - H2|prev. Больше -> сильнее порядок слов."""
    return H1(seq)-H2_cond(seq)

def load_naibbe():
    raw=open(NAIBBE,encoding='utf-8').read()
    return [w for w in raw.split() if w and '?' not in w]

def real_lang_words(name, n):
    import re, unicodedata
    raw=open(os.path.join(BASE,"data","ref",name+".txt"),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    return [w for w in re.sub(r'[^a-z ]',' ',t).split() if w][:n]

def main():
    lines=load(); voy=toks(lines)
    N=min(len(voy), 33000)
    voy=voy[:N]
    naibbe=load_naibbe()[:N]
    gen=toks(generate(lines))[:N]
    shuf=voy[:]; random.shuffle(shuf)
    latin=real_lang_words('latin', N)
    italian=real_lang_words('italian', N)

    # ПРАВИЛЬНАЯ мера синтаксиса (смещение сокращается сравнением со СВОИМ шафлом):
    #   ΔH = H2|пред(перемешать себя) − H2|пред(как есть).  >0 = порядок слов несёт информацию.
    def selfshuf_delta(seq, trials=5):
        base=H2_cond(seq); ds=[]
        for _ in range(trials):
            s=seq[:]; random.shuffle(s); ds.append(H2_cond(s)-base)
        return base, sum(ds)/len(ds)

    print(f"Равный размер выборок: {N} токенов")
    print("ΔH = насколько РЕАЛЬНЫЙ порядок снижает энтропию следующего слова ниже своего же шафла")
    print("(смещение малой выборки сокращается: словарь тот же). >0 = есть порядок слов.\n")
    print(f"{'корпус':22s} {'H2|пред':>9} {'ΔH синтаксис':>13} {'тип/токен':>10}")
    print("-"*58)
    res={}
    def row(name, seq):
        base,d=selfshuf_delta(seq); tt=len(set(seq))/len(seq)
        print(f"{name:22s} {base:9.2f} {d:13.3f} {tt:10.3f}")
        res[name]=d; return d
    r_lat=row("латынь (реальная)", latin)
    r_ita=row("итал. (реальная)", italian)
    r_nai=row("Naibbe (шифр латыни)", naibbe)
    r_voy=row("ВОЙНИЧ", voy)
    r_gen=row("генератор Тимма", gen)
    print()
    print("ЧТЕНИЕ (ΔH = биты информации в ПОРЯДКЕ слов):")
    print(f"  реальные языки:  латынь {r_lat:.2f} | итал. {r_ita:.2f}   (сильный порядок слов)")
    print(f"  Naibbe (шифр реальной латыни): {r_nai:.2f}   (сколько синтаксиса переживает verbose)")
    print(f"  ВОЙНИЧ:          {r_voy:.2f}")
    print(f"  генератор Тимма: {r_gen:.2f}   (порождение без синтаксиса)")
    print()
    print(f"  Ключевой разрыв: несёт ли Войнич ({r_voy:.2f}) столько же порядка, сколько")
    print(f"  осмысленный шифр Naibbe ({r_nai:.2f})? Если ДА и >> генератора ({r_gen:.2f}) — синтаксис ЕСТЬ.")

if __name__=='__main__':
    main()
