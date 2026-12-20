"""Записать в поля PAGEREF номера из фактической вёрстки документа."""
import json
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as ET
import pymupdf as pdf

def cache():
    path=Path("note.docx")
    index=Path("contents.json")
    toc=json.loads(index.read_text())
    with pdf.open("note.pdf") as d:
        pages=d.get_toc()
    w='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    temp=path.with_suffix(".tmp")
    with ZipFile(path) as src, ZipFile(temp,"w") as out:
        root=ET.fromstring(src.read('word/document.xml'))
        fields=list(root.iter(w+'fldSimple'))
        for field,row,(level,title,number) in zip(fields,toc,pages,strict=True):
            assert field.get(w+'instr').split()[:2]==['PAGEREF',row['id']]
            assert level==row['level'] and row['t'].lower().startswith(title.lower()),(row,title)
            row['page']=number
            field.find('.//'+w+'t').text=str(number)
        xml=ET.tostring(root, encoding="UTF-8",xml_declaration=True,standalone=True)
        for part in src.infolist():
            out.writestr(part, xml if part.filename=='word/document.xml' else src.read(part))
    temp.replace(path)
    index.write_text(json.dumps(toc,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':
    cache()
