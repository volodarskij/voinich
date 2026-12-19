"""Pack a self-contained evidence reader with four unaltered IIIF JPEG files."""
from pathlib import Path
import base64,csv,hashlib,json,re
from collections import Counter
from loci import BASE, SRC, MODES, corpus, info, folio, table, paragraphs
from sky import RDIR
from claston import concordance

PANELS={'f84r':'f84r','f75v':'f75v','f99r':'f99r','stars':'f72r2'}
PANELS.update({p:p for p in ('f77r','f84r','f23v','f79v','f81r','f83r','f107v')})
GAPS={
    'f77r':('okaiinshedyqokeedyqotedy',[
        ('f77r.14',4,5,[1015,824,1160,158]),('f77r.27',2,5,[1174,1670,1100,143])]),
    'f84r':('okedyqokychedy',[
        ('f84r.31',8,4,[1350,2214,755,160]),('f84r.36',8,4,[1044,2491,740,200])]),
    'f23v':('okoldaiin',[
        ('f23v.6',3,3,[1027,812,654,150]),('f23v.7',4,3,[1060,895,654,150])]),
    'split':('edytedyolsheedyqokeey',[
        ('f79v.8',3,4,[1410,729,781,121]),('f81r.12',1,5,[430,1380,954,142])]),
    'cross':('hedyqokaiinchedyqokeedyl',[
        ('f83r.6',4,5,[1020,557,1060,162]),('f107v.35',6,5,[1422,2238,980,149])])
}
CMP={'near':[('f84r.15',3,5,[536,930,958,155]),('f84r.22',5,5,[889,1302,958,155])],
     'exact':[('f75v.47',5,4,[1212,2467,794,146]),('f84r.22',4,4,[805,1300,674,146])]}
IDS=('f84r.15','f84r.18','f84r.22','f84r.23','f81v.18','f75v.47','f75v.7','f84r.25','f99r.18')


def rows(fn):
    with (BASE/fn).open(encoding='utf-8') as fp:return list(csv.DictReader(fp,delimiter='\t'))


def digest(s):return hashlib.sha256(s.encode('utf-8')).hexdigest()


def photos():
    out={};index=[]
    for key,p in PANELS.items():
        f=info(p)
        oid=f['service'].split('/')[-1]
        src=(RDIR/'scans'/f'{oid}.jpg') if key=='stars' else SRC/'cache'/f'{p}.jpg'
        raw=src.read_bytes()
        assert raw[:2]==b'\xff\xd8'
        u=f['service']+'/full/full/0/default.jpg'
        out[key]=dict(width=f['width'],height=f['height'],url=u,oid=oid,
                      source='data:image/jpeg;base64,'+base64.b64encode(raw).decode('ascii'))
        index.append([key,p,str(src.relative_to(BASE.parent)),f['width'],f['height'],oid,hashlib.sha256(raw).hexdigest(),u])
    table('reader_photos.tsv','key panel file_in_analysis width height oid sha256 url',index)
    return out


def words(tag,first,n):
    p=tag.split('.')[0];f=folio(p);loaded=[]
    for j in range(first,first+n):
        uid=f'{tag}.w{j}'
        idx,word=next((k,w) for k,w in enumerate(f['words']) if w[0]==uid)
        assert word[2] and word[3]==corpus('ZL')[tag][1][j-1]
        loaded.append(dict(text=word[3],box=word[2],id=uid,letters=[
            [r[1],r[2]] for r in f['glyphs'] if r[0]==idx and r[2]]))
    return loaded


def compare():
    gc={(r[0],r[1],r[2]):r for r in concordance()}
    rows=[];data={}
    for name,cases in CMP.items():
        entries=[]
        for tag,i,n,crop in cases:
            src=words(tag,i,n)
            eva=[w['text'] for w in src]
            for m in MODES:
                v=corpus(m)[tag][1]
                assert any(v[k:k+n]==eva for k in range(len(v)-n+1))
            old=gc[tag,i,n][7].split('.')
            names={'eva':eva,'collapse':[re.sub('e+','e',w) for w in eva],'gc':old}
            styles={}
            for kind,tokens in names.items():
                s=' '.join(tokens)
                h=digest(s)
                rows.append([name,tag,i,n,kind,s,h])
                styles[kind]={'words':tokens,'key':s,'sha':h}
            entries.append(dict(page=tag.split('.')[0],tag=tag,first=i,last=i+n-1,crop=crop,src=src,styles=styles))
        data[name]=entries
    table('reader_hashes.tsv','sample line start size reading hashed_utf8 sha256',rows)
    return data


def stars():
    bykey={r['address']:r for r in rows('ray_final.tsv')}
    result={}
    for r in rows('stars_review.tsv'):
        tag=r['address'];v=bykey[tag];f=folio(tag.split('.')[0])
        box=next(z[3] for z in f['lines'] if z[0]==tag)
        pts=[list(map(int,p.split(','))) for p in r['points_clockwise'].split()]
        assert len(pts)==int(r['review']) and r['scan']=='1006203'
        x=round(sum(x for x,y in pts)/len(pts));y=round(sum(y for x,y in pts)/len(pts))
        w=204
        px=(box[0]+box[2])//2;py=(box[1]+box[3])//2
        result[tag]=dict(label=' '.join(corpus('ZL')[tag][1]),tag=tag,page='stars',box=box,
                         points=pts,crop=[x-w//2,y-w//2,w,w],large=[(px+x)//2-260,(py+y)//2-224,520,448],
                         hand=int(r['original']),after=int(r['review']),auto=int(v['automatic']),note=r['comment'])
    return result


def gaps():
    gc={(r[0],r[1],r[2]):r for r in concordance()}
    records={}
    report=[]
    for case,(key,pair) in GAPS.items():
        scans=[]
        for tag,i,n,crop in pair:
            src=words(tag,i,n)
            tokens=[v['text'] for v in src]
            assert corpus('IT')[tag][1][i-1:i-1+n]==tokens
            start=''.join(tokens).index(key)
            s=' '.join(tokens)
            letters=[j for j,c in enumerate(s) if c!=' ']
            cut=letters[start],letters[start+len(key)-1]+1
            left,hit,right=s[:cut[0]],s[cut[0]:cut[1]],s[cut[1]:]
            assert hit.replace(' ','')==key
            boxes=[v['box'] for v in src]
            if case=='split':
                y=src[1]['letters'][3][1];o=(src[1]['letters'][4] if tag=='f79v.8' else src[2]['letters'][0])[1]
                hl=[y[0],min(y[1],o[1]),o[2],max(y[3],o[3])]
                assert o[0]-y[2]==(4 if tag=='f79v.8' else 28)
            elif case=='cross':
                hl=[boxes[1][0],min(b[1] for b in boxes[1:4]),boxes[3][2],max(b[3] for b in boxes[1:4])]
            else:
                letter,hl=src[1]['letters'][0]
                assert letter==tokens[1][0] and letter in ('o','q')
            old=gc[tag,i,n][7]
            scans.append(dict(tag=tag,page=tag.split('.')[0],crop=crop,highlight=hl,
                         boxes=boxes,left=left,hit=hit,right=right,old=old))
            report.append((case,tag,s,left,hit,right,key,len(key),digest(key),old))
        records[case]=dict(views=scans,key=key,sha=digest(key))
    table('reader_gaps.tsv','case tag phrase prefix match suffix joined length sha256 GC',report)
    test=[r for r in rows('q_matched_pairs.tsv') if r['task']=='Q' and r['depth']=='1'
           and r['page'] not in ('f77r','f77v')]
    assert len(test)==43 and sum(int(r['rule_correct']) for r in test)==38
    ink=next(r for r in rows('junction_test.tsv') if [r[k] for k in ('scope','left','metric')]==['no77','y','mid'])
    assert len(PANELS)==10
    return dict(pairs=records,matched=test,ink=ink)


def lookup():
    # Store normalized phrase hashes and scalar checks, not the source books.
    found={}
    for r in rows('reader_keys.tsv'):
        values=[r['collection'],r['source'],int(r['word_start']),int(r['compatible15']),
                int(r['valid_next']),r['reason'],r['first_slot'],r['group'],r['required'],r['found']]
        found.setdefault(r['sha256'],[]).append(values)
    assert len(found)==7629 and sum(map(len,found.values()))==8984
    assert len(found[digest('uenerisstella')])==2
    assert found[digest('vndlasssystan')][0][4]==12
    return found


def make_data():
    byline={a:corpus('ZL')[a][1] for a in IDS}
    cols=rows('row99.tsv')
    for r in cols:
        r['labelBox']=words(r['label'],1,1)[0]['box']
        r['proseBox']=words('f99r.18',int(r['prose'].split('.w')[-1]),1)[0]['box']
    status=rows('stars_location_sensitivity.tsv')
    scores=[r for r in status if r['mode']=='strict' and r['sample']=='auto']
    raw=rows('stars_sensitivity.tsv')[0]
    family=[r for r in rows('label_q.tsv') if r['sample']=='all' and r['stems']=='okedy_family']
    prediction=[r for r in rows('predict.tsv') if r['task']=='Q' and r['exclusion']=='quire'
                and r['scope']=='all' and r['sample']=='focus' and r['slot']=='middle']
    places={'m1label':[words('f84r.4',1,1)[0]['box'],words('f84r.8',1,1)[0]['box']],
            'm1text':[w['box'] for w in words('f84r.25',10,2)],
            'm1column':[[497,2913,636,2988],[505,3030,668,3107]],
            'm1pair':[w['box'] for w in words('f75v.7',9,2)],
            'exceptions':[w['box'] for w in words('f84r.18',2,4)]}
    total=next(r for r in rows('boundaries.tsv') if r['collection']=='ALL' and r['mode']=='five')
    return dict(compare=compare(),stars=stars(),stats=scores,raw=raw,columns=cols,places=places,
                family=family,prediction=prediction,lines=byline,bounds=total,photos=photos(),lookup=lookup(),gaps=gaps())


def main():
    data=make_data()
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    template=(BASE/'reader.template').read_text(encoding='utf-8')
    assert template.count('/*DATA*/')==1
    out=BASE/'index.html'
    out.write_text(template.replace('/*DATA*/',payload),encoding='utf-8')
    print(out.name,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())


if __name__=='__main__':main()
