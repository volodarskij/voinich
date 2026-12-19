from search import *
if __name__=='__main__':
    cats=prep()
    for v in ['ZL','IT','ZL+']:
        prepare_queries(v)
    assert Path('sources.tsv').read_bytes()==Path('../readings/sources.tsv').read_bytes()
