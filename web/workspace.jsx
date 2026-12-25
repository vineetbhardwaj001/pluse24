import {useState,useEffect,useRef} from 'react'
import {BadgeCheck,Bookmark,ArrowRight,Search,Mail,MessageCircle,Timer,Layers,FolderOpen,SlidersHorizontal,X,CalendarPlus,Copy} from 'lucide-react'
import {Ticket,Stamp,go} from './brand.jsx'
import {Preferences} from './main.jsx'

const time=seconds=>new Date(seconds*1000).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',dateStyle:'medium',timeStyle:'short'})+' IST'
const clock=n=>[Math.floor(n/3600),Math.floor(n/60)%60,n%60].map(x=>String(x).padStart(2,'0')).join(':')
function useTime(){
 const [now,set]=useState(Math.floor(Date.now()/1000))
 useEffect(()=>{const i=setInterval(()=>set(Math.floor(Date.now()/1000)),1000);return()=>clearInterval(i)},[])
 return now
}
export function Jobs({state,send,param}){
 const u=state.user
 const [q,set]=useState(''),[id,select]=useState(''),[f,filter]=useState({track:state.tracks[param]}),[sheet,show]=useState(false)
 const filterTrigger=useRef(null)
 const now=useTime()
 const update=(k,v)=>filter({...f,[k]:v})
 const jobs=state.jobs.filter(j=>now-j.posted<(f.hours||24)*3600 && [j.company,j.title,j.location,...j.skills].join(' ').toLowerCase().includes(q.toLowerCase()) && ['track','mode','source'].every(k=>!f[k]||j[k]===f[k]) && (!f.saved||u?.saved.includes(j.id)))
 const j=jobs.find(x=>x.id===id)||jobs[0]
 const clear=()=>{set('');filter({});show(false)}
 const filters=<><div className="row"><strong>Filters</strong><button className="link" onClick={clear}>Reset</button></div><p>Posted within</p><div className="hours">{[2,6,12,24].map(h=><button key={h} aria-pressed={h===(f.hours||24)} onClick={()=>update('hours',h)}>{h}h</button>)}</div>
 {[['source','Source',[...new Set(state.jobs.map(x=>x.source))]],['track','Track',state.tracks],['mode','Work mode',['Remote','Hybrid','On-site']]].map(([key,label,opts])=><label key={key}>{label}<select value={f[key]||''} onChange={e=>update(key,e.target.value)}><option value="">All {label.toLowerCase()}s</option>{opts.map(o=><option key={o}>{o}</option>)}</select></label>)}
 <label className="switch">Saved only<input type="checkbox" checked={!!f.saved} onChange={e=>u?update('saved',e.target.checked):go('login')}/></label></>
 const applied=u?.apps.find(a=>a.id===j?.id)
 return <><div className="row search"><h1>Verified jobs <BadgeCheck/></h1><input type="search" placeholder="Search by role, company or skill" aria-label="Search jobs" value={q} onChange={e=>set(e.target.value)}/></div>
 {!state.configured&&<p>Connect an approved job feed in .env to load jobs.</p>}{state.errors.length>0&&<p role="alert">Feed unavailable: {state.errors.join(', ')}</p>}
 <button className="outline mobile" onClick={e=>{filterTrigger.current=e.currentTarget;show(true)}}><SlidersHorizontal/> Filters</button>
 {sheet&&<Sheet close={()=>show(false)} returnFocus={filterTrigger.current}>{filters}<button className="btn" onClick={()=>show(false)}>Apply filters →</button></Sheet>}
 <div className="split"><aside><div className="desktop">{filters}</div>
 {jobs.map(x=><button className="listing" key={x.id} aria-pressed={x===j} onClick={()=>{select(x.id);if(innerWidth<=760)document.getElementById('detail')?.scrollIntoView()}}>
 <small>{x.company}{state.demo?'':' · '+x.source}</small><strong>{x.title}</strong>{x.location} · {x.mode} · {x.salary}<p>{x.skills.slice(0,4).join(' / ')}</p><div className="row"><small>{clock(Math.max(0,Math.floor(86400+x.posted-now)))} left</small>{u?.profile.name&&<b>{x.match}% Match</b>}</div></button>)}
 {!j&&<p>No jobs match these filters.</p>}</aside>
 {j?<section id="detail"><div className="row"><strong>{j.company}</strong><button aria-label="Bookmark" aria-pressed={!!u?.saved.includes(j.id)} onClick={()=>u?send('settings',{bookmark:j.id}):go('login')}><Bookmark fill={u?.saved.includes(j.id)?'currentColor':'none'}/></button></div>
 <h2>{j.title}</h2><p>{j.mode} · {j.location} · {j.salary}</p><p>{j.description}</p>
 <h3>Eligibility</h3><p>{j.streams.join(', ')||'Check employer requirements'} · Minimum CGPA: {j.min??'Unspecified'}</p>
 <h3>Skills {u?.profile.name?'· '+j.match+'% Match':''}</h3>
 {j.skills.map(s=>{const yes=u?.profile.skills?.some(k=>k.toLowerCase()===s.toLowerCase());return <span key={s} className={'tag '+(yes?'yes':'')}>{u?.profile.name?(yes?'✓ ':'Missing · '):''}{s}</span>})}
 <h3>Round 1 syllabus</h3><p>{state.stacks[state.tracks.indexOf(j.track)]}</p>
 <div className="actions">{applied?<a className="btn" href={'#round/'+applied.token}>View assessment →</a>:state.demo||j.partner?<a className="btn" href={!u||u.profile.name?'#review/'+j.id:'#resume'}>{u&&!u.profile.name?'Upload resume':'Apply Now'} <ArrowRight/></a>:null}
 {j.urls.map(url=><a className="link" key={url} href={url} target="_blank" rel="noreferrer">Apply at {new URL(url).hostname} ↗</a>)}</div></section>:<section className="empty"><Ticket small/><h2>Try a wider time window</h2><p>Every job leaves the feed 24 hours after posting.</p><button className="btn" onClick={clear}>Show last 24 hours</button></section>}</div></>
}
function Sheet({children,close,returnFocus}){
 const ref=useRef()
 useEffect(()=>{
  const dialog=ref.current
  dialog?.showModal()
  return ()=>{if(dialog?.open)dialog.close();returnFocus?.focus()}
 },[returnFocus])
 return <dialog ref={ref} aria-label="Job filters" onCancel={event=>{event.preventDefault();close()}}><button className="close" aria-label="Close filters" onClick={close}><X/></button>{children}</dialog>
}
export function Auto({state,send}){
 const u=state.user,[v,set]=useState(u.threshold)
 const save=()=>send('settings',{threshold:v,...u.prefs},u.profile.name?'review':'resume')
 return <><h1>Auto-apply.</h1><p className="lead">Review matching roles before you submit.</p>
 <div className="paper orange ruler"><label>Minimum match<input type="range" min="40" max="90" value={v} onChange={e=>set(+e.target.value)}/><div className="row"><span>40%</span><span>90%</span></div></label>
 <output>{v}%</output><div className="stub"><Stamp/><div className="barcode"/></div></div>
 <h2>Test schedule notifications.</h2><Preferences {...{state,send,threshold:v}}/>
 <div className="actions"><button className="btn black" onClick={save}>{u.profile.name?'Review matching jobs':'Upload resume'} <ArrowRight/></button><span>Nothing is sent until you confirm.</span></div></>
}
export function Review({state,send,param}){
 const u=state.user
 const jobs=state.jobs.filter(j=>(param?j.id===param:j.match>=u.threshold)&&(state.demo||j.partner)&&!u.apps.some(x=>x.id===j.id))
 const [ids,set]=useState(()=>jobs.slice(0,20).map(j=>j.id))
 const [consent,agree]=useState(false)
 return <><h1>Review jobs.</h1>{!param&&<p>Minimum match · {u.threshold}% · <a className="link" href="#auto">Adjust</a></p>}
 {!u.profile.name?<a className="btn" href="#resume">Upload resume →</a>:!jobs.length?<><p>No new eligible jobs in this selection.</p><a className="btn" href="#jobs">Browse jobs →</a></>:<>
 {jobs.map(j=><label key={j.id} className="switch"><input type="checkbox" checked={ids.includes(j.id)} onChange={e=>set(e.target.checked?[...ids,j.id]:ids.filter(x=>x!==j.id))}/>{j.title} · {j.company} · {j.match}%</label>)}
 <label className="switch"><input type="checkbox" checked={consent} onChange={e=>agree(e.target.checked)}/>{state.demo?'Confirm local practice applications only.':'I authorize sending my profile and contact details to the selected employers and receiving selected updates.'}</label>
 <button className="btn" disabled={!consent||!ids.length||ids.length>20} onClick={()=>send('apply',{ids,consent,bulk:!param},'applications')}>Confirm {ids.length} application(s) →</button></>}</>
}
function calendar(a){
 const stamp=t=>new Date(t*1000).toISOString().replace(/[-:]/g,'').split('.')[0]+'Z'
 const rows=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//PULSE24//EN','BEGIN:VEVENT','UID:'+a.token+'@pulse24','DTSTAMP:'+stamp(Date.now()/1000),'DTSTART:'+stamp(a.slot),'DTEND:'+stamp(a.slot+1800),'SUMMARY:PULSE24 Round 1 '+a.token,'URL:'+location.origin+'/#round/'+a.token,'END:VEVENT','END:VCALENDAR']
 return 'data:text/calendar;charset=utf-8,'+encodeURIComponent(rows.join('\r\n'))
}
export function Tracker({state}){
 const u=state.user
 return <><h1>Applications</h1><div className="table"><div className="desktop"><div className="record">{['Role','Company','Match','Status','Test time (IST)','Tracking token'].map(t=><small key={t}>{t}</small>)}</div></div>
 {!u.apps.length?<div className="empty"><FolderOpen className="bigIcon"/><h2>No applications yet</h2><p>Your match scores and test times will appear here.</p><a className="btn" href="#jobs">Browse jobs →</a></div>:u.apps.map(a=><details key={a.token}><summary className="record"><b>{a.title}</b><span>{a.company}</span><span>{a.match}%</span><strong>{a.status}</strong><span>{['Pending','Not accepted','Check with employer'].includes(a.status)?'Unconfirmed':time(a.slot)}</span><small>{a.token} ↓</small></summary>
 <div className="actions"><a className="btn black" href={'#round/'+a.token}>Round 1 →</a>{!['Pending','Not accepted','Check with employer'].includes(a.status)&&<a download={a.token+'.ics'} href={calendar(a)}><CalendarPlus/> Calendar</a>}<a href={'mailto:'+encodeURIComponent(u.email)+'?body='+encodeURIComponent(a.note)}><Mail/> Email draft</a><a target="_blank" rel="noreferrer" href={'https://wa.me/'+u.profile.phone.slice(1)+'?text='+encodeURIComponent(a.note)}><MessageCircle/> WhatsApp draft</a><button onClick={async e=>{let b=e.currentTarget;try{await navigator.clipboard.writeText(a.note);b.textContent='Copied'}catch{prompt('Copy update',a.note)}}}><Copy/> Copy</button></div></details>)}</div>
 {Object.entries(u.delivery||{}).map(([k,v])=><p key={k}>{k} · {v}</p>)}<div className="row"><strong>Notification settings</strong><a className="link" href="#profile">Manage →</a></div></>
}
export function Round({state,param,api,run,refresh}){
 const apps=state.user.apps,a=apps.find(x=>x.token===param)||apps[0]
 const [test,set]=useState(),[answers,answer]=useState([]),now=useTime()
 const request=submit=>run(async()=>{let r=await api('test',{token:a.token,...(submit?{answers}:{})});if(r.done){set(null);await refresh()}else set({...r,end:Math.floor(Date.now()/1000)+r.seconds})})
 useEffect(()=>{if(test&&now>=test.end)request(true)},[test,now])
 if(test)return <><div className="row sticky"><strong>{a.track} · Round 1</strong><b>{clock(Math.max(0,test.end-now))}</b></div>
 {test.questions.map((q,i)=><fieldset key={i}><legend>{i+1}. {q.question}</legend>{q.options.map((option,k)=><label key={k}><input type="radio" name={'q'+i} checked={answers[i]===k} onChange={()=>{let arr=answers.slice();arr[i]=k;answer(arr)}}/>{option}</label>)}</fieldset>)}<button className="btn" onClick={()=>request(true)}>Submit assessment →</button></>
 const track=a?.track||state.tracks[0],index=state.tracks.indexOf(track)
 return <>{apps.length>0&&<select aria-label="Application" value={a.token} onChange={e=>go('round/'+e.target.value)}>{apps.map(x=><option key={x.token} value={x.token}>{x.title} · {x.company} · {x.token}</option>)}</select>}
 <div className="exam"><h2>Technical assessment overview</h2><div className="paper orange"><div>ROUND 1<h2><Timer/> 30 minutes</h2>{track}</div><div className="stub"><Stamp/></div></div></div>
 <div className="columns"><div><h2><Layers/> Syllabus</h2>{(index?state.stacks[index].split(','):['Node.js event loop','Asynchronous handling','React reconciliation','SQL relational design','REST and gRPC']).map((s,i)=><p key={s}>0{i+1}　 |　 {s}</p>)}</div>
 <div><h2>How scoring works</h2><p>ATS match　40%</p><p>Test score　60%</p><p className="verified">Pass mark: 65% composite</p>
 {!a?<a className="btn" href="#jobs">Browse jobs →</a>:<><b>{a.status} · {time(a.slot)}</b>{a.score!=null&&<p>Composite {a.score}% · Test {a.test}% · Match {a.match}%<br/>{a.missed.length?'Revise: '+a.missed.join(', '):'All questions correct.'}</p>}
 {a.status==='Review'&&<p>Retry after {time(a.retry)}</p>}
 {(['Scheduled','In progress'].includes(a.status)||a.status==='Review'&&now>=a.retry)&&<button className="btn black" onClick={()=>request(false)}>{a.status==='In progress'?'Resume':'Start'} assessment →</button>}</>}</div></div></>
}

