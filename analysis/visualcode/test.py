from extract import *
rng=np.random.default_rng(74)
out=[]
def test(group,x,y,tag):
    a=np.array(x,float);b=np.array(y,float)
    ids=defaultdict(list)
    for i,k in enumerate(group):ids[k].append(i)
    order=np.tile(np.arange(len(a)),(2000,1))
    for ix in ids.values():
        a[ix]-=a[ix].mean();b[ix]-=b[ix].mean()
        order[1:,ix]=rng.permuted(order[1:,ix],axis=1)
    den=np.linalg.norm(a)*np.linalg.norm(b)
    if not den:return
    v=(a[order]*b).sum(1)/den
    out.append([*tag,len(a),sum(len(ix) for ix in ids.values() if len(ix)>1),round(v[0],5),np.mean(abs(v)>=abs(v[0])-1e-10)])
pages=read('pages.tsv')
for book in ('ZL','IT'):
    for k in ('q','d'):
        for feature in ('heads','blueHead','redHead','sides','root','red','green','blue','dark','drawing','paint'):
            t=[a for a in pages if a['raters']=='2' and a[feature] not in ('?','') and int(a[book+k.upper()])>0]
            test([(a['quire'],a['hand']) for a in t],[a[feature] for a in t],[a[book+'S'+k] for a in t],[book,k,'plants',feature])
    lines=read('../stage29/images/lines_scored.tsv')
    residual=defaultdict(list)
    for r in read('../recurrence/'+book+'.tsv'):
        residual[r['kind'],r['page']+'.'+r['line']].append(int(r['bit'])-float(r['base']))
    for k in 'QD':
        for mode in ('row','nearest'):
            for feat in ('star','fill'):
                t=[a for a in lines if a['book']==book and a['map']==mode and a[feat]!='-' and residual[k,a['loc']]]
                test([a['loc'].split('.')[0] for a in t],[a[feat] for a in t],[np.mean(residual[k,a['loc']]) for a in t],[book,k,'stars_'+mode,feat])
for r in out:r.append(min(1,len(out)*r[-1]))
save('tests','book kind sample feature n matched correlation p bonferroni',out)
