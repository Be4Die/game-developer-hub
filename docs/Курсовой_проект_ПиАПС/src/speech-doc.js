const fs=require('fs')
const {Document,Packer,Paragraph,TextRun,Footer,PageNumber,TabStopType,AlignmentType}=require('docx')
const speech=require('./speech')
const blue='1C4E78',red='AE3125',gray='465B6C'
const body=[],run=(text,size=27,color='18222A',bold=false)=>new TextRun({text,size,color,bold})
const para=(children,options={})=>body.push(new Paragraph({children,spacing:{after:54,line:320},...options}))
const tab=[{type:TabStopType.RIGHT,position:9860}]
const mm=n=>Math.round(n*1440/25.4)
const stamp=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')
const words=speech.reduce((a,s)=>a+s.words,0),clicks=speech.reduce((a,s)=>a+s.cues.length-1,0)
const pace=115,seconds=words*60/pace+clicks*.6
console.log({words,clicks,time:stamp(seconds)})
let time=0
speech.forEach(({title,cues,words},i)=>{
 const page=[0,5,10,18].indexOf(i)
 if(page>=0){
  para([run('ЗАЩИТА КУРСОВОГО ПРОЕКТА',21,blue,true),run('\t'+['Проблема','Проектное решение','Устройство системы','Сценарий выпуска и итоги'][page],21,gray)],{tabStops:tab,pageBreakBefore:i>0,spacing:{after:95}})
  if(!i)para([run('Ориентир '+stamp(seconds)+' при '+pace+' словах в минуту.  ',22,gray),run('Красная пометка',22,red,true),run(' — нажать стрелку вправо один раз. Подсказки и заголовки не читать.',22,gray)],{spacing:{after:40,line:270}})
 }
 para([run(String(i+1).padStart(2,'0')+'    '+title,28,blue,true),run('\t'+stamp(time),23,gray,true)],{tabStops:tab,keepNext:true,spacing:{before:70,after:35,line:290}})
 for(const cue of cues){
  const next=cue.startsWith('[вперед] →')
  const runs=cue.startsWith('[вперед]')?[run('[вперед]',23,red,true),run(cue.slice(8),next?23:27,next?gray:'18222A',next)]:[run(cue)]
  para(runs,{keepLines:true,spacing:{line:next?240:275,after:next?20:30}})
 }
 time+=words*60/pace+(cues.length-1)*.6
})
const doc=new Document({creator:'М. В. Наследсков',title:'Речь для защиты курсового проекта',styles:{default:{document:{run:{font:'Times New Roman',size:27}}}},sections:[{
 properties:{page:{size:{width:mm(210),height:mm(297)},margin:{left:mm(18),right:mm(18),top:mm(13),bottom:mm(15),footer:mm(7)}}},
 footers:{default:new Footer({children:[new Paragraph({alignment:AlignmentType.RIGHT,children:[run('М. В. Наследсков     /     ДИПРБ-41      •      ',20,gray),new TextRun({children:[PageNumber.CURRENT],size:20,color:gray})]})]})},children:body
}]})
Packer.toBuffer(doc).then(data=>fs.writeFileSync('speech.docx',data))
