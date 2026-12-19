from source import *
if __name__=='__main__':
 pairs=[('img/f'+str(i)+s,url('f'+str(i)+s,w='1050,'))for i in range(75,85)for s in ('r','v')]
 fetch(pairs,'images.tsv')
