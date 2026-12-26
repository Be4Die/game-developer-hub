import os,sys,subprocess as sp,json,shutil
from PIL import Image
from pathlib import Path
src=Path(__file__).resolve().parent
os.chdir(src)
docs=src.parents[1]
g=docs/'explanatory-note/src/diagrams'
sp.run([sys.executable,'models.py'],check=True)
out=Path('img');out.mkdir(exist_ok=True)
sp.run(['plantuml','-charset','UTF-8','-tpng','-o',str(out.resolve()),*map(str,Path('diagrams').glob('*.puml'))],check=True)
for path in [*Path('diagrams').glob('*.svg'),g/'print/landscape-as-is.svg',g/'org.svg',g/'dfd-context.svg',g/'dfd-0.svg',docs/'c4/context.svg']:
 sp.run(['rsvg-convert','-w','2400','-b','white',str(path),'-o',str(out/(path.stem+'.png'))],check=True)
for path in g.glob('wf-*.png'):shutil.copy(path,out)
for name in ('welwise-hd.png','site-tall.jpg','icon-user.png','icon-service.png'):shutil.copy(docs/'presentation/src/img'/name,out)
for key in ('actors','accounts','projects','collaboration','moderation','servers','nodes'):
 shutil.copy(docs/'use-case'/(key+'.png'),out/('uml-'+key+'.png'))
shutil.copy('agtu.png',out)
json.dump({p.stem:Image.open(p).size for p in sorted(out.glob('*.png')) if p.stem not in {'er','er4','ontology'}},open('sizes.json','w'))
