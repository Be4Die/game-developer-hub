"""Проверка собранных файлов и совпадения комплекта иллюстраций."""
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as ET
from io import BytesIO
from PIL import Image
import hashlib,json,re
import pymupdf as pdf

contents=json.loads(Path('contents.json').read_text())
note=pdf.open('note.pdf')
deck=pdf.open('deck.pdf')
def start(prefix):
    return next(row['page'] for row in contents if row['t'].startswith(prefix))
def span(prefix,stop):
    return range(start(prefix)-1,start(stop)-1)
app=lambda i: start(f'Приложение {i}. ')
assert len(note)==app(11)==app(10)+7 and len(deck)==24
assert contents[1]['t']=='1 Технический проект'
assert contents[-1]['t']=='Приложение 11. Оптический носитель информации'
assert not note[-1].get_image_info() and not note[-1].get_textbox((0,160,590,840)).strip()
for i in range(1,12):
    item=contents[-12+i]
    expected=' '.join(item['t'].lower().replace('. ', ' ', 1).split())
    opening=' '.join(note[app(i)-1].get_text().lower().split())
    if i==4:
        assert 'приложение 4' in opening and 'техническое задание' in opening
    else:
        assert expected in opening

conclusion=' '.join(deck[-1].get_text().split())
assert 'ЗАКЛЮЧЕНИЕ' in conclusion and 'Разработан технический проект' in conclusion
assert re.findall(r'(?<!\d)[1-6]\.',conclusion)==[f'{i}.' for i in range(1,7)]
targets=[x['page'] for x in contents]
assert targets==[x[2] for x in note.get_toc()]
links=[link for i in [3,4] for link in sorted(note[i].get_links(),key=lambda x:x['from'].y0)]
assert set(targets)=={l['page']+1 for l in links}
# У длинного названия может быть несколько строк с одной целью.
cursor=0
for idx in (3,4):
    ordered=sorted(note[idx].get_links(),key=lambda l:l['from'].y0)
    nums=[l for l in ordered if l['from'].x0>490]
    assert [l['page']+1 for l in nums]==targets[cursor:cursor+len(nums)]
    cursor+=len(nums)
    for link in ordered:
        if link['from'].x0<490:
            match=next(n for n in nums if n['from'].y1>=link['from'].y0)
            assert match['page']==link['page']
assert cursor==len(targets)
for p in note:
    assert p.rotation==0 and p.rect.width<p.rect.height
    if p.number+1 in {app(1),app(2),app(2)+1,app(3),app(3)+1,app(6),app(7),app(8),app(10)+4,app(10)+6}:
        images=p.get_image_info()
        assert len(images)==1 and images[0]['height']>images[0]['width']
        assert any(line['dir']==(1,0) and 'Рисунок П' in ''.join(s['text'] for s in line['spans'])
                   for block in p.get_text('dict',flags=0)['blocks'] for line in block.get('lines',[]))
    assert p.rect.height-max(b[3] for b in p.get_text('blocks'))>40
    if p.number in (3,4):
        assert 'Кафедра АСОИУ' not in p.get_text()
    if p.number>=5:
        assert p.get_text().splitlines()[0]==str(p.number+1)
text='\n'.join(p.get_text() for p in note if not app(4)<=p.number+1<app(5))
from insert_tz import source
# Сверяем каждый лист приложения 4 с вузовским PDF, кроме служебных колонтитулов.
with pdf.open(source.with_suffix('.pdf')) as original:
    assert app(5)-app(4)==len(original), 'Число страниц приложения 4 отличается от вузовского ТЗ'
    for i,leaf in enumerate(original):
        def words(p):
            return [w for w in p.get_text('words',sort=True) if 50<w[1]<790]
        src,dest=words(leaf),words(note[app(4)-1+i])
        assert [x[4] for x in src]==[x[4] for x in dest],i+1
        assert max(abs(x[j]-y[j]) for x,y in zip(src,dest) for j in (0,1))<0.5,i+1
    print(f'Сверены все страницы ТЗ ({len(original)}). Слова и их расположение совпадают с оригиналом.')
assert len(re.findall(r'Рисунок П?\d+\.\d+ –',text))==32
assert len(re.findall(r'Таблица 1\.\d+ –',text))==19
assert not re.search('Подосинников|Разработка и анализ требований|Гойдин|Федосеев|бронировани[ея] помещени|ВКР|отеля|20230848',text)
sizes=json.loads(Path('sizes.json').read_text())
landscape={tuple(sizes[k]) for k in ('info','bpmn-as-is-publication','bpmn-as-is-servers',
    'bpmn-to-be-publication','bpmn-to-be-servers','dfd-context','deployment','logical',
    'flow-dev','screens')}
def hashes(z):
    assert z.testzip() is None
    result=set()
    for path in z.namelist():
        if '/media/' not in path or not path.endswith('.png'):
            continue
        with Image.open(BytesIO(z.read(path))) as im:
            # Приводим развёрнутые схемы к ориентации исходника перед сверкой.
            if (im.height,im.width) in landscape:
                im=im.transpose(Image.Transpose.ROTATE_270)
            result.add(hashlib.sha256(im.convert('RGBA').tobytes()).digest())
    return result
with ZipFile('note.docx') as doc,ZipFile('deck.pptx') as ppt:
    note_images,deck_images=hashes(doc),hashes(ppt)
    def png_hashes(names):
        result=set()
        for name in names:
            with Image.open(f'img/{name}.png') as im:
                result.add(hashlib.sha256(im.convert('RGBA').tobytes()).digest())
        return result
    # Оргструктура и четыре процесса в презентации собраны из фигур PowerPoint.
    redrawn=png_hashes(['org','bpmn-as-is-publication','bpmn-as-is-servers',
                        'bpmn-to-be-publication','bpmn-to-be-servers'])
    extra=png_hashes(['state-project','welwise-hd','icon-user','icon-service'])
    extra |= png_hashes(['uml-'+k for k in ('actors','accounts','projects','collaboration','moderation','servers','nodes')])
    assert len(note_images)==33 and redrawn<=note_images
    sketches=png_hashes(['wf-'+k for k in ('auth','projects','draft','analytics','servers','nodes','queue','admin')])
    assert len(sketches)==8 and sketches<=note_images and sketches<=deck_images
    # В записке остаются отдельные диаграммы вариантов использования по ролям.
    note_only=png_hashes(['use','use-dev','use-mod','use-admin','use-player'])
    assert note_only<=note_images
    assert deck_images==(note_images-redrawn-note_only)|extra
    root=ET.fromstring(doc.read('word/document.xml'))
    w='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    def ptext(p):
        return ''.join(t.text or '' for t in p.iter(w+'t'))
    def bold(p):
        return any(b.get(w+'val','1') not in ('0','false','off') for b in p.iter(w+'b'))
    assert all(n.get(w+'fill','auto').lower() in ('ffffff','auto') for n in root.iter(w+'shd'))
    targetsDoc={b.get(w+'name') for b in root.iter(w+'bookmarkStart')}
    assert len(targetsDoc)==len(list(root.iter(w+'bookmarkStart')))
    for link in root.iter(w+'hyperlink'):
        if w+'anchor' in link.attrib:
            assert link.get(w+'anchor') in targetsDoc, link.get(w+'anchor')
    assert all('figure_a10_'+str(i) in targetsDoc for i in range(1,13))
    isApp=False
    for p in root.find(w+'body').findall(w+'p'):
        txt=ptext(p)
        if txt.startswith('ПРИЛОЖЕНИЕ '):
            isApp=int(txt.split()[-1])
        if p.find(w+'fldSimple') is not None:
            assert not bold(p)
        if txt.startswith('Таблица ') and ' – ' in txt:
            assert bold(p),txt
        if txt.startswith('Рисунок ') or re.match(r'С-[123]\.',txt):
            assert not bold(p),txt
        if isApp and isApp!=4 and txt.strip():
            assert bold(p) or txt.startswith(('Продолжение приложения','Рисунок ')), txt
        style=p.find(w+'pPr/'+w+'pStyle')
        if style is None:continue
        val=style.get(w+'val')
        if val in ['Heading2','Heading3','Heading4']:
            assert p.find(w+'pPr/'+w+'ind').get(w+'firstLine')=={'Heading2':'283','Heading3':'425','Heading4':'567'}[val], txt
    for size in root.findall('.//{*}pgSz'):
        assert size.get('{'+ET.QName(size).namespace+'}orient','portrait')=='portrait'
    assert len(ET.fromstring(ppt.read('ppt/presentation.xml')).findall('./{*}sldIdLst/{*}sldId'))==33
    code=re.compile(r'(?<![а-яА-Яa-zA-Z])[A-Z]{2,6}[-–‑]\d+|\bADR\b')
    assert not code.search(ptext(root)),code.findall(ptext(root))
    assert 'П4.1' not in ptext(root)
    with ZipFile('speech.docx') as speech:
        script=ET.fromstring(speech.read('word/document.xml'))
        paragraphs=[ptext(p) for p in script.iter(w+'p')]
    with pdf.open('speech.pdf') as printed:
        assert sum(p.get_text().count('[вперед]') for p in printed)==50
    for i in range(1,34):
        slide=ET.fromstring(ppt.read(f'ppt/slides/slide{i}.xml'))
        assert (slide.get('show')=='0')==(i>24)
        if 4<=i<=8:
            objects=slide.findall('.//{*}cNvPr')
            assert len({obj.get('id') for obj in objects})==len(objects)
            animated={obj.get('id') for obj in objects if re.match(r'a[0-9]+_',obj.get('name',''))}
            assert animated and animated=={t.get('spid') for t in slide.findall('.//{*}spTgt')}
            assert len(slide.findall('.//*[@nodeType="clickEffect"]'))==(4,4,5,5,2)[i-4]
        if i==8:
            # Матрица в записке и на слайде должна совпадать, включая знаки.
            def comparison_rows(t):
                return [[''.join(x.text or '' for x in c.iter('{*}t'))
                         for c in r.findall('{*}tc')] for r in t.findall('{*}tr')]
            analogs,=[t for t in root.iter(w+'tbl') if 'CrazyGames' in ptext(t)]
            rows=comparison_rows(analogs)
            assert rows==comparison_rows(slide.find('.//{*}tbl'))
            assert len(rows)==10 and all(len(row)==6 for row in rows)
            gaps=[k for k,row in enumerate(rows) if set(row[1:])=={'−'}]
            names={obj.get('id'):obj.get('name') for obj in objects}
            clicks=slide.find('.//*[@nodeType="mainSeq"]/{*}childTnLst')
            groups=[{names[t.get('spid')] for t in group.findall('.//{*}spTgt')} for group in clicks]
            expected_groups=[{f'a{n}_comparison_row_{k}'} for n,k in enumerate(gaps,1)]
            expected_groups[-1].add('a2_customer_need')
            assert groups==expected_groups
        if 11<=i<=14:
            assert slide.find('.//{*}timing') is None
            expected=[['actors','accounts'],['projects','collaboration'],['moderation','servers'],['nodes']][i-11]
            assert [x.get('name') for x in slide.findall('.//{*}pic/{*}nvPicPr/{*}cNvPr')]==['uml-'+k for k in expected]
            for j in range(len(expected)):
                assert f'Рис. {2*(i-11)+1+j} — ' in ''.join(slide.itertext())
        pictures=[x.get('name') for x in slide.findall('.//{*}pic/{*}nvPicPr/{*}cNvPr')]
        assert ('deployment' in pictures)==(i==16)
        if i==16:
            assert pictures==['deployment'] and 'ДИАГРАММА РАЗВЁРТЫВАНИЯ' in ''.join(slide.itertext())
        if i==15:
            assert 'АРХИТЕКТУРНЫЕ РЕШЕНИЯ' in ''.join(slide.itertext())
        if i==22:
            assert slide.find('.//{*}pic/{*}nvPicPr/{*}cNvPr').get('name')=='screens'
        if i==23:
            names={obj.get('id'):obj.get('name') for obj in slide.iter('{*}cNvPr')}
            assert len(slide.findall('.//{*}pic'))==8
            clicks=slide.find('.//*[@nodeType="mainSeq"]/{*}childTnLst')
            assert len(clicks)==7
            for j,group in enumerate(clicks,1):
                targetsUI=[names[t.get('spid')] for t in group.findall('.//{*}set//{*}spTgt')]
                key=['projects','draft','analytics','servers','nodes','queue','admin'][j-1]
                assert targetsUI==[f'a{j}_{part}wf-{key}' for part in ('panel-','','caption-')]
                assert len(group.findall('.//*[@nodeType="clickEffect"]'))==1
        if i in (20,21):
            pictures=[x.get('name') for x in slide.findall('.//{*}pic/{*}nvPicPr/{*}cNvPr')]
            assert pictures==(['sequence'] if i==20 else ['state','state-project'])
        if i==19:
            assert slide.find('.//{*}srcRect').get('b')=='5500'
            assert 'POSTGRESQL' not in ''.join(slide.itertext()).upper()
            assert pictures==['logical']
        assert 'logical-detail' not in pictures
        if i==10:
            assert all(t in ''.join(slide.itertext()) for t in ('50 мс','99,9 %','5 секунд','75 секунд'))
        notes=ET.fromstring(ppt.read(f'ppt/notesSlides/notesSlide{i}.xml'))
        if i<=24:
            body=next(o for o in notes.iter('{*}sp') if o.find('.//{*}ph[@type="body"]') is not None)
            cues=[''.join(p.itertext()) for p in body.iter('{*}p')]
            clicks=len(slide.findall('.//*[@nodeType="clickEffect"]'))
            assert len(cues)==1+clicks+(i<24),i
            assert not cues[0].startswith('[вперед]') and all(t.startswith('[вперед] ') for t in cues[1:]),i
            if i<24:assert cues[-1]==f'[вперед] → слайд {i+1}'
            startAt=paragraphs.index(cues[0])
            assert paragraphs[startAt:startAt+len(cues)]==cues,i
        assert len(''.join(notes.itertext()))>30
        for part in (slide,notes):
            assert not code.search(''.join(part.itertext())),i
    for page in deck:
        for b in page.get_text('blocks'):
            assert b[0]>=0 and b[1]>=0 and b[2]<=page.rect.width and b[3]<=page.rect.height,(i,b)
assert 'даталогическ' not in text.lower()
assert 'Рисунок П8.2' not in text and 'Таблица П8.2' in text
assert len(targets)==43
assert len(re.findall(r'Таблица П\d+\.\d+ –',text))==12
assert not re.search('лабораторн|методическ|ГОСТ 34|материалам работ', text, re.I)
sources=' '.join(note[i].get_text() for i in span('Список использованных','Приложение 1. '))
assert all(re.search(r'(?m)^ *'+str(i)+r'\. ',sources) for i in range(1,18))
cited=set()
for group in re.findall(r'\[([0-9, –]+)\]', ' '.join(p.get_text() for p in list(note)[5:start('Список использованных')-1])):
    for pair in group.split(','):
        seq=[int(x) for x in pair.split('–')]
        cited.update(range(seq[0],seq[-1]+1))
assert cited==set(range(1,18)),cited
# Номера содержательных приложений в порядке первого упоминания. Лист для носителя указан в содержании.
body=' '.join(p.get_text() for p in list(note)[5:start('Заключение')-1])
mentions=[int(a or b) for a,b in re.findall(r'П(\d+)\.\d+|[Пп]риложени[еяи]\s+(\d+)',body)]
assert list(dict.fromkeys(mentions))==list(range(1,11)),mentions
# Проверяем каждую ссылку в DOCX и место перехода в печатной версии.
expected=[]
for node in root.iter(w+'hyperlink'):
    match=re.fullmatch(r'(figure|table)_a(\d+)_(\d+)',node.get(w+'anchor',''))
    if match:
        kind,i,j=match.groups()
        label=('Таблица' if kind=='table' else 'Рисунок')+f' П{i}.{j} –'
        pg,=[p.number for p in note if label in ' '.join(p.get_text().split())]
        expected.append((f'П{i}.{j}',pg))
actual=[]
tzlinks=[]
for p in list(note)[5:]:
    for link in p.get_links():
        if link.get('page',-1)<0:continue
        if 'приложение 4' in ' '.join(p.get_textbox(link['from']).lower().split()):
            tzlinks.append(link['page']+1)
            continue
        label=re.search(r'П\d+\.\d+',p.get_textbox(link['from']))
        assert label,(p.number,link)
        actual.append((label[0],link['page']))
assert sorted(actual)==sorted(expected),(set(expected)-set(actual),set(actual)-set(expected))
assert tzlinks==[app(4)],tzlinks
print('Проверено ссылок на приложения:',len(actual)+len(tzlinks))
for p in list(note)[6:start('Заключение')-2]:
    assert max(b[3] for b in p.get_text('blocks'))>=565, p.number+1
assert 'КП-20232331' in text and 'Морозов А. В.' in text
for item in contents:
    assert item['page']<=len(note)
    if not item['t'].startswith('Приложение'):
        normalize=lambda s:re.sub(r'\s+', '',s).lower()
        assert normalize(item['t']) in normalize(note[item['page']-1].get_text()),item
for i in range(1,20):
    assert re.search(r'[Тт]аблиц[еуы] 1\.'+str(i)+r'(?!\d)',' '.join(text.split())),i
for i in range(1,7):
    assert re.search(r'[Рр]исун(?:ке|ок) 1\.'+str(i)+r'(?!\d)',' '.join(text.split())),i
chapter=' '.join(note[i].get_text() for i in span('1.2 ','1.3 '))
for i in range(1,9):assert f'АР-{i:02}' in text
for i in range(1,17):
    assert f'ФТ-{i:02}' in chapter
    assert chapter.count(f'ПИ-{i:02}.')==1
for i in range(1,16):
    assert f'БП-{i:02}' in chapter
for i,name in enumerate(['ОНТОЛОГИЧЕСКАЯ','ИНФОЛОГИЧЕСКАЯ','ЛОГИЧЕСКАЯ'],16):
    assert name in deck[i].get_text()
assert 'Проектирование и архитектура программных систем' in deck[0].get_text()
assert 'Морозов' in deck[0].get_text()
print(f'Проверены {len(note)} стр., {len(targets)} ссылки содержания, 32 таблицы и 32 рисунка. Слайды с заметками — 24 основных, 9 скрытых.')
