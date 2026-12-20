from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
from lxml import etree as E
import sys
w='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
for arg in sys.argv[1:]:
 path=Path(arg)
 with ZipFile(path) as z: items={k:z.read(k) for k in z.namelist() if not k.endswith('/')}
 if 'word/document.xml' in items:
  root=E.fromstring(items['word/document.xml'])
  for tag in ('bookmarkStart','bookmarkEnd'):
   for i,x in enumerate(root.iter(w+tag),1):x.set(w+'id',str(i))
  items['word/document.xml']=E.tostring(root,encoding='utf-8',xml_declaration=True,standalone=True)
 for name in items:
  if name.startswith('ppt/') and name.endswith('.xml'):
   items[name]=items[name].replace(b'lang="en-US"',b'lang="ru-RU"')
 with ZipFile(path,'w',compression=ZIP_DEFLATED) as z:
  for name,b in items.items():z.writestr(name,b)
