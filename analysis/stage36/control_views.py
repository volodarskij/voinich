from source import *
if __name__=='__main__':
 pairs=[('clue/'+key+'-'+p,'https://gams.uni-graz.at/iiif/o:corema.'+key+'/IMG.'+p+'/full/'+('full' if key=='bs1'else '1000,')+'/0/default.jpg') for key,p in [('b4','072r'),('bs1','018v'),('m5','139v'),('w4','083r')]]
 fetch(pairs,'clue/images.tsv')
