"""Generate the three ER views and the vocabulary map. Coordinates in SVG user units."""
from pathlib import Path
from html import escape
from PIL import ImageFont
import re,subprocess
from functools import lru_cache

here=Path(__file__).resolve().parent
schema={}
for migration in sorted((here.parents[2]/'src').glob('*/migrations/init.sql')):
    sql=re.sub(r'--.*','',migration.read_text())
    for name,body in re.findall(r'CREATE TABLE IF NOT EXISTS (\w+)\s*\((.*?)\);',sql,re.S):
        schema[name]={s[0]:s[1] for l in body.splitlines() if len(s:=l.strip().rstrip(',').split(None,1))==2}
@lru_cache(None)
def font(size,bold):
    return ImageFont.truetype(subprocess.check_output(['fc-match','Times New Roman'+(':style=Bold' if bold else ''),'-f','%{file}']).decode(),size)
def text(x,y,t,z=26,b=False,align='middle',maxw=None):
    if maxw:
        while font(z,b).getlength(t)>maxw:z-=1
        assert z>=22,(t,z)
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{z}" font-weight="{700 if b else 400}">{escape(t)}</text>')
def line(path,dash=False):
    style='stroke-dasharray="11 7"' if dash else ''
    svg.append(f'<path d="{path}" fill="none" stroke="#181818" stroke-width="2.3" {style}/>')
def box(x,y,w,h,title,rows):
    head=44 if rows else h
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="white" stroke="black" stroke-width="2.4"/>')
    svg.append(f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="{head-2}" fill="#efefef"/>')
    if not rows:
        parts=title.split() if len(title)>14 else [title]
        if len(parts)>2:parts=[' '.join(parts[:2]),parts[2]]
        for k,t in enumerate(parts):
            text(x+w/2,y+h/2+12+(k-(len(parts)-1)/2)*41,t,38,True,maxw=w-12)
    else:
        text(x+w/2,y+head/2+9,title,28,True,maxw=w-15)
    if rows:line(f'M{x} {y+head}h{w}')
    for i,r in enumerate(rows):
        text(x+11,y+head+((i+.5)*(h-head)/len(rows))+8,r,26,False,'start',w-19)
def start(w,h):
    global svg
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Times New Roman" xml:space="preserve">']
def end(k):
    (here/'diagrams'/(k+'.svg')).write_text('\n'.join(svg+['</svg>']))
def marker(a,b,m):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    u,v=dx/(abs(dx)+abs(dy)),dy/(abs(dx)+abs(dy))
    def pt(i,j=0):return f'{x+i*u-j*v} {y+i*v+j*u}'
    if m=='arrow':line(f'M{pt(16,8)} L{pt(0)} {pt(16,-8)}');return
    if m=='N':line(f'M{pt(0,-11)} L{pt(20)} {pt(0,11)}')
    else:line(f'M{pt(10,-11)} L{pt(10,11)}')
    if m=='1':line(f'M{pt(20,-11)} L{pt(20,11)}')
    else:svg.append(f'<circle cx="{x+30*u}" cy="{y+30*v}" r="8" fill="white" stroke="black" stroke-width="2.2"/>')
def link(ps,m='N',dash=False,source='1'):
    line('M'+' L'.join(f'{x} {y}' for x,y in ps),dash)
    if source:marker(ps[0],ps[1],source)
    marker(ps[-1],ps[-2],m)
concepts=[
 ('Разработчик','Имя или студия','Контакт для связи'),('Проект','Название и описание','Жанр и режим игры'),('Серверная сборка','Номер версии','Образ и порт'),('Вычислительный узел','Адрес','Доступные ресурсы'),
 ('Релиз','Версия и адрес','Дата публикации'),('Клиентская сборка','Номер версии','Архив и размер'),('Экземпляр сервера','Адрес и порт','Число свободных мест'),('Игровой сеанс','Начало','Окончание'),
 ('Решение','Дата и результат','Обоснование'),('Заявка на выпуск','Автор и дата подачи','Состояние проверки'),('Модератор','Имя','Контакт для связи'),('Игрок','Имя в игре','Код игрока')]
# The ontology uses the same vocabulary and reading order as the ER view.
for er in (False,True):
    w=300; h=148 if er else 109
    dx=482; dy=290 if er else 245
    start(dx*3+w+12,dy*2+h+12)
    pos=[(6+i%4*dx,6+i//4*dy) for i in range(12)]
    for i,(title,*rows) in enumerate(concepts):
        box(*pos[i],w,h,title,rows if er else [])
    def rel(i,j,label,m='N',source='1'):
        x,y=pos[i];X,Y=pos[j]
        if y==Y:
            a=(x+w*(X>x),y+h/2); b=(X+w*(x>X),Y+h/2)
            text((a[0]+b[0])/2,a[1]-20,label,26 if er else 34,maxw=dx-w-4)
        else:
            a=(x+w/2,y+h*(Y>y)); b=(X+w/2,Y+h*(y>Y))
            text(a[0]+(-15 if i==2 else 15),(a[1]+b[1])/2+7,label,26 if er else 34,False,'end' if i==2 else 'start',240)
        link([a,b],m if er else 'arrow',False,source if er else None)
    rel(0,1,'ведёт');rel(1,2,'имеет');rel(1,5,'включает');rel(4,5,'использует','1','N')
    rel(2,6,'задаёт версию');rel(6,7,'обслуживает' if er else 'ведёт')
    rel(11,7,'участвует в' if er else 'играет в','N','N')
    rel(10,9,'проверяет','N','?');rel(9,8,'получает','?');rel(9,5,'указывает','1','N')
    rel(8,4,'разрешает','?')
    x,y=pos[3]; X,Y=pos[6]
    link([(x+72,y+h),(x+72,(y+h+Y)/2),(X+w-54,(y+h+Y)/2),(X+w-54,Y)],'N' if er else 'arrow',False,'1' if er else None)
    text((x+X+w)/2,(y+h+Y)/2-12,'размещает',26 if er else 34)
    end('info' if er else 'ontology-map')

# The two system views share positions. A dotted path crosses the service boundary.
nodes=[
 ('Сеанс доступа','Код сеанса|Пользователь|Срок действия','sessions','id user_id expires_at'),
 ('Пользователь','Код пользователя|Электронная почта|Роль|Состояние','users','id email role status'),
 ('Участие в проекте','Код участия|Проект|Пользователь|Права','project_members','id project_id user_id permissions'),
 ('Черновик','Проект|Название|Активная версия','project_drafts','project_id title_ru active_build_version'),
 ('Релиз','Код релиза|Проект|Версия|Признак актуальности','project_releases','id project_id version is_active'),
 ('Проект','Код проекта|Владелец|Состояние|Признак проверки','projects','id owner_id status is_under_review'),
 ('Клиентская сборка','Код сборки|Проект|Версия|Путь к архиву','project_builds','id project_id version file_path'),
 ('Политика игры','Проект|Режим запуска|Целевое число копий','game_policies','game_id mode target_instances'),
 ('Аудит-снимок','Код снимка|Заявка|Результат|Данные проверки','moderation_snapshots','id request_id status snapshot_json'),
 ('Заявка','Код заявки|Проект|Состояние|Данные при подаче','moderation_requests','id project_id status snapshot_meta'),
 ('Сообщение','Код сообщения|Проект|Заявка, если есть|Текст','moderation_messages','id project_id request_id content'),
 ('Вложение','Код вложения|Сообщение, если есть|Имя файла','moderation_attachments','id message_id file_name'),
 ('Узел','Код узла|Адрес|Состояние','nodes','id address status'),
 ('Экземпляр сервера','Код экземпляра|Узел|Серверная сборка|Порт узла','instances','id node_id server_build_id host_port'),
 ('Серверная сборка','Код сборки|Проект|Версия|Образ','server_builds','id game_id version image_tag'),
 ('Квота площадки','Код квоты|Проект|Предел экземпляров|Признак действия','platform_grants','id game_id max_instances is_active')]
def column(t,k):
    decl=schema[t][k]
    typ=decl.split()[0].lower().replace('bigserial','bigint').replace('integer','int').replace('timestamp','timestamptz')
    prefix=''.join(v for key,v in [('PRIMARY KEY','PK '),('REFERENCES','FK '),('UNIQUE','U ')] if key in decl)
    return prefix+k+'  '+typ
for db in (False,True):
    start(1710,1192)
    w=352;h=193;dx=432;dy=305
    pos=[(6+i%4*dx,6+i//4*dy) for i in range(16)]
    for i,(title,attrs,t,columns) in enumerate(nodes):
        box(*pos[i],w,h,t if db else title,[column(t,k) for k in columns.split()] if db else attrs.split('|'))
    def east(i,j,source='1',ext=False):
        x,y=pos[i];X,Y=pos[j]
        link([(x+w*(i<j),y+90),(X+w*(i>j),Y+90)],'?' if j==8 else 'N',ext,source)
    east(1,0);east(1,2,ext=True);east(5,4);east(5,6);east(9,8);east(9,10,'?');east(10,11,'?');east(12,13);east(14,13)
    link([(560,199),(560,311)],'N',True)
    link([(525,504),(525,616)],'N',True)
    link([(647,311),(647,239),(976,239),(976,199)])
    link([(738,311),(738,255),(1415,255),(1415,199)],'?' if db else '1')
    link([(780,311),(780,271),(1530,271),(1530,311)],'?',True)
    link([(630,504),(630,576),(1045,576),(1045,616)],'N',True)
    link([(735,504),(735,560),(1682,560),(1682,850),(1050,850),(1050,921)],'N',True)
    link([(780,504),(780,544),(1702,544),(1702,875),(1516,875),(1516,921)],'?',True)
    text(855,1165,('PK — первичный ключ      FK — внешний ключ      U — уникальность      Пунктир — связь между сервисами без внешнего ключа' if db else 'Двойная черта — один      Круг и черта — ноль или один      Круг и три луча — ноль или много      Пунктир — связь доменов'),26,maxw=1660)
    end('physical' if db else 'logical')

# Same six entities at projection size. The full views remain in the backup slides.
for db in (False,True):
    start(1260,510)
    for i,idx in enumerate((3,5,6,8,9,10)):
        title,attrs,t,columns=nodes[idx]
        box(6+448*(i%3),6+303*(i//3),352,193,t if db else title,
            [column(t,k) for k in columns.split()] if db else attrs.split('|'))
    link([(454,100),(358,100)],'?' if db else '1')
    link([(806,100),(902,100)])
    link([(630,199),(630,309)],'N',True)
    link([(737,199),(737,250),(1078,250),(1078,309)],'N',True)
    link([(454,400),(358,400)],'?')
    link([(806,400),(902,400)],'N',False,'?')
    end('physical-detail' if db else 'logical-detail')
