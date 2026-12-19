from book import pages,B
def compile_html():
    title='Что читается у Войнича'
    docs=''.join(pages).replace('@TOTAL@',str(len(pages)))
    css=(B/'book.css').read_text()
    js=(B/'book_view.js').read_text()
    html=f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>{title}</title><style>{css}</style></head><body>{docs}<script>{js}</script></body></html>'
    (B/'book.html').write_text(html,encoding='utf-8')
if __name__=='__main__':compile_html()
