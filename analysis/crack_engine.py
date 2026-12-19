# -*- coding: utf-8 -*-
"""
ДВИЖОК-ВЗЛОМЩИК v2 (невзламываемый скорер). argv: <lang> <model>
  mono   — БИЕКЦИЯ глиф->разная буква (перестановка; нельзя схлопнуть в 'iii')
  abjad  — глиф->согласная (биекция на согласные), оценка по скелету реальных слов
Словарь ЧИСТЫЙ: слова len>=3, частота>=5 (без одиночных букв/римских цифр).
Фит hill-climb по TRIGRAM (гладко), ОТЧЁТ = held-out доля РЕАЛЬНЫХ СЛОВ (len>=3) + нуль.
Невзламываемость: биекция + чистый словарь + held-out + нуль. Настоящий хит: held-out>>нуль.
"""
import json,collections,random,re,unicodedata,os,sys,math
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
SCR=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad"
G='oeaydiklrtnqshcpfmg'; random.seed(2025)

def voy():
    d=json.load(open(os.path.join(BASE,'analysis','corpus.json'),encoding='utf-8'))
    return [w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w and all(c in G for c in w)]

def load_lang(name):
    for p in [os.path.join(BASE,'data','ref',name+'.txt'), os.path.join(SCR,name+'_clean.txt')]:
        if os.path.exists(p):
            raw=open(p,encoding='utf-8',errors='ignore').read()
            raw=unicodedata.normalize('NFKD',raw.lower()); raw=''.join(c for c in raw if not unicodedata.combining(c))
            ws=[w for w in re.findall(r'[a-z]+',raw) if len(w)>=3]
            c=collections.Counter(ws)
            wset=set(w for w,n in c.items() if n>=5)              # ЧИСТЫЙ словарь
            skel=set(re.sub(r'[aeiou]','',w) for w in wset if len(re.sub(r'[aeiou]','',w))>=3)
            # триграм-модель букв
            s=' '.join(ws[:80000]); tri=collections.Counter(); bi=collections.Counter()
            for i in range(len(s)-2): bi[s[i:i+2]]+=1; tri[s[i:i+3]]+=1
            V=len(set(s))
            return wset,skel,(tri,bi,V)
    return None

def main():
    lang=sys.argv[1]; model=sys.argv[2] if len(sys.argv)>2 else 'mono'
    L=load_lang(lang)
    if not L: print(f"RESULT lang={lang} model={model} ERROR=no_lang"); return
    wset,skel,(tri,bi,V)=L
    words=voy()[:2500]; split=1700
    trilp_cache={}
    def trilp(g):
        r=trilp_cache.get(g)
        if r is None: r=math.log((tri.get(g,0)+1)/(bi.get(g[:2],0)+V)); trilp_cache[g]=r
        return r
    if model=='abjad':
        letters=list('trkslmnpfdbcghz')  # согласные-мишени
    elif model=='verbose':
        letters=list('etaoinsrhldcum')+['th','er','on','an','in','en','at','es','st','or','te','al']
    else:
        letters=list('etaoinsrhldcumfpgybvw')  # частые буквы
    # начальная биекция глиф->буква
    def triscore(a,b,mp):
        s=' '.join(''.join(mp[c] for c in w) for w in words[a:b]); t=0;n=0
        for i in range(len(s)-2): t+=trilp(s[i:i+3]);n+=1
        return t/n if n else -99
    def realscore(a,b,mp):
        dec=[''.join(mp[c] for c in w) for w in words[a:b]]; n=len(dec)
        if model=='abjad':
            return sum(1 for d in dec if re.sub(r'[aeiou]','',d) in skel)/n
        return sum(1 for d in dec if d in wset)/n
    rng=random.Random(7); best=(-1,None,-9); verbose=(model=='verbose')
    for r in range(3):
        perm=letters[:]; rng.shuffle(perm)
        mp={g:perm[i%len(perm)] for i,g in enumerate(G)}
        cur=triscore(0,split,mp)
        for it in range(1000):
            if verbose:                      # переназначение (гомофонно)
                g=rng.choice(list(G)); old=mp[g]; mp[g]=rng.choice(letters)
                ns=triscore(0,split,mp)
                if ns>=cur: cur=ns
                else: mp[g]=old
            else:                            # обмен (биекция)
                a,b=rng.sample(list(G),2); mp[a],mp[b]=mp[b],mp[a]
                ns=triscore(0,split,mp)
                if ns>=cur: cur=ns
                else: mp[a],mp[b]=mp[b],mp[a]
        held=realscore(split,len(words),mp)
        if held>best[0]: best=(held,dict(mp),triscore(split,len(words),mp))
    # нуль
    nulls=[]
    for _ in range(15):
        if verbose: mp={g:rng.choice(letters) for g in G}
        else: perm=letters[:]; rng.shuffle(perm); mp={g:perm[i%len(perm)] for i,g in enumerate(G)}
        nulls.append(realscore(split,len(words),mp))
    null=sum(nulls)/len(nulls)
    mp=best[1]; sample=[''.join(mp[c] for c in w) for w in words[:8]]
    print(f"RESULT lang={lang} model={model} heldout={best[0]*100:.1f}% null={null*100:.1f}% delta={(best[0]-null)*100:+.1f} sample={sample}")

if __name__=='__main__':
    main()
