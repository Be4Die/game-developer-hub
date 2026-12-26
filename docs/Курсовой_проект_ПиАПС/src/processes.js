// Приложения 2 и 3 КП. Координаты в сетке 1000 × 562,5.
// Имена aN_ объединяют фигуры для появления по щелчку в postprocess.py.
module.exports = function processes(deck, slide, notes) {
 const S=deck.shapes, ink='181818', white='FFFFFF'
 function model(index, lanes) {
  const before=index<2, color=before?'C62828':'267B36'
  const s=slide('Модель процесса «'+(before?'Как есть':'Как будет')+'»',notes[index])
  const rect=(x,y,w,h)=>({x:x/75,y:y/75,w:w/75,h:h/75})
  function text(t,x,y,w,h,size=13,opts={}){
   s.addText(t,{...rect(x,y,w,h),fontSize:size,margin:0,align:'center',valign:'middle',color:ink,paraSpaceAfter:0,paraSpaceBefore:0,...opts})
  }
  function shape(type,x,y,w,h,width=1,fill=white,opts={}){
   s.addShape(type,{...rect(x,y,w,h),line:{color:ink,width},fill:fill?{color:fill}:{type:'none'},...opts})
  }
  function line(x,y,u,v,arrow=false){
   s.addShape(S.LINE,{...rect(Math.min(x,u),Math.min(y,v),Math.abs(u-x),Math.abs(v-y)),flipH:u<x,flipV:v<y,line:{width:1,color:ink,...(arrow?{endArrowType:'triangle'}:{})}})
  }
  function flow(...points){
   for(let i=2;i<points.length;i+=2)line(points[i-2],points[i-1],points[i],points[i+1],i===points.length-2)
  }
  text(index%2?'Управление игровыми серверами':'Публикация и обновление игры',40,62,920,30,18,{color:'295B8D'})
  let top=99
  for(const [name,bottom] of lanes){
   const h=bottom-top
   shape(S.RECTANGLE,25,top,950,h,.85)
   line(66,top,66,bottom)
   text(name,45.5-h/2,top+h/2-20,h,40,name.includes('CI')?10.5:12,{rotate:270})
   top=bottom
  }
  const nodes={}
  function task(id,x,y,w,t,kind='user',h=52){
   const left=x-w/2,up=y-h/2
   nodes[id]=[left,up,w,h]
   shape(S.ROUNDED_RECTANGLE,left,up,w,h,1,white,{rectRadius:.09})
   s.addImage({path:'img/icon-'+kind+'.png',...rect(left+4,up+3,11,11)})
   text(t,left+2,up+9,w-4,h-9,t.startsWith('Запросить размещение')?11.8:12.5)
  }
  function event(x,y,type,label='',dx=0,dy=25,nonInterrupting=false){
   const dash=nonInterrupting?'dash':'solid'
   shape(S.OVAL,x-12,y-12,24,24,1,white,{line:{color:ink,width:type==='end'?2.6:1,dashType:dash}})
   if(type!=='start'&&type!=='end'){
    shape(S.OVAL,x-9,y-9,18,18,.8,null,{line:{color:ink,width:.8,dashType:dash}})
    if(type==='timer'){line(x,y,x,y-6);line(x,y,x+5,y)}
    if(type==='msg'){shape(S.RECTANGLE,x-6,y-4,12,8,.8);line(x-6,y-4,x,y);line(x,y,x+6,y-4)}
    if(type==='error')shape(S.LIGHTNING_BOLT,x-5,y-7,10,14,.5,ink)
    if(type==='cond'){shape(S.RECTANGLE,x-4,y-6,8,12,.7);for(let n=-3;n<=3;n+=3)line(x-2,y+n,x+2,y+n)}
   }
   if(label)text(label,x+dx-69,y+dy-14,138,28,11.5)
  }
  function gate(x,y,t,dy=-28){
   shape(S.DIAMOND,x-17,y-17,34,34)
   text('×',x-12,y-13,24,24,18)
   if(t)text(t,x-67,y+dy-10,134,20,11.5)
  }
  function marker(n,x,y,name){
   shape(S.OVAL,x-11,y-11,22,22,1,color,{line:{color:white,width:1},objectName:name})
   text(String(n),x-11,y-11,22,22,14,{bold:true,color:white,objectName:name+'_number'})
  }
  function highlight(items){
   const w=950/items.length
   items.forEach(([ids,caption],i)=>{
    const n=i+1,key='a'+n+'_'
    for(const id of ids){
     const [x,y,a,b]=nodes[id]
     shape(S.ROUNDED_RECTANGLE,x-4,y-4,a+8,b+8,2,null,{line:{color,width:2,dashType:'dash'},objectName:key+id})
     marker(n,x+a+2,y-4,key+id+'_dot')
    }
    const x=25+i*w
    marker(n,x+13,514,key+'legend')
    text(caption,x+31,481,w-35,66,14,{align:'left',objectName:key+'caption'})
   })
  }
  return {task,flow,event,gate,text,highlight,shape,nodes}
 }
 const auto='service'
 {
  const {task,flow,event,gate,text,highlight}=model(0,[['Разработчик',205],['Инженер по\nэксплуатации / CI',296],['Модератор',387],['Менеджер',470]])
  event(99,159,'start','Игра готова',4,35)
  task('request',205,159,134,'Запросить размещение\nв чате')
  task('setup',205,250,146,'Настроить репозиторий\nи конвейер')
  task('upload',370,159,126,'Загрузить сборку\nв репозиторий')
  task('test',370,250,127,'Развернуть\nтестовую версию',auto)
  task('link',530,159,136,'Передать ссылку\nи описание в чат')
  task('review',530,340,132,'Проверить игру\nв тестовой среде')
  gate(692,340,'Одобрено?',30)
  task('fix',692,159,125,'Доработать игру\nпо замечаниям')
  task('deploy',819,250,143,'Вручную перенести\nв рабочую среду')
  event(792,428,'timer','Раз в месяц',0,24)
  task('stats',906,428,118,'Передать автору\nстатистику игры')
  event(941,159,'end','Игра опубликована',-67,1)
  flow(111,159,138,159);flow(205,185,205,224);flow(278,250,292,250,292,159,307,159)
  flow(370,185,370,224);flow(433.5,250,447,250,447,159,462,159);flow(530,185,530,314)
  flow(596,340,675,340);flow(692,323,692,185);text('Нет',695,270,36,19,12)
  flow(692,133,692,111,370,111,370,133);flow(709,340,769,340,769,276);text('Да',723,319,35,19,12)
  flow(827,276,827,372,792,372,792,416);flow(804,428,847,428);flow(941,402,941,171)
  highlight([[['setup'],'Отдельная настройка для каждой игры'],[['link'],'Замечания в чате трудно связать с версией'],[['deploy'],'Выпуск зависит от инженера'],[['stats'],'Статистика доступна раз в месяц']])
 }
 {
  const {task,flow,event,gate,text,highlight,nodes}=model(1,[['Разработчик',299],['Инженер по\nэксплуатации',470]])
  event(105,168,'start','Сборка готова',12,33)
  task('request',223,168,132,'Запросить размещение\nв чате')
  task('setup',223,382,142,'Настроить конвейер\nи сервер вручную')
  task('image',399,168,133,'Загрузить образ\nв репозиторий')
  task('deliver',399,382,130,'Доставить образ\nна сервер',auto)
  task('start',570,168,131,'Запросить запуск\nв мессенджере')
  task('run',570,382,132,'Вручную запустить\nконтейнер')
  gate(726,168,'Нужна операция?')
  task('ask',848,255,154,'Запросить перезапуск\nили журнал')
  task('logs',848,382,154,'Выполнить команду\nи прислать журнал')
  event(923,168,'end','Сервер работает\nкруглосуточно',-4,34)
  nodes.idle=[871,153,95,64]
  flow(117,168,157,168);flow(223,194,223,356);flow(294,382,313,382,313,168,332.5,168)
  flow(399,194,399,356);flow(464,382,484,382,484,168,504.5,168);flow(570,194,570,356)
  flow(636,382,666,382,666,168,709,168);flow(743,168,911,168);text('Нет',791,145,35,20)
  flow(726,185,726,255,771,255);text('Да',730,213,35,20)
  flow(848,281,848,356);flow(771,382,698,382,698,168,709,168)
  highlight([[['setup'],'Каждый сервер настраивают вручную'],[['run'],'Запуск через инженера'],[['logs'],'Журнал можно получить только по запросу'],[['idle'],'Простой без игроков']])
 }
 {
  const {task,flow,event,gate,text,highlight,nodes}=model(2,[['Разработчик',216],['Система',356],['Модератор',470]])
  event(99,164,'start','Новая игра\nили версия',8,30)
  task('upload',211,164,132,'Заполнить карточку,\nзагрузить сборку')
  task('sandbox',211,276,136,'Распаковать сборку\nв песочнице',auto)
  task('apply',398,164,148,'Проверить в песочнице,\nподать заявку')
  task('version',398,276,144,'Создать заявку\nна версию',auto)
  task('check',565,412,150,'Взять заявку,\nпроверить версию')
  gate(697,412,'Правила соблюдены?',33)
  task('fix',676,164,129,'Исправить игру\nпо замечаниям')
  task('release',828,276,126,'Разместить игру\nв каталоге',auto)
  task('report',828,164,129,'Смотреть аналитику,\nвыгружать отчёт')
  event(945,164,'end','Игра\nопубликована',-13,30)
  flow(111,164,145,164);flow(211,190,211,250);flow(279,276,301,276,301,164,324,164)
  flow(398,190,398,250);flow(398,302,398,412,490,412);flow(640,412,680,412)
  flow(697,395,697,190);text('Нет',701,325,36,19,12)
  flow(697,138,697,110,211,110,211,138)
  flow(714,412,828,412,828,302);text('Да',732,391,34,19,12)
  flow(828,250,828,190);flow(892.5,164,933,164)
  for(const [x,end,caption] of [[470,565,'Данные неполны.\nЗаявка не создана'],[891,947,'Сбой. Заявка\nостаётся на проверке']]){
   event(x,276,'error');flow(x+12,276,end-12,276);event(end,276,'end',caption,end===947?-39:0,53)
  }
  nodes.version[2]+=13;nodes.release[2]+=13
  highlight([[['sandbox'],'Песочница без участия инженера'],[['version'],'Заявка связана с версией сборки'],[['check'],'Замечания в чате проекта'],[['release'],'Публикация без ручного переноса'],[['report'],'Статистика по запросу автора']])
 }
 {
  const {task,flow,event,gate,text,highlight,shape,nodes}=model(3,[['Разработчик',207],['Модератор',275],['Система',470]])
  event(92,151,'start','Нужен сервер',17,39)
  task('upload',193,151,131,'Загрузить серверную\nсборку')
  gate(310,151,'Свой узел?')
  task('own',452,127,148,'Подключить агент узла','user',32)
  task('quota',452,182,148,'Подать заявку на квоту','user',32)
  task('approve',627,241,140,'Одобрить квоту\nсерверов','user',46)
  gate(726,127)
  task('policy',862,151,155,'Задать политику\nоркестрации')
  flow(104,151,127.5,151);flow(258.5,151,293,151)
  flow(327,151,346,151,346,127,378,127);text('Да',342,107,30,18,11)
  flow(310,168,310,182,378,182);text('Нет',319,163,32,18,11)
  flow(526,127,709,127);flow(526,182,627,182,627,218);flow(697,241,726,241,726,144)
  flow(743,127,763,127,763,151,784.5,151);flow(862,177,862,282)
  shape(S.ROUNDED_RECTANGLE,78,282,881,111,1)
  text('Обслуживание игровых серверов',86,283,217,16,11,{bold:true,align:'left'})
  event(101,329,'start')
  task('run',195,329,119,'Запустить по\nполитике',auto,46)
  event(299,329,'msg','Запрос игрока')
  gate(392,329,'Есть место?',-27)
  gate(490,365,'Политика?',-26)
  task('cold',658,345,148,'Холодный запуск',auto,30)
  task('queue',658,377,148,'Поставить в очередь',auto,28)
  event(789,376,'cond','Место свободно',62,0)
  task('address',826,310,134,'Выдать адрес и порт',auto,34)
  event(933,310,'end','Игрок\nподключён',-12,30)
  flow(113,329,135.5,329);flow(254.5,329,287,329);flow(311,329,375,329)
  flow(409,329,426,329,426,310,759,310);text('Да',431,291,32,18,11)
  flow(392,346,392,365,473,365);text('Нет',398,345,33,18,11)
  text('Запуск',535,325,45,19,11);text('Очередь',534,366,48,18,11)
  flow(507,365,537,365,537,345,584,345);flow(490,382,490,386,584,386)
  flow(732,345,799,345,799,327);flow(732,376,777,376);flow(789,364,789,355,850,355,850,327)
  flow(893,310,921,310)
  for(const [id,x,type,label,t] of [
   ['restart',160,'cond','Сбой узла или контейнера','Перезапустить'],
   ['idle',452,'timer','Нет игроков дольше T_idle','Остановить экземпляры'],
   ['stop',748,'msg','Игра снята с публикации','Остановить все экземпляры']
  ]){
   event(x,393,type,'',0,0,type!=='msg')
   text(label,x+15,393,174,16,11,{align:'left'})
   flow(x,405,x,421)
   task(id,x,440,162,t,auto,38)
   flow(x+81,440,x+117,440);event(x+129,440,'end')
  }
  nodes.cold[3]=62
  highlight([[['own'],'Свой узел или квота площадки'],[['policy'],'Запуск по политике'],[['cold'],'Новый экземпляр или очередь'],[['restart'],'Восстановление после сбоя'],[['idle'],'Освобождение ресурсов при простое']])
 }
}
