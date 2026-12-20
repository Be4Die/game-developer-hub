"""From src run python3 checks/format_audit.py /path/to/Технический_проект.docx [note.docx]."""
import sys, re, html
from pathlib import Path
from zipfile import ZipFile
from collections import Counter
from lxml import etree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def txt(p):
    return ''.join(t.text or '' for t in p.iter(W+'t')).strip()

def attr(p, name, key='val', default=None):
    e = p.find(W+name) if p is not None else None
    return e.get(W+key, default) if e is not None else default

def props(seq, key, field='val', default=None):
    for e in reversed(seq):
        if e is not None and e.find(W+key) is not None:
            v = attr(e,key,field,'1' if key in ['i','b','strike','keepNext','keepLines','pageBreakBefore'] else None)
            if v is not None:
                return v
    return default

class Doc:
    def __init__(self,path):
        with ZipFile(path) as z:
            self.body=ET.fromstring(z.read('word/document.xml')).find(W+'body')
            self.p=self.body.findall(W+'p')
            self.tables=self.body.findall(W+'tbl')
            self.sections=list(self.body.iter(W+'sectPr'))
            self.headers=[ET.fromstring(z.read(k)) for k in sorted(z.namelist()) if re.fullmatch('word/header[0-9]+.xml',k)]
            s=ET.fromstring(z.read('word/styles.xml'))
        self.styles={e.get(W+'styleId'):e for e in s.findall(W+'style')}
        self.base=s.find(W+'docDefaults')
        self.used=set()
        self.runs=0

    def chain(self,key):
        e=self.styles.get(key)
        if e is None:
            return []
        return self.chain(attr(e,'basedOn'))+[e]

    def fmt(self,p):
        self.used.add(p)
        direct=p.find(W+'pPr')
        styles=self.chain(attr(direct,'pStyle',default='Normal'))
        def cascade(tag):
            return [self.base.find(W+tag+'Default/'+W+tag)]+[st.find(W+tag) for st in styles]
        seq=cascade('pPr')+[direct]
        def num(t,f,default=0):
            return int(props(seq,t,f,default))
        tabs=next((x.find(W+'tabs') for x in reversed(seq) if x is not None and x.find(W+'tabs') is not None),[])
        tab=', '.join(t.get(W+'pos')+' '+t.get(W+'val')+(' …' if t.get(W+'leader')=='dot' else '') for t in tabs)
        first=-num('ind','hanging') if num('ind','hanging') else num('ind','firstLine')
        align=props(seq,'jc',default='left')
        out={'Выравнивание':{'left':'слева','both':'по ширине','center':'центр','right':'справа'}[align],
             'Слева':num('ind','left'),'Справа':num('ind','right'),'Первая':first,
             'До':num('spacing','before')/20,'После':num('spacing','after')/20,
             'Интервал':num('spacing','line')/240 if props(seq,'spacing','lineRule','auto')=='auto' else 'точный',
             'Табуляция':tab}
        fonts=[]
        for r in p.iter(W+'r'):
            if not any(t.text for t in r.iter(W+'t')) and r.find(W+'instrText') is None:
                continue
            self.runs+=1
            q=r.find(W+'rPr')
            f=cascade('rPr')+[e.find(W+'rPr') for e in self.chain(attr(q,'rStyle'))]+[q]
            face=props(f,'rFonts','hAnsi')
            other=props(f,'rFonts','ascii')
            size=int(props(f,'sz'))/2
            style=''.join(symbol for tag,symbol in [('b','ж'),('i','к'),('strike','з')] if props(f,tag) in ('1','true','on'))
            color=props(f,'color',default='000000')
            underline=props(f,'u',default='none')
            desc=('TNR' if face==other=='Times New Roman' else str((face,other)))+' '+f'{size:g}'+style
            if color not in ('000000','auto'): desc+=' #'+color
            if underline!='none': desc+=' '+underline
            if not fonts or fonts[-1]!=desc: fonts.append(desc)
        out['Шрифт']=' → '.join(fonts)
        out['Переносы']=' '.join(title for name,title in [('pageBreakBefore','новая страница'),('keepNext','со следующим'),('keepLines','вместе')] if props(seq,name) in ['1','true','on'])
        return out

    def table(self,t):
        direct=t.find(W+'tblPr')
        seq=[s.find(W+'tblPr') for s in self.chain(attr(direct,'tblStyle',default='TableNormal'))]+[direct]
        def nested(k):return [e.find(W+k) for e in seq if e is not None]
        widths=[int(c.get(W+'w')) for c in t.find(W+'tblGrid')]
        borders=[]
        for key in ('top','bottom','left','right','insideH','insideV'):
            kind=props(nested('tblBorders'),key,default='none')
            width=props(nested('tblBorders'),key,'sz',0)
            color=props(nested('tblBorders'),key,'color','auto')
            borders.append('нет' if kind in ('none','nil') else f'{kind} {int(width)/8:g} пт '+('чёрный' if color in ('000000','auto') else color))
        margins=[int(props(nested('tblCellMar'),k,'w',0)) for k in ('top','right','bottom','left')]
        return {'Положение':props(seq,'jc',default='left'),'Границы':', '.join(dict.fromkeys(borders)),
                'Поля ячеек':str(margins),'Макет':props(seq,'tblLayout','type'),
                'Заливка':len(list(t.iter(W+'shd'))),'Колонки':str(widths)}

    def geometry(self,s):
        return {key:attr(s,tag,key,default) for tag,key,default in [('pgSz','w',''),('pgSz','h',''),('pgSz','orient','portrait'),('docGrid','linePitch','360')]+[('pgMar',k,'0') for k in 'left right top bottom header footer gutter'.split()]}

ref=Doc(sys.argv[1])
doc=Doc(sys.argv[2] if len(sys.argv)>2 else 'note.docx')
assert txt(ref.p[44])=='СОДЕРЖАНИЕ' and txt(ref.p[398])=='ПРИЛОЖЕНИЕ 1'
rows=[]
def record(loc,role,text,a,b,skip=()):
    diff=[f'{k} → {b[k]}' for k in b if a.get(k)!=b[k] and k not in skip]
    rows.append((loc,role,text,a,', '.join(diff)))
    if diff: print(loc,role,text[:25],[(k,a[k],b[k]) for k in b if a.get(k)!=b[k] and k not in skip])

def compare(loc,role,p,b):
    name=txt(p) or ('Номер страницы' if role=='Колонтитул' else 'Иллюстрация' if p.find('.//'+W+'drawing') is not None else 'Интервал')
    record(loc,role,name,doc.fmt(p),ref.fmt(b),('Переносы',))

source=Path(__file__).resolve().parents[3]/'Техническое_Задание_ВУЗ.docx'
tz=Doc(source)
source_paras=iter(p for p in tz.p if p.find('.//'+W+'br') is None)
def compare_tz(loc,p,orig):
    assert txt(p)==txt(orig),(loc,txt(p),txt(orig))
    actual=doc.fmt(p)
    ref_fmt=tz.fmt(orig)
    if ref_fmt['Интервал']==0: ref_fmt['Интервал']=1
    ref_fmt['Шрифт']=ref_fmt['Шрифт'].replace('(None, None)','TNR')
    if txt(p)=='1 Общие сведения':ref_fmt['До']=0  # Разрыв раздела вместо ручного перехода.
    record(loc,'ТЗ',txt(p) or 'Интервал',actual,ref_fmt)
for i,section in enumerate(doc.sections,1):
    if i in (5,6):
        geometry=tz.geometry(tz.sections[0])
        if i==5:geometry.update(top='720',header='340')
        geometry.update(footer='720')
        if i==6:geometry.update(header='709')
        record(f'§{i}','Раздел ТЗ','Параметры листа',doc.geometry(section),geometry)
    else:
        record(f'§{i}','Раздел','Параметры листа',doc.geometry(section),ref.geometry(ref.sections[0]))
assert all(ref.geometry(s)==ref.geometry(ref.sections[0]) for s in ref.sections)
header=next(h for h in ref.headers if 'Кафедра' in txt(h))
for h,head in enumerate(doc.headers,1):
    for i,p in enumerate(head.findall(W+'p')):
        peer=header.findall(W+'p')[i]
        compare(f'К{h}.{i+1}','Колонтитул',p,peer)
        if i==1:
            def rule(p):
                e=p.find('.//'+W+'pBdr')
                return {k:attr(e,'bottom',k) for k in ('sz','space','val','color')}
            record(f'К{h}','Колонтитул','Линия',rule(p),rule(peer))

front=0
app=0
title=False
for i,p in enumerate(doc.p):
    loc='А'+str(i+1)
    name=txt(p)
    style=attr(p.find(W+'pPr'),'pStyle',default='')
    if p.find(W+'pPr/'+W+'sectPr') is not None and not name:
        doc.used.add(p)
        record(loc,'Раздел','Разрыв раздела',{},{}); continue
    if style.startswith('TZ'):
        compare_tz(loc,p,next(source_paras))
        continue
    if front<43:
        role='Титульный лист' if front<11 else 'Задание' if front<34 else 'График'
        j=front
        front+=1
    elif name=='СОДЕРЖАНИЕ':
        role,j='Содержание',44
        toc=45
    elif p.find(W+'fldSimple') is not None:
        role,j='Содержание',min(86,toc)
        toc+=1
    elif name.startswith('Продолжение таблицы'):
        role,j='Продолжение таблицы',204
    elif name in ['Разработчик','Разработчик сетевой игры','Модератор','Администратор','Игрок']:
        role,j='Роль',213
    elif name.startswith('ПИ-'):
        role,j='Пользовательская история',214
    elif name.startswith('ПРИЛОЖЕНИЕ '):
        app=int(name.split()[-1])
        title=app!=4
        role,j='Номер приложения',398
    elif title:
        title=False
        role,j='Заголовок приложения',399
    elif style and style.startswith('Heading'):
        level=int(style[-1])
        role,j='Заголовок '+str(level),[0,87,97,98,207][level]
    elif name.startswith('Рисунок '):
        role,j='Подпись рисунка',401 if app else 108
    elif re.match(r'^Таблица П?\d+\.\d+ – ',name):
        role,j='Название таблицы',115
    elif p.find('.//'+W+'drawing') is not None:
        role,j='Рисунок',400 if app else 107
    elif not name and p.getprevious().tag==W+'tbl':
        role,j='После таблицы',211
    elif app==4 and re.match(r'^\d+\.',name):
        role,j='Раздел ТЗ',415
    elif re.match(r'^\d+\. ',name):
        role,j='Источники',374
    elif name:
        role,j='Сценарии' if re.match(r'С-\d',name) else 'Текст',88
    else:
        raise ValueError(loc)
    compare(loc,role,p,ref.p[j])
assert toc==87 and next(source_paras,None) is None

def cell_list(t):
    return [r.findall(W+'tc') for r in t.findall(W+'tr')]

for i,t in enumerate(doc.tables):
    loc=f'Т{i+1}'
    role=['Шапка титула','Подписи','Утверждение','График','График'][i] if i<5 else 'Таблица'
    if attr(next(t.iter(W+'p')).find(W+'pPr'),'pStyle',default='').startswith('TZ'):
        orig=tz.tables[0 if txt(t).startswith('УТВЕРЖДАЮ') else 1]
        record(loc,'Таблица ТЗ','Макет',doc.table(t),tz.table(orig))
        for j,(ap,bp) in enumerate(zip(t.iter(W+'p'),orig.iter(W+'p'),strict=True)):
            compare_tz(f'{loc}.{j+1}',ap,bp)
        continue
    b=ref.tables[min(i,5)]
    a=doc.table(t)
    record(loc,role,'Макет',a,ref.table(b),('Колонки',) if i>=5 else ())
    widths=[int(col.get(W+'w')) for col in t.find(W+'tblGrid')]
    if i>=5: assert sum(widths)==9921
    refcells=cell_list(b)
    for r,line in enumerate(cell_list(t)):
        assert len(line)==len(widths)
        for c,cell in enumerate(line):
            prop=cell.find(W+'tcPr')
            assert int(attr(prop,'tcW','w'))==widths[c]
            assert attr(prop,'vAlign',default='top')=='top'
            assert not any(prop.find(W+key) is not None for key in ('tcMar','tcBorders','textDirection','noWrap','shd'))
            peer=refcells[r][c] if i<5 else refcells[min(r,1)][0]
            pp=cell.findall(W+'p')
            other=peer.findall(W+'p')
            assert len(pp)==len(other),(loc,r,c)
            for k,p in enumerate(pp):
                tag=role if i<5 else 'Шапка таблицы' if r==0 else 'Ячейка'
                compare(f'{loc}.{r+1}.{c+1}.{k+1}',tag,p,other[k])
assert set(doc.body.iter(W+'p')).issubset(doc.used)
for h in doc.headers: assert set(h.iter(W+'p')).issubset(doc.used)
print(len(doc.used),'paragraphs',doc.runs,'runs',len(list(doc.body.iter(W+'tc'))),'cells',len(rows),'checks',sum(bool(r[-1]) for r in rows),'mismatches')
print(Counter(r[1] for r in rows))

# Привязка абзацев к фактической печатной вёрстке, включая автоматические переносы.
import pymupdf as pdf
def letters(t):
    return re.sub(r'[\W_]+','',''.join(t.split())).casefold()
indexes={p:f'А{i+1}' for i,p in enumerate(doc.p)}
indexes.update({t:f'Т{i+1}' for i,t in enumerate(doc.tables)})
pages={}
page=1
for el in doc.body:
    if el not in indexes:continue
    if attr(el.find(W+'pPr'),'pageBreakBefore',default='1')!='0' and el.find(W+'pPr/'+W+'pageBreakBefore') is not None:
        page+=1
    if page>3:break
    pages[indexes[el]]=page
    if el.find(W+'pPr/'+W+'sectPr') is not None or any(x.get(W+'type')=='page' for x in el.iter(W+'br')):
        page+=1
def getpage(loc):
    return pages.get(loc.split('.')[0],'')
files=[Path(sys.argv[2] if len(sys.argv)>2 else 'note.docx').with_suffix('.pdf')]
if len(sys.argv)>3:files.append(Path(sys.argv[3]))
for filename in files:
    d=pdf.open(filename)
    if filename==files[0]: page=len(d)
    assert len(d)==page
    start=next(i for i,leaf in enumerate(d,1) if 'ПРИЛОЖЕНИЕ 4' in leaf.get_text() and 'УТВЕРЖДАЮ' in leaf.get_text())
    tz_pages=range(start,start+9)
    right_edge={}
    with pdf.open(source.with_suffix('.pdf')) as tz_pdf:
        for i,src in enumerate(tz_pdf):
            def terms(page):
                return [w[4] for w in page.get_text('words',sort=True) if 49<w[1]<790]
            assert terms(src)==terms(d[start-1+i]),i
            right_edge[start+i]=max(555,max(w[2] for w in src.get_text('words'))+0.5)
    content={}
    for i,leaf in enumerate(d,1):
        content[i]=letters(leaf.get_text())
        assert leaf.rect.width<leaf.rect.height and not leaf.rotation
        assert all(w[0]>55 and w[2]<right_edge.get(i,555) and w[3]<786 for w in leaf.get_text('words')),i
        for b in leaf.get_text('dict',flags=0)['blocks']:
            for line in b.get('lines',[]):
                for span in line['spans']:
                    if span['text'].replace('\u200b','').strip():
                        assert span['font'].startswith('Times'),(i,span)
        if i>=4:
            assert leaf.get_text().splitlines()[0]==str(i)
            if i not in tz_pages:assert 'КП-20232331' in leaf.get_text()
        for img in leaf.get_image_info():
            x,y,x1,y1=img['bbox']
            assert x>=55 and y>=69 and x1<=555 and y1<=786,(i,img['bbox'])
    running={n:letters(leaf.get_text().split("20232331",1)[-1]) for n,leaf in enumerate(d,1)}
    for i in tz_pages: running[i]=letters(d[i-1].get_text().split("\n",1)[1])
    prior=n=4
    front=True
    for block in doc.body:
        if block not in indexes:continue
        loc=indexes[block]
        if txt(block)=='СОДЕРЖАНИЕ':front=False
        paras=list(block.iter(W+'p'))
        if front:
            for p in paras:
                assert all(letters(t) in content[pages[loc]] for t in txt(p).split()),(loc,txt(p)[:40])
            continue
        def matches(i):
            if block.tag==W+'tbl':
                return all(letters(txt(p)) in running[i] for p in paras)
            if block.find('.//'+W+'drawing') is not None:
                return d[i-1].get_image_info() and letters(txt(block.getnext())) in running[i]
            target=letters(txt(block))
            if not target:return True
            return target in running[i] or (target[:18] in running[i] and target in running[i]+running.get(i+1,''))
        n=next((i for i in range(n,min(len(d),n+1)+1) if matches(i)),None)
        assert n,(loc,txt(block)[:90],prior)
        prior=n
        if filename==files[0]:pages[loc]=n
        elif pages[loc]!=n:
            assert re.match(r'^\d+\. ',txt(block)),(loc,txt(block)[:60],pages[loc],n)
    assert n==len(d)
    assert sum(len(p.get_image_info()) for p in d)==32
    print(filename,'checked',len(d),'pages')

def extent(pic):
    dim=pic.find('.//{*}extent')
    return tuple(int(dim.get(k)) for k in ('cx','cy'))
images=list(doc.body.iter(W+'drawing'))
assert len(images)==32 and extent(images[0])==extent(next(ref.body.iter(W+'drawing')))
for i,pic in enumerate(images):
    w,h=extent(pic)
    block=pic
    while block.getparent()!=doc.body:block=block.getparent()
    loc='И'+str(i+1)
    pages[loc]=pages[indexes[block]]
    assert w<=175.1*36000 and h<=252*36000
    record(loc,'Размер изображения',pic.find('.//{*}docPr').get('name'),
           {'Ширина, мм':round(w/36000,2),'Высота, мм':round(h/36000,2)},{})

def esc(v): return html.escape(str(v))
def mm(v):return f'{float(v)*25.4/1440:.2f}'.replace('.',',')
def details(d):
    if 'Первая' not in d:
        return ' · '.join(f'{k} {v}' for k,v in d.items())
    return ' · '.join(x for x in (d['Шрифт'].replace(' single',' подч.'),d['Выравнивание'],
        'отступы '+ ' / '.join(mm(d[k]) for k in ['Слева','Справа','Первая'])+' мм',
        'до и после '+f"{d['До']:g} / {d['После']:g} пт",f"межстрочный {d['Интервал']:g}",
        'таб. '+d['Табуляция'] if d['Табуляция'] else '',d['Переносы']) if x)
rows.sort(key=lambda r:(getpage(r[0]) or 0, int(re.search(r'\d+',r[0])[0])))
issues=sum(bool(row[-1]) for row in rows)
report="""<!doctype html><html lang="ru"><meta charset="utf-8"><title>Сверка оформления КП</title>
<style>body{font:15px/1.45 system-ui;color:#192f3e;max-width:1450px;margin:24px auto;padding:0 24px}h1{font-size:26px}p{max-width:1000px}th,td{text-align:left;padding:7px;vertical-align:top}table{border-collapse:collapse;font-size:13px;width:100%}th{background:#23435b;color:white;position:sticky;top:52px}td{border-bottom:1px solid #d6dee6;overflow-wrap:anywhere}td:nth-child(3){width:28%}td:nth-child(4){width:44%}tr:nth-child(even){background:#f1f5f8}tr[data-bad="1"]{background:#fee8df}nav{background:white;position:sticky;top:0;padding:7px 0;min-height:38px}select,input{font:inherit;padding:5px;margin-right:8px}small{color:#49657c}@media print{nav{display:none}th{position:static}tr{break-inside:avoid}}</style>
<h1>Сверка оформления пояснительной записки КП</h1>"""
report+=f"""<p>Образец — «Технический проект» А. А. Федосеева по дисциплине «Проектирование и архитектура программных систем». Проверено {len(doc.used)} абзацев с учётом колонтитулов и разрывов разделов, текстовых фрагментов и полей — {doc.runs}, ячеек — {len(list(doc.body.iter(W+'tc')))}. Расхождений в сопоставленных свойствах — {issues}.</p>
<p>В приложении 4 образцом служит исходный файл «Техническое_Задание_ВУЗ.docx». Слова и распределение по девяти листам проверены по его PDF. В верхнем поле первой страницы добавлен номер приложения, на всех листах сохранена сквозная нумерация курсового проекта. Три начальных листа и содержание сопоставлены по порядку. Для других абзацев выбран образец того же назначения. Проверены отступы слева, справа и первой строки, интервалы, табуляция, выравнивание и шрифт. В таблицах дополнительно проверены границы, поля, заливка и размеры ячеек. Проверка печатных страниц охватывает расположение текста, нумерацию и границы рисунков.</p>
<p>Ширина столбцов содержательных таблиц, размеры схем и места разрывов зависят от материала. В отчёте указаны их фактические значения. Текст внутри растровых изображений отдельно по шрифтам не сверялся. Номера страниц относятся к текущей сборке PDF.</p>
<p><small>А — абзац вне таблицы. Т — номер таблицы с учётом бланков, затем строка, столбец и абзац. К — колонтитул. И — изображение. TNR — Times New Roman, ж — полужирный, к — курсив. В макетах, параметрах листа и позициях табуляции использованы единицы Word (1/20 пт). Поля ячеек даны сверху, справа, снизу и слева.</small></p>"""
report+='<nav><input id="query" placeholder="Найти текст или номер"><select id="pg"><option value="">Все страницы</option>'+''.join(f'<option value="{i}">Стр. {i}</option>' for i in range(1,page+1))+'</select><select id="kind"><option value="">Все элементы</option>'+''.join(f'<option>{esc(k)}</option>' for k in sorted({r[1] for r in rows}))+'</select><span id="count"></span></nav>'
report+='<table><thead><tr><th>Стр.</th><th>Элемент</th><th>Текст или объект</th><th>Параметры записки</th><th>Проверка</th></tr></thead><tbody>'
for loc,role,name,fmt,diff in rows:
    check=diff or ('В границах' if loc.startswith('И') else 'Разрыв' if not fmt else 'Совпадает')
    report+=f'<tr data-bad="{int(bool(diff))}"><td>{getpage(loc)}</td><td>{esc(role)}<br><small>{loc}</small></td><td>{esc(name)}</td><td>{esc(details(fmt))}</td><td>{esc(check)}</td></tr>\n'
report+='''</tbody></table><script>
const [q,p,k,c]=document.querySelectorAll("nav>*")
function apply(){let n=0
for(const row of document.querySelectorAll("tbody tr")){
row.hidden=!!((p.value&&row.cells[0].textContent!==p.value)||(k.value&&row.cells[1].firstChild.textContent!==k.value)||!row.textContent.toLowerCase().includes(q.value.toLowerCase()))
if(!row.hidden)n++
}c.textContent="Строк — "+n}
for(const input of [q,p,k])input.oninput=apply
apply()</script></html>'''
Path(__file__).with_name('Сверка_оформления.html').write_text(report,encoding='utf-8')
assert not issues
