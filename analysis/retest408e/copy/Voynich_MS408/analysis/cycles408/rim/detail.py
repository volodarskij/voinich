from display import *
def show(t):
    a=[list(r.values())[:6] for r in read('rim/sectors.tsv')]
    for j in range(0,12,2):view(t,a[j:j+2],800,840,2,'s'+str(j+1))
    view(t,a[12:],480,235,2,'s13')
if __name__=='__main__':run(show)
