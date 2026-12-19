"""Pair of tips and starts of following bodies in ORIGINAL pixels, same line."""
import argparse
def choose(tip1,body1,tip2,body2):
    a=tip1-body1>=55
    b=tip2-body2>=55
    if a==b:return 0
    return 1 if a else 2
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Две группы pch либо две psh в одной строке оригинального масштаба Yale. Начало абзаца и внутреннее p другой группы в неизвестном порядке.')
    p.add_argument('x',nargs=4,type=int,help='tip1 body1 tip2 body2')
    x=p.parse_args().x
    print(('Не различаю позиции','Вероятнее начало у первого','Вероятнее начало у второго')[choose(*x)])
