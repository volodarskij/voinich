"""Find word matches forced by all minimum-cost alignments under two costs."""
from editions import *
def split(s):
    return [t for t in s.replace('{','').replace('}','').split() if t not in ('/','//')]
def known(t):return bool(re.fullmatch('[a-z]+',t))
def cost(x,y,c):
    out=[list(range(len(y)+1))]
    for i,a in enumerate(x,1):
        row=[i];prev=out[-1]
        for j,b in enumerate(y,1):
            row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+c*(a!=b)))
        out.append(row)
    return out
def must(x,y,c):
    n,m=len(x),len(y)
    if x==y:return {i:i for i,u in enumerate(x) if known(u)}
    if not n or not m:return {}
    f=cost(x,y,c); b=cost(x[::-1],y[::-1],c); opt=f[-1][-1]
    matches={}
    for i,a in enumerate(x):
        if not known(a):continue
        poss=[]
        for j in range(m+1):
            if f[i][j]+1+b[n-1-i][m-j]==opt:poss.append(-1)
            if j<m and f[i][j]+c*(a!=y[j])+b[n-i-1][m-j-1]==opt:poss.append(j)
        assert poss
        if len(poss)==1 and poss[0]>=0 and y[poss[0]]==a:matches[i]=poss[0]
    return matches
def firm(x,y):
    a=must(x,y,1);b=must(x,y,2)
    return a,b,{i:j for i,j in a.items() if b.get(i)==j}
def run():
    q,byloc,old,flags=align()
    rows=[];edges=[];codes=[];display=[];tally=Counter()
    for r in q:
        a=r['locus'];pg=r['page']
        z=split(clean(r['ZL']));t=split(clean(r['IT']))
        w1,w2,both=firm(z,t)
        cols=dict(byloc[a]);check={}
        for code in ['U','V']:
            if code not in cols or flags.get(a) not in ('same','renumbered'):continue
            other=split(cols[code])
            if not other or all(not known(w) for w in other):continue
            k=firm(z,other)[2]
            k2=firm(t,other)[2]
            check[code]={i for i,j in both.items() if i in k and k[i]==k2.get(j)}
        full=bool(z and z==t and len(both)==len(z))
        simple=bool(z and t and all(known(x) for x in z+t) and ''.join(z)==''.join(t))
        matched=set.intersection(*check.values()) if check else set()
        sample=' '.join(s if i in both else '·' for i,s in enumerate(z))
        counted=' '.join(s if i in matched else '·' for i,s in enumerate(z)) if check else ''
        same=len(both)
        assert all(z[i]==t[j] for i,j in both.items())
        rows.append((a,pg,r['ZL_type'],int(bool(z and t)),int(full),int(simple),len(z),len(t),sum(map(known,z)),len(w1),len(w2),same,int(bool(check)),same if check else 0,len(matched)))
        for i,j in both.items():
            edges.append((a,i+1,j+1,z[i],''.join(check),''.join(k for k in check if i in check[k])))
            tally[z[i]]+=1
        display.append((a,sample,counted))
    write('agreement.tsv','locus page type parallel full stream n_ZL n_IT clear_ZL forced_c1 forced_c2 both LSI_available review_sites supported_by_all_available',rows)
    write('aligned_words.tsv','locus ZL_group IT_group EVA LSI_checked LSI_agrees',edges)
    write('restricted.tsv','locus ZL_and_IT with_Grove_or_Stolfi',display)
    write('agreed_vocabulary.tsv','word frequency',sorted(tally.items(),key=lambda z:(-z[1],z[0])))
    print('all',list(map(sum,zip(*(r[3:] for r in rows)))),'distinct',len(tally))
    print('parallel',list(map(sum,zip(*(r[3:] for r in rows if r[3])))))
    print('first and disputed',[(a,s,c) for a,s,c in display if a in ('f1r.1','f69v.27','f71v.13','f73v.5')])
if __name__=='__main__':run()
def readable():
    q=read('agreement.tsv')
    assert len(q)==5386
    cols=['Манускрипт Войнича · Beinecke MS 408 · Совпадающие группы знаков',
          'Это условная запись EVA. Значения слов не установлены.',
          'Z  Группы, однозначно совпавшие у Зандбергена и Ландини и у Такахаси.',
          'С  Группы, для которых дополнительно совпали доступные варианты Столфи или Гроува.',
          'При наличии обоих дополнительных чтений проверены оба.',
          'Каждая точка · заменяет одну не подтверждённую этим критерием группу ZL.',
          'Границы групп в версиях различаются. Одна точка может соответствовать нескольким группам у другого редактора.',
          'Прочерк вместо строки означает, что сравнение недоступно.',
          'Исходные файлы доступны на https://www.voynich.nu/transcr.html',
          '']
    last=''
    for src,sel in zip(q,read('restricted.tsv'),strict=True):
        a=src['locus'];assert a==sel['locus']
        if last!=src['page']:last=src['page'];cols.extend(['',last,''])
        s=sel['ZL_and_IT'] if int(src['parallel']) else '—'
        alt=sel['with_Grove_or_Stolfi'] or '—'
        cols.extend([a+'  Z  '+s,' '*len(a)+'  С  '+alt,''])
    (B/'agreed.txt').write_text('\n'.join(cols))
if __name__=='__main__':readable()
