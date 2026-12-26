const fs=require('fs'), d=require('docx')
const {course,topic,matrix}=require('./shared'),sz=require('./sizes.json')
const {Document,Paragraph,TextRun,Table,TableRow,TableCell,PageNumber,Header,ImageRun,Packer,SimpleField,Bookmark,WidthType,AlignmentType:A}=d
const mm=x=>Math.round(x*1440/25.4), tw=x=>({size:x,type:WidthType.DXA})
const C=A.CENTER,J=A.JUSTIFIED,L=A.LEFT,R=A.RIGHT
const r=(text,size=12,bold=false)=>new TextRun({text,size:size*2,bold,font:'Times New Roman',lang:{value:'ru-RU'}})
const tabRun=()=>new TextRun({font:'Times New Roman',size:24,children:[new d.Tab()]})
const underlined=(text,bold=false)=>new TextRun({text,bold,size:24,font:'Times New Roman',underline:{type:d.UnderlineType.SINGLE}})
const dateParts=(day='    ',month='                    ')=>[r('«'),underlined(' '+day+' '),r('» '),underlined('   '+month+'   '),r(' 2026 г.')]
const emphasis=(text,size=12,bold=true)=>new TextRun({text,font:'Times New Roman',size:2*size,bold,italics:true})
let pendingPage=false
function par(t='',o={}){
 const breakHere=pendingPage||!!o.pg
 pendingPage=false
 return new Paragraph({alignment:o.a||L,spacing:{before:(o.b||0)*20,after:(o.s||0)*20,line:o.l||240},indent:{...(o.hang?{hanging:mm(o.hang)}:{firstLine:mm(o.i||0)}),left:mm(o.left||0),right:mm(o.right||0)},keepNext:o.keep||false,keepLines:!!o.h||!!o.whole,widowControl:true,pageBreakBefore:breakHere,heading:o.h,outlineLevel:o.h?Number(o.h.slice(-1))-1:undefined,tabStops:o.tabs,children:typeof t==='string'?[r(t,o.z||12,!!o.bold)]:t})
}
const ct=(t,z=12,bold=false,b=0,s=0)=>par(t,{a:C,z,bold,b,s})
const none={style:d.BorderStyle.NONE,size:0,color:'FFFFFF'},line={style:d.BorderStyle.SINGLE,size:4,color:'000000'}
function grid(rows,weights,plain=false,size=11,wide=175,pad=65) {
 const calendar=!plain&&size===12
 let width=plain?9922:calendar?9639:mm(wide)
 const col=plain||calendar?weights.slice():weights.map(w=>Math.floor(width*w/weights.reduce((a,b)=>a+b)))
 if(!plain&&!calendar) col[col.length-1]+=width-col.reduce((a,b)=>a+b)
 let v=plain?none:line
 return new Table({alignment:C,width:tw(width),columnWidths:col,layout:d.TableLayoutType.FIXED,borders:{top:v,bottom:v,left:v,right:v,insideHorizontal:v,insideVertical:v},margins:{top:plain?0:pad,bottom:plain?0:pad,left:108,right:108},rows:rows.map((row,i)=>new TableRow({tableHeader:i===0&&!plain,cantSplit:true,children:row.map((cell,j)=>new TableCell({width:tw(col[j]),verticalAlign:rows===matrix&&j?d.VerticalAlign.CENTER:d.VerticalAlign.TOP,children:Array.isArray(cell)?cell:[par(cell,{keep:!plain&&size===11&&i<rows.length-1,z:size,bold:i===0&&!plain&&!calendar,l:calendar?360:240,a:!i||(rows===matrix&&j)?C:calendar?[C,L,J,R][j]:L})]}))}))})
}
function image(key,w,h) {
 let [x,y]=sz[key],scale=Math.min(w/x,h/y)*96/25.4
 return new ImageRun({data:fs.readFileSync('img/'+key+'.png'),type:'png',transformation:key==='agtu'?{width:1188000/9525,height:1160752/9525}:{width:Math.round(x*scale),height:Math.round(y*scale)},altText:{name:key,title:key,description:key}})
}
const front=[]
const agency=t=>ct([emphasis(t,13)])
front.push(grid([[[par([image('agtu',33,33)],{a:J,l:360})],[
 agency('Федеральное агентство по рыболовству'),
 agency('Федеральное государственное бюджетное образовательное'),agency('учреждение высшего образования'),
 agency('«Астраханский государственный технический университет»'),
 ct('Система менеджмента качества в области образования, воспитания, науки и инноваций сертифицирована',6,true),
 ct('ООО «ДКС РУС» по международному стандарту ISO 9001:2015',6,true)]]],[2268,7654],true))
const pair=(a,b,widths=[5102,4819])=>grid([[a,b]],widths,true)
const lines=(s,a=L)=>s.split('|').map(t=>par(t,{a,l:360}))
front.push(par('Институт информационных технологий и коммуникаций',{b:40}),par([r('Направление подготовки '),underlined('09.03.04 Программная инженерия')]),par([r('Профиль '),underlined('«Разработка программно-информационных систем»')]),par('Кафедра «Автоматизированные системы обработки информации и управления»'),
ct('КУРСОВОЙ ПРОЕКТ',20,true,50,0),ct(topic,16,true,0,0),ct('по дисциплине «'+course+'»',12,false,0,18),
pair(lines('Допущен к защите|«____» ______________ 2026 г.|Руководитель|__________________________|Оценка, полученная на защите|«________________________»|Дата защиты ______________'),lines('Проект выполнен|обучающимся группы ДИПРБ-41|Наследсковым М. В.|____________________________|Руководитель|доц., к.т.н. Морозов А. В.'),[5669,4252]),
par('Члены комиссии',{b:24,l:360}),...lines('___________________ Морозов А. В.|___________________ ___________________'),ct('Астрахань – 2026',14,true,70))
const approval=()=>[par('УТВЕРЖДАЮ',{bold:true,l:360}),...lines('Заведующий кафедрой|к.т.н., доцент|В. Ю. Кузнецова ______________|«____» ______________ 2026 г.')]
front.push(par('ФЕДЕРАЛЬНОЕ АГЕНТСТВО РОССИЙСКОЙ ФЕДЕРАЦИИ ПО РЫБОЛОВСТВУ',{pg:true,a:C,bold:true,z:12,l:360}),par('АСТРАХАНСКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ',{a:C,bold:true,l:360,s:12}),pair(approval(),lines('Кафедра|«Автоматизированные системы|обработки информации и управления»')),
par('ЗАДАНИЕ',{a:C,bold:true,l:360}),par('на выполнение курсового проекта',{a:C,bold:true,l:360}))
function label(a,b){return par([r(a),tabRun(),emphasis(b)],{a:J,l:360,tabs:[{type:d.TabStopType.LEFT,position:mm(26)}]})}
front.push(label('Обучающийся','Наследсков Михаил Викторович'),label('Группа','ДИПРБ-41'),label('Дисциплина',course),label('Тема',topic),par([r('Дата получения задания '),...dateParts('02','сентября')],{l:360}),par([r('Срок представления обучающимся КП на кафедру '),...dateParts('26','декабря')],{l:360}),
par([r('Руководитель '),emphasis('доц., к.т.н.'),r(' ______________ '),emphasis('Морозов А. В.'),r('     '),...dateParts()],{l:360}),
hint('должность, степень, звание, подпись                           ФИО',23),
par([r('Обучающийся _____________________ '),emphasis('Наследсков М. В.'),r('   '),...dateParts()],{l:360,b:6}),
hint('подпись                             ФИО',48),
par('Задание',{i:12.5,bold:true,b:6,l:360}),par('Разработать технический проект системы управления публикацией и сопровождением веб-игр на платформе Welwise Games. Предусмотреть проверку конкретной версии игры и выделение серверных ресурсов для сетевых сеансов.',{i:12.5,a:J,l:360}),par('Задачи',{bold:true,i:12.5,l:360}))
function hint(t,left){return par([new TextRun({text:t,font:'Times New Roman',size:16,italics:true})],{left})}
const tasks=['Исследовать порядок выпуска игр и распределение обязанностей на площадке.','Описать ИТ-ландшафт, определить класс системы и сравнить аналоги.','Построить модели текущих и целевых процессов публикации и сопровождения игр.','Сформулировать требования, сценарии использования и бизнес-правила.','Спроектировать архитектуру, модель данных, программные и пользовательские интерфейсы.','Составить техническое задание и проверить соответствие моделей требованиям.']
tasks.forEach((s,i)=>front.push(par([r((i+1)+'.'),tabRun(),r(s),...(i===tasks.length-1?[new d.PageBreak()]:[])],{a:J,left:10,hang:6,l:360,tabs:[{type:d.TabStopType.LEFT,position:mm(10)}]})))
const milestone=t=>par([emphasis(t)],{l:360})
front.push(pair(approval(),lines('К заданию на курсовой проект|по дисциплине|«'+course.replace(' программных','|программных')+'»',C)),ct('КАЛЕНДАРНЫЙ ГРАФИК',12,true,18),ct('выполнения курсового проекта',12,false,0,6),
grid([['№ п/п','Разделы, темы и их содержание, графический материал','Дата сдачи','Объём, %'],['1','Утверждение темы курсового проекта','02.09.2026','10'],['2',lines('Изучение предметной области.|Описание технологии обработки информации.|Обзор аналогов.|Определение цели и задач.|Разработка диаграмм вариантов использования.'),'25.09.2026','30'],['3','Инфологическое проектирование базы данных','16.10.2026','50'],['4',[...lines('Оформление пояснительной записки и презентации.'),milestone('Передача записки на проверку.')],[par([r('24.11.2026–'),new TextRun({break:1,text:'27.11.2026',size:24,font:'Times New Roman'})],{a:J,l:360})],'75'],['5',[milestone('Предзащита курсового проекта')],'20.12.2026','90'],['6',[milestone('Защита курсового проекта по графику')],'26.12.2026','100']],[624,6236,1644,1134],false,12,170,0),
par([r('С графиком ознакомлен '),...dateParts()],{b:18,l:360}),
par([underlined('Наследсков М. В.',true),r(' _____________________, обучающийся группы ДИПРБ-41')],{b:12}),
hint('(фамилия, инициалы, подпись)',10),
par('График курсового проектирования выполнен',{a:C,bold:true,b:18,l:360}),
par('без отклонений / с незначительными отклонениями / со значительными отклонениями',{a:C,l:360}),
par([emphasis('(нужное подчеркнуть)',12,false)],{a:C,l:360}),
par([r('Руководитель курсового проекта  __________________   доц., к.т.н. '),r('Морозов А. В.',12,true)],{b:18}))
const main=[],processes=[],cover=[],terms=[],appendices=[],toc=[]
let arr=main
const previous=fs.existsSync('contents.json')?JSON.parse(fs.readFileSync('contents.json','utf8')):[]
let first=true,fig=0,tab=0
function next(t,level=3,shown){
 arr.push(heading(t,level,!first&&level===1,shown))
 first=false
}
function heading(t,level,pg,shown){
 const id=t==='ПРИЛОЖЕНИЕ 4'?'technical_assignment':'h'+toc.length
 const appendix=t.startsWith('ПРИЛОЖЕНИЕ')
 const label=shown||({'1 ТЕХНИЧЕСКИЙ ПРОЕКТ':'1 Технический проект',ВВЕДЕНИЕ:'Введение',ЗАКЛЮЧЕНИЕ:'Заключение','СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ':'Список использованных источников'}[t]||t)
 toc.push({id,t:label,page:previous.find(e=>e.t===label)?.page||10,level})
 return par([new Bookmark({id,children:[r(t,12,true)]})],{h:d.HeadingLevel['HEADING_'+level],a:appendix?R:level===1?C:L,pg,i:[0,0,5,7.5,10][level],b:[0,0,12,6,6][level],s:appendix?0:[0,18,12,6,6][level],l:appendix?360:240,keep:true})
}
const sub=(t,level=3)=>arr.push(heading(t,level,false))
// Cross-references retain the body font and point to the picture itself.
const anchor=(n,kind='figure')=>kind+'_'+n.replace('П','a').replace('.','_')
function linkedRuns(text) {
 // Номера таблиц и рисунков могут совпадать в рамках одного приложения.
 const result=[]
 let kind='figure'
 const normalized=text.replace(/((?:[Тт]аблиц[еуы]|[Рр]исун(?:ке|ок|ках)|[Пп]риложени[яеи])) (?=П?\d)/g,'$1\u00a0')
 for(const part of normalized.split(/(П\d+\.\d+)/).filter(Boolean)){
  if(/^П\d+\.\d+$/.test(part)){
   result.push(new d.InternalHyperlink({anchor:anchor(part,kind),children:[r(part)]}))
  }else{
   for(const hit of part.matchAll(/таблиц[а-я]*|рисун[а-я]*/gi))kind=/^таблиц/i.test(hit[0])?'table':'figure'
   for(const token of part.split(/(приложение\s4\b)/i).filter(Boolean)){
    result.push(/^приложение\s4$/i.test(token)?new d.InternalHyperlink({anchor:'technical_assignment',children:[r(token)]}):r(token))
   }
  }
 }
 return result
}
const p=(...texts)=>texts.forEach(t=>arr.push(par(linkedRuns(t),{b:arr.at(-1) instanceof Table?6:0,a:J,i:12.5,l:360,keep:/^ПИ-/.test(t),whole:/^(ПИ-|Критерии приёмки)/.test(t)})))
const lead=t=>arr.push(par(t,{b:arr.at(-1) instanceof Table?6:0,i:12.5,l:360,a:J,keep:true}))
function table(c,ws,rows){
 arr.push(par('Таблица 1.'+(++tab)+' – '+c,{z:12,bold:true,keep:true,b:6,s:6,l:360}),grid(rows,ws,false,11,175,0))
}
function pic(key,c,h=135,w=174,n='1.'+(++fig)){
 arr.push(par([new Bookmark({id:anchor(n),children:[image(key,w,h)]})],{a:C,keep:true,l:240,b:6}),par('Рисунок '+n+' – '+c,{a:C,z:10,l:360,b:6,s:6}))
}
// Читается при повороте книжного листа по часовой стрелке.
function widePic(key,c,n,height){

 const bytes=require('child_process').execFileSync('magick',['img/'+key+'.png','-rotate','-90','png:-'],{maxBuffer:10*1024*1024})
 const [w,h]=sz[key]
 const scale=Math.min((height-6)/w,172/h)*96/25.4
 const diagram=new ImageRun({data:bytes,type:'png',
  transformation:{width:Math.round(h*scale),height:Math.round(w*scale)},
  altText:{name:key,title:c,description:c}})
 arr.push(par([new Bookmark({id:anchor(n),children:[diagram]})],{a:C,keep:true,l:240,b:6}),par('Рисунок '+n+' – '+c,{a:C,z:10,l:360,b:6,s:6}))
}
const br=()=>{pendingPage=true}
function appendixTable(num,title,ws,rows){
 arr.push(par([new Bookmark({id:anchor(num,'table'),children:[r('Таблица '+num+' – '+title,12,true)]})],{keep:true,b:6,s:6,l:360}),grid(rows,ws,false,11,175,0))
}
// Allow long URLs to wrap while preserving the original hyperlink target.
function source(text){
 const parts=text.split(/(https?:\/\/[^\s]+)/)
 arr.push(par(parts.filter(Boolean).map(part=>{
  if(!part.startsWith('http')) return r(part)
  const display=part.replace(/([/.-])(?=[a-zA-Z0-9])/g,'$1\u200b')
  return new d.ExternalHyperlink({link:part,children:[new TextRun({text:display,font:'Times New Roman',size:24,color:'000000',bold:false})]})
 }),{a:J,i:12.5,l:360,whole:true}))
}
const role=t=>arr.push(par([emphasis(t,12,false)],{a:J,i:12.5,l:360,keep:true}))
const content=require('./content')
content({r,role,next,sub,p,pic,lead,table,par,ct,arr,matrix,app,cont,widePic,appendixTable,source})
// Пустая строка сохраняет размер номера страницы при экспорте последнего раздела в Writer.
appendices.push(par('\u00a0',{z:10}))
const tocStart=front.length;front.push(par('СОДЕРЖАНИЕ',{a:C,z:12,bold:true,s:12,l:360}))
for (const {id,t,level,page} of toc)front.push(par([new d.InternalHyperlink({anchor:id,children:[r(t,12)]}),tabRun(),new SimpleField('PAGEREF '+id+' \\h',String(page))],{left:(level-1)*5,right:10,l:360,tabs:[{type:d.TabStopType.RIGHT,position:mm(175),leader:d.LeaderType.DOT}]}))
function section(children,show=true,mode=''){
const size={width:mm(210),height:mm(297),orientation:'portrait'}
const headerText={font:'Times New Roman',size:20,italics:true}
const lines=[
 new Paragraph({style:'CoursePageNumber',alignment:C,tabStops:[{type:d.TabStopType.CENTER,position:4680},{type:d.TabStopType.RIGHT,position:9360}],indent:{firstLine:0},spacing:{before:0,after:0,line:240},
   children:[new TextRun({font:'Times New Roman',size:22,children:[PageNumber.CURRENT]})]}),
 new Paragraph({alignment:L,indent:{firstLine:0},spacing:{before:0,after:0,line:240},
   border:{bottom:{style:d.BorderStyle.SINGLE,size:6,space:1,color:'000000'}},
   tabStops:[{type:d.TabStopType.LEFT,position:mm(36)},{type:d.TabStopType.CENTER,position:mm(102)},{type:d.TabStopType.RIGHT,position:mm(175)}],
   children:['Кафедра АСОИУ','09.03.04',course,'КП-20232331'].flatMap((text,i)=>[...(i?[new TextRun({...headerText,children:[new d.Tab()]})]:[]),new TextRun({...headerText,text})])})
]
const header=new Header({children:mode?lines.slice(0,1):lines})
return {properties:{page:{size,margin:{left:mm(20),right:mm(15),top:mode==='cover'?720:mm(mode?20:25),bottom:mm(20),header:mm(mode==='cover'?6:12.5),footer:720}}},headers:show?{default:header}:undefined,children}
}
const doc=new Document({creator:'М. В. Наследсков',title:topic,subject:course,styles:{paragraphStyles:[{id:'CoursePageNumber',name:'Номер страницы КП',basedOn:'Normal',run:{size:22,font:'Times New Roman'}}],default:{document:{paragraph:{alignment:J,indent:{firstLine:mm(12.5)},spacing:{before:0,after:0,line:360}},run:{font:'Times New Roman',size:24,color:'000000',lang:{value:'ru-RU'}}},...Object.fromEntries([1,2,3,4].map(x=>['heading'+x,{run:{color:'000000',font:'Times New Roman',size:24,bold:true},paragraph:{alignment:x===1?C:L,indent:{firstLine:mm([0,0,5,7.5,10][x])},spacing:{line:240,before:x===1?0:x===2?240:120,after:x===1?360:x===2?240:120}}}]))}},sections:[section(front.slice(0,tocStart),false),section(front.slice(tocStart),false),section(main),section(processes),section(cover,true,'cover'),section(terms,true,'terms'),section(appendices)]})
fs.writeFileSync('contents.json',JSON.stringify(toc,null,2))
Packer.toBuffer(doc).then(x=>fs.writeFileSync('note.docx',x))
console.log({tab,fig,contents:toc.length})

function app(i,title){
 if(i===4){
  cover.push(heading('ПРИЛОЖЕНИЕ 4',1,false,'Приложение 4. '+title),par('TZ_COVER'))
  terms.push(par('TZ_BODY'))
  return
 }
 if(i===1||i===5){
  arr=i===1?processes:appendices
  first=true
 }
 next('ПРИЛОЖЕНИЕ '+i,1,'Приложение '+i+'. '+title);arr.push(par(title,{a:C,bold:true,l:360,s:12,keep:true}))}
function cont(){br()}
