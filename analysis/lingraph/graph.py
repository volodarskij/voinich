"""Two graph layers. No bridges across excluded words, and no imputed edges."""
from run import center,similarity
from corpus import *
import numpy as np
from itertools import combinations
from collections import defaultdict
import xml.etree.ElementTree as ET
OUT=D/'out'
def ranks(a):
    s=-a.copy();np.fill_diagonal(s,np.inf)
    return np.argsort(np.argsort(s,kind='stable',axis=1),axis=1)+1
def mask(sim,k=5):
    q=ranks(sim)<=k
    return q&q.T
def links(sims,k=5):
    return np.logical_and.reduce([mask(s,k) for s in sims])
def upper(g):
    return [(int(i),int(j)) for i,j in zip(*np.where(np.triu(g,1)))]
def load(name):
    with np.load(OUT/f'{name}.npz',allow_pickle=False) as z:return dict(z)
def groups(g):
    unused=set(range(len(g)));components=[]
    while unused:
        todo={min(unused)};seen=set()
        while todo:
            i=todo.pop();seen.add(i)
            todo.update(set(map(int,np.flatnonzero(g[i])))-seen)
        unused-=seen;components.append(sorted(seen))
    return sorted(components,key=lambda x:(-len(x),x))
def endpoint(a,b):return int(a[0]==b[0])+int(a[-1]==b[-1])
def describe(words,g,ref,tag):
    hits=int((g&ref).sum()//2)
    same=Counter(endpoint(words[i],words[j]) for i,j in upper(g))
    cc=groups(g)
    return dict(graph=tag,edges=len(upper(g)),shared=hits,jaccard=hits/(np.sum(ref|g)//2),
              both=same[2],one=same[1],neither=same[0],components=len(cc),isolated=sum(len(c)==1 for c in cc),largest=len(cc[0]))
def xml(name,nodes,edges,directed,weight):
    root=ET.Element('graphml',xmlns='http://graphml.graphdrawing.org/xmlns')
    types={}
    for kind,table,prefix in [('node',nodes,'n'),('edge',edges,'e')]:
        for i,k in enumerate(table[0]):
            if k in ['source','target']:continue
            val=table[0][k]
            t='long' if isinstance(val,int) else ('double' if isinstance(val,float) else 'string')
            types[kind,k]=key=prefix+str(i)
            ET.SubElement(root,'key',{'for':kind,'id':key,'attr.name':'weight' if k==weight else k,'attr.type':t})
    graph=ET.SubElement(root,'graph',edgedefault='directed' if directed else 'undirected')
    for kind,table in [('node',nodes),('edge',edges)]:
        for i,row in enumerate(table):
            attrs=dict(id=row['label']) if kind=='node' else dict(id='e'+str(i),source=row['source'],target=row['target'])
            x=ET.SubElement(graph,kind,**attrs)
            for k,v in row.items():
                if k not in ['source','target']:ET.SubElement(x,'data',key=types[kind,k]).text=str(v)
    ET.indent(root)
    ET.ElementTree(root).write(OUT/name,encoding='utf-8',xml_declaration=True)
def main():
    words,slots=inputs()
    a,b=[load(e) for e in EDS]
    for v in (a,b):
        assert v['words'].tolist()==words
        np.testing.assert_allclose(similarity(v['table']),v['sim'],atol=1.e-10)
    sims=[u['sim'] for u in (a,b)]
    ref=links(sims)
    rs=list(map(ranks,sims))
    dense=links([load(e+'_dense')['sim'] for e in EDS])
    init=mask(load('ZL_init')['sim'])
    cases={'both':ref,'ZL':mask(sims[0]),'IT':mask(sims[1]),'dense':dense,'init':init,
         'no_first':links([a['drop'],b['drop']]),'k3':links(sims,3),'k10':links(sims,10)}
    for names,key in [(SEEDS,'seeds'),(['left','right'],'ways'),(['odd','even'],'halves')]:
        for i,n in enumerate(names):cases[str(n)]=links([a[key][i],b[key][i]])
    cases['all_pairs']=~np.eye(len(words),dtype=bool)
    write(OUT/'controls.tsv',[describe(words,g,ref,k) for k,g in cases.items()])
    cc=groups(ref)
    ids={i:j for j,c in enumerate(cc,1) for i in c}
    counts={(ed,part):Counter(w for row in rows(ed,part).values() for w in (row if part=='test' else row[1:-1])) for ed in EDS for part in ['train','test']}
    nodes=[dict(label=w,component=ids[i],size=len(cc[ids[i]-1]),degree=int(ref[i].sum()),
             **{ed+'_'+p:c[w] for (ed,p),c in counts.items()}) for i,w in enumerate(words)]
    write(OUT/'nodes.tsv',nodes)
    edges=[];evidence=[];allpairs=[]
    ta,tb=[center(x['table']) for x in [a,b]]
    for i,j in combinations(range(len(words)),2):
        x,y=words[i],words[j]
        item=dict(source=x,target=y,mean=float((sims[0][i,j]+sims[1][i,j])/2),
            zl=float(sims[0][i,j]),it=float(sims[1][i,j]),
            zl_ab=int(rs[0][i,j]),zl_ba=int(rs[0][j,i]),it_ab=int(rs[1][i,j]),it_ba=int(rs[1][j,i]),
            ends=endpoint(x,y),seeds=sum(int(cases[str(s)][i,j]) for s in SEEDS),dense=int(dense[i,j]),init=int(init[i,j]),
            halves=int(cases['odd'][i,j])+int(cases['even'][i,j]))
        allpairs.append(dict(item,linked=int(ref[i,j])))
        if not ref[i,j]:continue
        # Examples shared across readings, favour high benefit to the less favoured word.
        select=sorted(range(len(slots)),key=lambda t:-min(ta[i,t],tb[i,t],ta[j,t],tb[j,t]))
        found=[]
        for t in select:
            r=slots[t]
            if r['source'] in (x,y):continue
            if r['id'].split('.')[0] in found:continue
            found.append(r['id'].split('.')[0])
            evidence.append(dict(source=x,target=y,slot=t+1,original=r['source'],**{k:v for k,v in r.items() if k!='source'},zl_a=ta[i,t],zl_b=ta[j,t],it_a=tb[i,t],it_b=tb[j,t]))
            if len(found)==1:item.update(slot=t+1,locus=r['id'],position=r['position'])
            if len(found)==3:break
        assert len(found)==3
        edges.append(item)
    edges.sort(key=lambda r:-r['mean'])
    write(OUT/'similar.tsv',edges)
    write(OUT/'evidence.tsv',evidence)
    write(OUT/'all_pairs.tsv',allpairs)
    xml('similar.graphml',nodes,edges,False,'mean')
    for ed in EDS:
        adj=[{k:int(v) if k in ('n','leaves','train_n','uncertain') else v for k,v in row.items() if k!='ed'}
            for row in read(D/'adj/edges.tsv') if row['ed']==ed]
        xml('adjacent_'+ed+'.graphml',nodes,adj,True,'n')
    print(len(nodes),'nodes',len(edges),'similarity edges')
    for c in cc[:8]:print(len(c),' '.join(words[i] for i in c))
if __name__=='__main__':main()
