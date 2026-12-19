from pilot import *
def contact(rows):
    observed=[]; heads=[]; left=[]; tags=[]; prev_id=[]
    for r in rows:
        prev=-1
        for i,w in enumerate(r.words):
            f,s=parse(w)
            if s<0:prev=-1;continue
            k='end' if i==len(r.words)-1 else 'first' if i==0 else 'inside'
            heads.append(r.words[i+1][:1] if i<len(r.cuts) and r.cuts[i] not in ('<->','<~>') else '')
            have_prev=(i and r.cuts[i-1] not in ('<->','<~>'))
            left.append(r.words[i-1][-1:] if have_prev else '')
            prev_id.append(prev if have_prev else -1)
            prev=len(observed)
            tags.append((r.name,i,r.end))
            observed.append((r.p,k,f,s))
    return observed,np.array(heads),np.array(left),np.array(prev_id),tags
def showcontact(rows):
    obs,h,l,pr,t=contact(rows)
    Y=perm(obs,lambda p,k,f,s:(p,k,f),n=999)
    d=np.array([i[2]=='d' for i in obs])
    e=np.array([i[1]=='end' for i in obs])
    prev=np.broadcast_to(l=='n',Y.shape).copy()
    prev[:,pr>=0]=np.isin(Y[:,pr[pr>=0]],[2,3])
    for mask,title in [(True,'all'),(d,'d'),(~d,'non-d'),(e,'end'),(d&e,'end-d')]:
        for x,nm in [(h=='a','next-a'),(h=='d','next-d'),(prev,'prev-n')]:
            for y,sm in [(np.isin(Y,[1,5]),'r'),(Y==2,'aiin'),(Y==0,'am'),(Y==4,'al'),(Y==3,'ain')]:
                z=(mask&x&y).sum(axis=1)
                if z.max():print(title,nm,sm,z[0],round(z[1:].mean(),1),round((z[0]-z[1:].mean())/(z[1:].std()+1e-10),1))
if __name__=='__main__':showcontact(data())
