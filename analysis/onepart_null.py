# -*- coding: utf-8 -*-
"""
АДВЕРСАРИАЛЬНАЯ ПРОВЕРКА сигнала одночастности (onepart_test: Войнич z_cp=+3.6).

Альтернативные объяснения сигнала БЕЗ кодовой книги:
  (a) слотовая грамматика: композиция глифов = грамматика -> похожее написание
      -> похожее поведение (наша же доказанная структура);
  (b) само-цитирование Тимма: текст порождён блужданием по ED<=1-графу
      -> орфографические соседи автоматически делят контексты.

Проверка 1: детектор на НУЛЬ-модели gen_graphwalk (реальные словоформы, блуждание,
            никакой семантики). Если z ~ +3.6 — сигнал Войнича объясним порождением.
Проверка 2: Войнич, пары ТОЛЬКО внутри класса первого глифа (контроль шаблонного слоя),
            орфография сравнивается по ХВОСТАМ. Если сигнал жив — он глубже грамматики.
"""
import sys, os, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import morph
from onepart_test import cosine, lev, common_prefix, ranks, pearson, glyph_units, voynich_occ
from gen_battery import load
from gen_graphwalk import generate_walk
random.seed(9)

def occ_from_lines(lines):
    seen={}; occ=[]
    for fo,lang,ws in lines:
        if fo not in seen: seen[fo]=len(seen)
        ch=seen[fo]
        st=[morph.segment(w)[1] for w in ws]
        for i,s in enumerate(st):
            if not s: continue
            l=st[i-1] if i>0 and st[i-1] else None
            r=st[i+1] if i<len(st)-1 and st[i+1] else None
            occ.append((s,ch,l,r))
    return occ

def analyze2(name, occ, nperm=200, minfreq=10, topn=350, same_first=False):
    freq=collections.Counter(s for s,_,_,_ in occ)
    stems=[s for s,c in freq.most_common() if c>=minfreq and len(glyph_units(s))>=2][:topn]
    S=set(stems); N=len(stems)
    profA={s:collections.Counter() for s in stems}
    profB={s:collections.Counter() for s in stems}
    for s,ch,l,r in occ:
        if s not in S: continue
        P=profA if ch%2==0 else profB
        if l: P[s][('L',l)]+=1
        if r: P[s][('R',r)]+=1
    U={s:tuple(glyph_units(s)) for s in stems}
    pairs=[]; simv=[]; cpv=[]; edv=[]
    for i in range(N):
        for j in range(i+1,N):
            a,b=stems[i],stems[j]
            ua,ub=U[a],U[b]
            if same_first:
                if ua[0]!=ub[0]: continue
                ua,ub=ua[1:],ub[1:]
                if not ua or not ub: continue
            sim=0.5*(cosine(profA[a],profB[b])+cosine(profB[a],profA[b]))
            pairs.append((i,j)); simv.append(sim)
            cpv.append(common_prefix(ua,ub)); edv.append(-lev(ua,ub))
    if len(pairs)<50:
        print(f"[{name}] слишком мало пар ({len(pairs)})"); return
    rs=ranks(simv)
    def rankmap(v):
        rv=ranks(v); m=collections.defaultdict(list)
        for val,r in zip(v,rv): m[val].append(r)
        return {val:sum(rr)/len(rr) for val,rr in m.items()}
    pair_id={p:k for k,p in enumerate(pairs)}
    present=set()
    for (i,j) in pairs: present.add(i); present.add(j)
    bands=collections.defaultdict(list)
    for i in present:
        first=U[stems[i]][0] if same_first else ''
        bands[(first,min(9,int(math.log2(freq[stems[i]]))))].append(i)
    def mantel(orv):
        rm=rankmap(orv); ro=[rm[v] for v in orv]
        obs=pearson(rs,ro); nulls=[]
        for _ in range(nperm):
            p=list(range(N))
            for _,g in bands.items():
                gg=g[:]; random.shuffle(gg)
                for a,b in zip(g,gg): p[a]=b
            v=[]
            ok=True
            for (i,j) in pairs:
                a,b=p[i],p[j]
                k=pair_id.get((a,b) if a<b else (b,a))
                if k is None: ok=False; break
                v.append(rm[orv[k]])
            if not ok: continue
            nulls.append(pearson(rs,v))
        if len(nulls)<30: return obs,float('nan')
        mu=sum(nulls)/len(nulls); sd=math.sqrt(sum((x-mu)**2 for x in nulls)/len(nulls)) or 1e-9
        return obs,(obs-mu)/sd
    r_cp,z_cp=mantel(cpv)
    r_ed,z_ed=mantel(edv)
    buck=collections.defaultdict(list)
    for k,(i,j) in enumerate(pairs):
        d=-edv[k]
        buck['ED1' if d==1 else 'ED2' if d==2 else 'ED3' if d==3 else 'ED4+'].append(simv[k])
    print(f"\n[{name}] основ: {N}, пар: {len(pairs)}")
    print(f"  Мантель: common-prefix rho={r_cp:+.3f} z={z_cp:+.1f} | edit-dist rho={r_ed:+.3f} z={z_ed:+.1f}")
    for b in ['ED1','ED2','ED3','ED4+']:
        v=buck[b]
        if v: print(f"    контекст-сходство {b:5s}: {sum(v)/len(v):.4f} (n={len(v)})")

def main():
    print("АДВЕРСАРИАЛЬНАЯ ПРОВЕРКА сигнала одночастности")
    # Проверка 1: нуль-модель порождения (3 сида)
    lines=load()
    for k in range(3):
        gen=generate_walk(lines)
        analyze2(f"НУЛЬ graphwalk #{k+1} (без кодовой книги)", occ_from_lines(gen))
    # Проверка 2: Войнич внутри класса первого глифа
    vocc=voynich_occ()
    analyze2("ВОЙНИЧ (все пары) — реплика", vocc)
    analyze2("ВОЙНИЧ внутри класса 1-го глифа, орфография по хвостам", vocc, same_first=True)

if __name__=='__main__':
    main()
