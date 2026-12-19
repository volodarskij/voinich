from pair import *
llcost=ll
out=[];same=[];interval=[];star=[]
for book in ('ZL','IT'):
    rng=np.random.default_rng(81)
    rows=read('modifiers/'+book);p=read('recurrence/'+book)
    for r,b in zip(rows,p):r['res']=int(r['bit'])-float(b['base'])
    lines=read('grid16/'+book)
    for page in [A,B,'f114v']:
        tt=[r for r in rows if r['page']==page and r['kind']=='D']
        ll=[g for g in lines if g['page']==page]
        for lo,hi in [(1,22),(23,60)]:
            v=[r for r in tt if lo<=int(r['line'])<=hi]
            interval.append([book,page,lo,hi,len(v),sum(int(r['bit']) for r in v),round(sum(r['res'] for r in v),4)])
        if page==A:continue
        for unit in ('line','block'):
            blocks=[[]]
            for g in ll:
                if unit=='line' or g['linked']=='0':blocks.append([])
                blocks[-1].append(g['line'])
            blocks=[t for t in blocks if t]
            groups=[[(int(r['bit']),r['res']) for r in tt if r['line'] in b] for b in blocks]
            # Shuffle intact blocks, allowing cuts at any original line boundary.
            vals=np.array([[sum(int(r['bit']) for r in tt if r['line']==g['line']),sum(r['res'] for r in tt if r['line']==g['line']),sum(1 for r in tt if r['line']==g['line'])] for g in ll])
            labels=np.array([i for i,t in enumerate(blocks) for _ in t])
            perm=rng.random((9999,len(blocks)))[:,labels].argsort(1,kind='stable')
            seq=vals[np.vstack((np.arange(len(ll)),perm))].cumsum(1)
            n=len(tt);s=seq[0,-1,0];total=seq[0,-1,1]
            a,b,c=seq.transpose(2,0,1)
            ok=(c>=8)&(c<=n-8);c=np.clip(c,1,n-1)
            for tag,v in [('raw',(llcost(a,c)+llcost(s-a,n-c)-llcost(s,n))/np.log(2)),('residual',abs(b-total*c/n)/np.sqrt(c*(1-c/n)))]:
                v[~ok]=-np.inf
                mx=v.max(1);out.append([book,page,unit,tag,ll[v[0].argmax()]['line'],round(mx[0],5),np.mean(mx>=mx[0]-1.e-8)])
    dd=[r for r in rows if r['page']==B and r['kind']=='D']
    for k in sorted(set((r['left'][-1],r['base']) for r in dd)):
        v=[[r for r in dd if (r['left'][-1],r['base'])==k and (int(r['line'])<=22)==top]for top in (True,False)]
        if all(v):same.append([book,*k,*[' '.join(r['line']+'.'+r['word']+'='+r['left']+'_'+('d' if r['bit']=='1' else '')+r['base'] for r in z)for z in v]])
    for method in ('row','nearest'):
        starts=[(int(r['loc'].split('.')[1]),r['fill']) for r in read('stage29/images/lines_scored') if r['book']==book and r['map']==method and r['loc'].startswith(B+'.') and r['star']=='1']
        for (u,f),(v,_) in zip(starts,starts[1:]+[(46,'')]):
            bits=''.join(r['bit'] for r in dd if u<=int(r['line'])<v)
            star.append([book,method,u,v-1,f,len(bits),bits.count('1'),bits])
save('shuffle','book page unit metric cutAfter max p',out)
save('both','book ending base upper lower',same)
save('halves','book page from to n ones residualSum',interval)
save('stars','book method start end filled n ones bits',star)
