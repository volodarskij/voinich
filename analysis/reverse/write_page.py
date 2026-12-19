"""Generate a fresh text-only page. No template or held-out conditioning words."""
import argparse,json,sys
from pathlib import Path
import numpy as np
from corpus import ROOT
sys.path.insert(0,str(ROOT/'neural'))
from model import ABC,BOS,EOS,torch,restore,locations
from feedback.run import Tracker
from free.generate import draw,role

def blank(lang,seed):
    grid=json.loads((ROOT/'free/distributions.json').read_text())[lang]
    rng=np.random.default_rng([seed,0])
    count=draw(rng,grid['lines'])
    age=1
    lines=[]
    for j in range(count):
        head=age==1
        end=j==count-1 or rng.random()<grid['next_paragraph'][min(age,8)-1]
        width=draw(rng,grid['sizes'][role(head,end)] or grid['sizes']['all'])
        lines.append(dict(head=head,end=end,words=['*']*width))
        age=1 if end else age+1
    return dict(lang=lang,lines=lines)

@torch.inference_mode()
def generate(net,lang,seed,policy):
    page=blank(lang,seed)
    rng=np.random.default_rng([seed,1])
    memory=Tracker(1,'layers')
    ids=np.array([0])
    state=None
    for j,i,mask,flags in locations(page):
        assert mask=='*'
        c=np.array([BOS])
        word=''
        while True:
            out,state=net(torch.tensor([[[int(c[0]),*flags]]]),state)
            p=out[0].double().softmax(-1).numpy()
            u,v=memory.predict(ids,c,p)
            dist={'neural':p,'feedback':u,'tempered':.75*u+.25*v,'layers':v}[policy]
            selected=rng.choice(EOS+1,p=dist[0])
            memory.update(ids,c,p,u,np.array([selected]))
            if selected==EOS:break
            word+=ABC[selected]
            c[0]=selected
        assert word
        page['lines'][j]['words'][i]=word
    lines=[]
    for j,line in enumerate(page['lines']):
        if j and line['head']:lines.append('')
        lines.append(' '.join(line['words']))
    return '\n'.join(lines)
if __name__=='__main__':
    args=argparse.ArgumentParser(description='Создать искусственную страницу в записи EVA без заданного сообщения.')
    args.add_argument('--lang',choices=list('AB'),default='A')
    args.add_argument('--model',choices=['neural','feedback','layers','tempered'],default='feedback')
    args.add_argument('--seed',type=int,default=0)
    opts=args.parse_args()
    if opts.seed<0:args.error('Номер образца должен быть неотрицательным')
    print(f'Искусственная страница · группа {opts.lang} · {opts.model} · образец {opts.seed}\n')
    print(generate(restore('ZL',0),opts.lang,opts.seed,opts.model))
