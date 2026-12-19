"""Сопоставить два порядка целых групп EVA. Нет словаря или модели значений."""
import argparse,re
from new_order import tables

def tokenize(text):
    x=re.sub(r'<![^>]*>|<[%$]>','',text)
    x=re.sub(r'\[.*?\]','?',x).replace('{','').replace('}','')
    if '<->' in x or '<~>' in x:
        raise ValueError('Введите один непрерывный фрагмент, не пересекая рисунок.')
    return [w if re.fullmatch('[oeaydiklrtnqshcpfmg]+',w) else '-' for w in re.split(r'[.,\s]+',x.strip('., '))]
def forward(w,table,ring=False):
    edges=[]
    for i in range(0 if ring else 1,len(w)):
        l,r=w[i-1],w[i]
        if '-' in (l,r):continue
        edges.append((i or len(w),l,r,table[l[-1]][r[0]]-table[r[-1]][l[0]]))
    return edges
def difference(w,table,ring=False):
    return sum(e[-1] for e in forward(w,table,ring))
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('text',help='Одна строка EVA, границы слов точками или пробелами. Для пропуска используйте дефис.')
    parser.add_argument('--quire',default='-',help='Тетрадь, которую исключить из обучения, например M.')
    parser.add_argument('--ring',action='store_true',help='Соединить конец с началом.')
    args=parser.parse_args()
    W=tables()
    if args.quire!='-' and (len(args.quire)!=1 or args.quire not in "ABCDEFGHIJKLMNOPQRST"):parser.error('Ожидается один код Q от A до T.')
    t=W.get(args.quire,W['-'])
    try:w=tokenize(args.text)
    except ValueError as e:parser.error(str(e))
    if len(w)<2 or (args.ring and len(w)<3):parser.error('Слишком мало групп.')
    info=forward(w,t,args.ring)
    d=difference(w,t,args.ring)
    print('Учтено стыков',len(info),'• сумма разностей',round(d,3))
    print('Порядок по модели —', 'ничья' if abs(d)<1e-7 else 'как введено' if d>0 else 'обратный')
    if info:
        print('Самые влиятельные стыки')
        for i,l,r,x in sorted(info,key=lambda z:-abs(z[3]))[:4]:print(i,l,r,format(x,'+.3f'))
        if abs(d)>=1e-7 and any((d-e[-1])*(1 if d>0 else -1)<1e-7 for e in info):
            print('Исключение одного из стыков может убрать преимущество или изменить знак.')
    print('Этот счёт не является вероятностью. Чтение знаков внутри групп задано заранее.')
if __name__=='__main__':main()
