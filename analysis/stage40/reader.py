"""Estimate the optional q or d for a given pair. Only for explicit word spaces and known alternatives."""
from predict import *
import argparse

def answer(left,stem,page=None,book='ZL',line=None,i=None):
    if not re.fullmatch('[oeaydiklrtnqshcpfmg]+',left) or not re.fullmatch('o[kt][oeaydiklrtnqshcpfmg]*|a[oeaydiklrtnqshcpfmg]+',stem):
        raise ValueError('Нужны слово слева и остаток ok…, ot… или a… без q/d.')
    if page and (line is None or i is None):raise ValueError('Укажите --line и --index (номер слова с пропуском начиная с единицы).')
    rr=[r for r in rows(book) if r.q=='T']
    f=label(left,stem)[0]
    v=[t for t in obs(rr) if t.family==f]
    lag={addr(r,j+1):r.words[j-1] if j and r.cuts[j-1]=='.' else '' for r,j,x,y in edges(rr,True)}
    if page:
        r=next((r for r in rr if r.p==page and r.line==line),None)
        if r is None or not 1<i<=len(r.words) or r.words[i-2]!=left or r.cuts[i-2]!='.':
            raise ValueError('Проверьте адрес в тетради T, номер слова, пробел и предыдущее слово.')
        if (i>2 and r.cuts[i-3]!='.') or (i<len(r.words) and r.cuts[i-1]!='.'):
            raise ValueError('Внешняя граница пары не соответствует отбору.')
        z=sheet(page);location=addr(r,i-1);pos=str(int(i==2))+str(int(i==len(r.words)))
    else:
        z='new';location='new';pos='00'
    test=Obs('T',z,page,line,0,location,left,'',pos,*label(left,stem))
    hist=[t for t in v if page and t.p==page and t.line<line]+[test]
    model=train([t for t in v if t.sheet!=z],lag,3)
    p=float(logistic(adapt(hist,score(model,hist,lag,3))[-1]))
    return stem,('q' if f=='Q' else 'd')+stem,p
if __name__=='__main__':
    a=argparse.ArgumentParser(description='Две заданные формы. EVA, тетрадь T. Без адреса предполагается внутренняя пара новой строки и отсутствие истории.')
    a.add_argument('left');a.add_argument('stem')
    a.add_argument('--page');a.add_argument('--book',choices=['ZL','IT'],default='ZL')
    a.add_argument('--line',type=int);a.add_argument('--index',type=int)
    args=a.parse_args()
    try:
        x,y,p=answer(args.left,args.stem,args.page,args.book,args.line,args.index)
    except ValueError as e:a.error(str(e))
    print(f'{x}  {1-p:.1%}   {y}  {p:.1%}')
    print('Оценки модели для заданной пары написаний. Значение слова неизвестно.')
