"""Manufacture covered ciphertexts and save the scoring answers in a separate file."""
from linguistic import *
import gzip
def write(path,data):
    with gzip.GzipFile(str(path),mode='wb',mtime=0) as f:f.write(json.dumps(data,separators=(',',':')).encode())
def main():
    rng=random.Random(64611121)
    carrier=[w for p,l in pages('ZL').items() if l[0][0].q in SPLIT[0] for _,words in l for w in words if 3<=len(w)<=9]
    jobs=[(lang,mode,0.,0) for lang,mode in zip(('la','it','de','h19'),('replace','insert','vertical','mirror'))]
    jobs+=[('de','replace',.13,0),('la','vertical',.08,0),('it','insert',0.,1),('h19','mirror',0.,1)]
    rng.shuffle(jobs)
    answers={};manifest=[]
    for i,(tag,mode,p,shuffle) in enumerate(jobs):
        name=f'X{i+1:02d}'
        backwards=rng.choice((1,-1));code=''.join(rng.sample(ALPH[tag],19))
        lookup=dict(zip(code,EVA))
        text=source(tag)
        start=rng.randrange(len(text)-4400);cursor=start
        splits=[[],[],[]]
        for part,npage in enumerate([20,10,14]):
            for k in range(npage):
                page='s'+str(part+1)+'-'+str(k+1)
                plain=text[cursor:cursor+100];cursor+=len(plain)
                if shuffle:plain=''.join(rng.sample(plain,len(plain)))
                given=''.join(rng.choice(ALPH[tag]) if rng.random()<p else c for c in plain)
                signals=''.join(lookup[c] for c in given)
                splits[part].append((page,plain,given))
                lines=[]
                for j in range(0,len(signals),10):
                    left=[];right=[]
                    for c in signals[j:j+10]:
                        a=rng.choice(carrier);pos=rng.randrange(len(a)+(mode=='insert'))
                        if mode=='insert':b=a[:pos]+c+a[pos:]
                        else:
                            while a[pos]==c:
                                a=rng.choice(carrier);pos=rng.randrange(len(a))
                            b=a[:pos]+c+a[pos+1:]
                        left.append(a);right.append(b)
                    if mode=='vertical':lines.extend([left,right])
                    elif mode=='mirror':
                        for j0 in (0,5):lines.append(left[j0:j0+5]+right[j0:j0+5][::-1])
                    else:
                        words=list(itertools.chain(*zip(left,right)))
                        lines.extend([words[:10],words[10:]])
                if backwards==-1:lines=[row[::-1] for row in lines[::-1]]
                if k==0:batch={}
                batch[page]=lines
            fn=B/f'cases/{name}_{part}.json.gz'
            write(fn,batch);manifest.append([name,part,sha(fn)])
        answers[name]=dict(lang=tag,method=mode,noise=p,shuffle=shuffle,direction=backwards,code=code,start=start,splits=splits)
    write(B/'cases/answers.json.gz',answers)
    tsv(B/'cases/manifest.tsv','case split sha256',manifest+[['answers','-',sha(B/'cases/answers.json.gz')]])
if __name__=='__main__':main()
