export const activityWrites=new Map()
export function resumeCourse(d,c){
 const done=d?.progress?.[c.id]||[]
 const next=c.modules.findIndex((_,i)=>!done.includes(i))
 const recent=d?.recent?.course===c.id?d.recent:null
 const valid=Number.isInteger(recent?.module)&&recent.module>=0&&recent.module<c.modules.length
 const complete=next===-1
 const index=complete?(valid?recent.module:c.modules.length-1):valid&&!done.includes(recent.module)?recent.module:next
 return {course:c,index,done,started:!!recent||done.length>0,complete,href:complete?'#course/'+c.id:'#lesson/'+c.id+'/'+index}
}
export function latestLearning(d){
 const courses=d?.courses||[]
 const course=courses.find(c=>c.id===d?.recent?.course)||courses.find(c=>d?.progress?.[c.id]?.length)||courses[0]
 return course?resumeCourse(d,course):null
}
