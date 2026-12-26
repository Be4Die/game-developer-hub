"""Перенос вузовского ТЗ как редактируемого раздела с его стилями и списками."""
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as ET

source = Path(__file__).resolve().parents[2] / 'Техническое_Задание_ВУЗ.docx'
w = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

def text(node):
    return ''.join(t.text or '' for t in node.iter(w+'t'))

def dump(node):
    return ET.tostring(node, encoding='utf-8', xml_declaration=True, standalone=True)

def merge(filename):
    with ZipFile(filename) as doc, ZipFile(source) as tz:
        parts = {k:doc.read(k) for k in doc.namelist()}
        document = ET.fromstring(parts['word/document.xml'])
        styles = ET.fromstring(parts['word/styles.xml'])
        original = ET.fromstring(tz.read('word/document.xml')).find(w+'body')
        original_styles = ET.fromstring(tz.read('word/styles.xml'))
        assert document.find('.//'+w+'numPr') is None
        parts['word/numbering.xml'] = tz.read('word/numbering.xml')
    body = document.find(w+'body')
    cover, terms = [next(p for p in body if text(p)==key) for key in ('TZ_COVER','TZ_BODY')]
    # Секция хранится в завершающем абзаце. Удаление маркера с sectPr
    # объединит ТЗ с соседним разделом и изменит колонтитулы и нумерацию.
    for marker in (cover, terms):
        if marker.find('.//'+w+'sectPr') is not None:
            raise ValueError('Разрыв раздела попал в маркер ТЗ. Проверьте версию docx в package.json (9.5.1).')
    # Исходный редактор сохраняет часть свойств вне порядка, заданного OOXML.
    # Меняем только порядок свойств без изменения их значений.
    def arrange(root, tag, order):
        keys = [w+k for k in order.split()]
        for element in root.iter(w+tag):
            element[:] = sorted(element, key=lambda x: keys.index(x.tag))
    arrange(original,'tcPr','cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText vAlign')
    arrange(original,'tcMar','top left bottom right')
    numbers = ET.fromstring(parts['word/numbering.xml'])
    arrange(numbers,'lvl','start numFmt lvlRestart pStyle isLgl suff lvlText lvlPicBulletId legacy lvlJc pPr rPr')
    parts['word/numbering.xml'] = dump(numbers)
    sty = {s.get(w+'styleId'):s for s in original_styles.findall(w+'style')}
    base = next(k for k,s in sty.items() if s.get(w+'type')=='paragraph' and s.get(w+'default')=='1')
    ids = {s.get(w+'val') for s in original.iter(w+'pStyle')} | {base}
    for key in sorted(ids):
        s = deepcopy(sty[key])
        s.attrib.pop(w+'default',None)
        s.set(w+'styleId','TZ'+key)
        name=s.find(w+'name')
        name.set(w+'val','ТЗ '+name.get(w+'val'))
        for el in s:
            if el.tag in (w+'basedOn',w+'next'):
                el.set(w+'val','TZ'+el.get(w+'val'))
        pr=s.find(w+'pPr')
        for tag in pr.findall(w+'outlineLvl'): pr.remove(tag)
        if key==base:
            pr.find(w+'spacing').set(w+'line','240')
            pr.find(w+'ind').set(w+'firstLine','0')
            ET.SubElement(pr,w+'jc',{w+'val':'left'})
        styles.append(s)
    for p in original.iter(w+'p'):
        pr=p.find(w+'pPr')
        if pr is None:
            pr=ET.Element(w+'pPr')
            p.insert(0,pr)
        link=pr.find(w+'pStyle')
        if link is None:
            link=ET.Element(w+'pStyle')
            pr.insert(0,link)
        link.set(w+'val','TZ'+link.get(w+'val',base))
    cut, = [i for i,p in enumerate(original) if p.find('.//'+w+'br[@'+w+'type="page"]') is not None]
    assert not text(original[cut]) and original[-1].tag==w+'sectPr'
    # После разрыва раздела Writer добавляет интервал перед первым заголовком.
    # В исходном ТЗ он поглощается явным разрывом страницы.
    original[cut+1].find(w+'pPr/'+w+'spacing').set(w+'before','0')
    for marker,blocks in [(cover,list(original)[:cut]),(terms,list(original)[cut+1:-1])]:
        for block in blocks:
            marker.addprevious(block)
        body.remove(marker)
    parts['word/document.xml']=dump(document)
    parts['word/styles.xml']=dump(styles)
    with ZipFile(filename,'w',compression=ZIP_DEFLATED) as out:
        for name,data in parts.items():out.writestr(name,data)

if __name__=='__main__':
    merge('note.docx')
