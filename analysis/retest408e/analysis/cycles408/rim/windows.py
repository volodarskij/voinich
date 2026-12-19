from geometry import *
def windows():
    for k in range(17):
        angle=-3+360*k/17
        x,y=polar(angle,1166)
        yield [k+1,194,int(round(x)),int(round(y)),-angle,1.31,710,190]
def main():table('windows','id page x y angle zoom width height',windows())
if __name__=='__main__':main()
