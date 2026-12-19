"""Additional Yale views of the book as an object, uncropped."""
from extract import readtab,write,Path,sha256,sys
def run(base):
 titles=['Передняя крышка','Внутри передней обложки','Задний форзац','Форзац и запись о ремонте','Верхний обрез','Нижний обрез','Передний обрез','Корешок','Задняя крышка']
 nonbook=[d for d in readtab('scans.tsv') if not d['panels']]
 assert len(nonbook)==len(titles)
 rows=[]
 for t,d in zip(titles,nonbook):
  im='book_'+d['oid']+'.jpg'
  size='1000,' if int(d['width'])>int(d['height']) else ',1120'
  roi=d['jpg'].replace('/full/full/','/full/'+size+'/')
  rows.append(dict(title=t,oid=d['oid'],image=im,roi=roi,original=d['jpg'],label=d['yale_label'],catalog=d['catalog']))
 write('book.tsv',rows)
 if all((base/a['image']).exists() for a in rows):
  write('book_images.tsv',[dict(filename=q["image"],url=q["roi"],sha256=sha256((base/q['image']).read_bytes()).hexdigest()) for q in rows])
if __name__=="__main__":run(Path(sys.argv[1]))
