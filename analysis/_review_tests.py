# -*- coding: utf-8 -*-
import re, collections, math, json

# ---------- 1. v101 one-glyph entropy ----------
def char_entropy(tokens, order):
    text='.'.join(tokens)+'.'
    if order==0: return math.log2(len(set(text)))
    ctx=collections.Counter(); joint=collections.Counter()
    for i in range(len(text)-order+1):
        ctx[text[i:i+order-1]]+=1; joint[text[i:i+order]]+=1
    tot=sum(joint.values()); H=0.0
    for j,cj in joint.items():
        H-=(cj/tot)*math.log2(cj/ctx[j[:-1]])
    return H

v101=open(r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\voyn_101.txt",encoding='utf-8',errors='replace').read()
toks=[]
for line in v101.splitlines():
    m=re.match(r'<[^>]+>(.*)',line)
    if not m: continue
    body=re.sub(r'[<][^>]*[>]','',m.group(1))
    for w in re.split(r'[.,\s=\-]+',body):
        w=w.strip()
        if w and '?' not in w and '*' not in w and '%' not in w:
            toks.append(w)
print("=== v101 one-glyph transliteration ===")
print("tokens:",len(toks),"types:",len(set(toks)),"alphabet:",len(set(''.join(toks))))
print("h1=%.2f h2=%.2f h3=%.2f"%(char_entropy(toks,1),char_entropy(toks,2),char_entropy(toks,3)))

# ---------- 2. label vs paragraph from IVTFF ----------
SRC=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ZL3b-n.txt"
locus=re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+[a-z]?)[,;]([@&+*=])([PLCR])([a-z0-9]?)>')
def strip(s):
    s=re.sub(r'<[^>]*>','',s); s=re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]',r'\1',s)
    s=re.sub(r'\{[^}]*\}','',s); s=re.sub(r'@\d+;','?',s); return s
cls=collections.defaultdict(list)
for line in open(SRC,encoding='utf-8'):
    m=locus.match(line)
    if not m: continue
    kind=m.group(4)
    txt=strip(line[m.end():]).replace(',','.')
    ws=[w for w in re.split(r'[.\s]+',txt.strip()) if w and '?' not in w and '*' not in w]
    cls[kind].extend(ws)
print("\n=== locus classes (tokens) ===")
for k in ['P','L','C','R']:
    ws=cls[k]
    if not ws: continue
    ml=sum(len(w) for w in ws)/len(ws)
    print(f"  {k}: {len(ws)} tokens, {len(set(ws))} types, mean len {ml:.2f}")
para=set(cls['P']); lab=cls['L']
inpara=sum(1 for w in lab if w in para)
print(f"\nLabel tokens also occurring in paragraph text: {inpara}/{len(lab)} = {100*inpara/len(lab):.1f}%")
print(f"Label types: {len(set(lab))}; label hapax vs paragraph:")
lc=collections.Counter(lab)
print(f"  label tokens appearing only once among labels: {sum(1 for w,c in lc.items() if c==1)}/{len(set(lab))}")
# label word-length distribution vs paragraph
def lenstats(ws):
    L=[len(w) for w in ws]; m=sum(L)/len(L); v=sum((x-m)**2 for x in L)/len(L); return m,v
mp,vp=lenstats(cls['P']); ml_,vl=lenstats(lab)
print(f"  paragraph len mean {mp:.2f} var {vp:.2f}; label len mean {ml_:.2f} var {vl:.2f}")
