import {createRoot} from 'react-dom/client'
import {useEffect,useState,useRef} from 'react'
import {Search,FileText,Zap,Layers,CircleChevronRight,Bell,User,ArrowRight,Inbox,Upload,Mail,MessageCircle} from 'lucide-react'
import {Landing,Logo,Stamp,go} from './brand.jsx'
import {Jobs,Auto,Review,Tracker,Round} from './workspace.jsx'
import './site.css'
import {HubNav,DeveloperHub,hubPages} from './developer.jsx'

async function api(path,data){
 const file=data instanceof Blob
 const r=await fetch('/api/'+path,data===undefined?{}:{method:'POST',headers:{'x-pulse':'1','Content-Type':file?'application/octet-stream':'application/json'},body:file?data:JSON.stringify(data)})
 const value=await r.json()
 if(!r.ok) throw Error(Array.isArray(value.detail)?value.detail[0].loc.at(-1)+' · '+value.detail[0].msg:value.detail)
 return value
}
function Login({state,run,redirect}){
 const [mode,setMode]=useState('login')
 return <div className="signin"><div className="row"><Logo/><a href="#jobs">← Back to jobs</a></div>
 <form className="paper" onSubmit={e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.currentTarget));run(async()=>{
 await api(mode==='register'?'register':'login',data)
 await redirect()
 })}}><div><h1>{mode==='register'?'Create account':'Sign in'}</h1><p>Access your applications and Round 1 schedule.</p>
 <label>Email address<input name="email" type="email" required autoComplete="email" maxLength="254"/></label>
 <label>Password<input name="password" type="password" required autoComplete={mode==='register'?'new-password':'current-password'} minLength="12" maxLength="128" aria-describedby="password-help"/></label>
 <small id="password-help">Use 12–128 characters. No email verification is required.</small>
 <button className="btn black">{mode==='register'?'Create account':'Sign in'} <ArrowRight/></button>
 <button type="button" className="link auth-toggle" onClick={()=>setMode(mode==='register'?'login':'register')}>{mode==='register'?'Already have an account? Sign in':'New here? Create an account'}</button>
 {state.demo&&<small>Local demo account. Use synthetic profile data.</small>}</div><Stamp/><div className="stub orange"><div className="barcode"/>24h</div></form></div>
}
const sample={name:'Sample Candidate',stream:'CSE',year:2027,cgpa:8,phone:'+919000000000',skills:['Node.js','React','SQL','DSA','Java','Python','RAG','CSS','DOM','JavaScript'],portfolio:''}
function Resume({state,run,send}){
 const [mode,set]=useState('file'),[draft,edit]=useState(state.user.profile.name?state.user.profile:null)
 const load=(file,ext)=>file&&run(async()=>{if(file.size>10485760)throw Error('10 MB maximum');edit(await api('parse?ext='+encodeURIComponent(ext),file))})
 return <><h1>Your resume.</h1>
 {draft?<form className="editor" onSubmit={e=>{e.preventDefault();let v=Object.fromEntries(new FormData(e.currentTarget));v.skills=v.skills.split(',').map(s=>s.trim()).filter(Boolean);send('profile',v,'jobs')}}>
 <h2>Review your details</h2><p>Account email · {state.user.email}</p>
 <div className="fields">{[['name','Name'],['phone','WhatsApp (+91 followed by 10 digits)'],['stream','B.Tech / B.E. stream'],['year','Year of passing'],['cgpa','CGPA (0–10)'],['portfolio','GitHub / portfolio URL'],['skills','Skills, separated by commas']].map(([key,label])=><label key={key}>{label}<input name={key} defaultValue={key==='skills'?draft.skills.join(', '):draft[key]} required={key!=='portfolio'} type={key==='portfolio'?'url':key==='phone'?'tel':['cgpa','year'].includes(key)?'number':'text'} step={key==='cgpa'?'.01':undefined}/></label>)}</div>
 <div className="actions"><button className="btn">Save and match <ArrowRight/></button><button type="button" className="link" onClick={()=>edit(null)}>Replace resume</button></div>
 </form>:<div className="paper uploader" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();let f=e.dataTransfer.files[0];if(f)load(f,f.name.split('.').pop())}}>
 <div className="barcode"/><div><div className="tabs"><button className={mode==='file'?'selected':''} onClick={()=>set('file')}>Upload file</button><button className={mode==='text'?'selected':''} onClick={()=>set('text')}>Paste text</button></div>
 {mode==='file'?<><Inbox className="bigIcon"/><h2>Drop your resume here.</h2><p>PDF, DOCX, TXT or MD · Up to 10 MB.</p><label className="btn file">Choose file<input type="file" accept=".pdf,.docx,.txt,.md" onChange={e=>{const f=e.target.files[0];if(f)load(f,f.name.split('.').pop());e.target.value=''}}/></label></>:<form onSubmit={e=>{e.preventDefault();load(new Blob([e.target.resume.value]),'txt')}}><textarea name="resume" required aria-label="Resume text" rows="7" placeholder="Paste your resume text"/><button className="btn">Read resume</button></form>}
 {state.demo&&<button className="link" onClick={()=>edit(sample)}>Use sample profile</button>}</div><div className="stub orange"><Stamp/></div></div>}
 <section className="scorebar"><h2>How matching works</h2><div/><div className="row"><small>Skills 80 points</small><small>Eligibility up to 20 points</small></div></section></>
}
function Profile({state,send}){
 const u=state.user
 return <><h1>Profile.</h1><h2>{u.profile.name}</h2><p>{u.email}</p><div className="actions"><a className="btn" href="#resume">Edit resume</a><button className="outline" onClick={()=>send('logout',{},'home')}>Sign out</button></div><h2>Notifications</h2><Preferences {...{state,send}}/><h2>Privacy</h2><p>Delete your profile, saved jobs and application history on this portal. This cannot recall applications already sent to employers.</p><button className="outline" onClick={()=>confirm('Permanently delete your portal data?')&&send('logout',{erase:true},'home')}>Delete my data</button></>
}
export function Preferences({state,send,threshold=state.user.threshold}){
 const u=state.user
 return <div>{[['email',Mail,'Email'],['whatsapp',MessageCircle,'WhatsApp']].map(([key,Icon,title])=><label className="switch" key={key}><Icon/>{title}<input type="checkbox" role="switch" checked={u.prefs[key]} onChange={e=>send('settings',{...u.prefs,threshold,[key]:e.target.checked})}/></label>)}</div>
}
const pages={jobs:Jobs,auto:Auto,review:Review,applications:Tracker,round:Round,resume:Resume,profile:Profile}
const nav=[['jobs','Jobs',Search],['resume','Resume',FileText],['auto','Auto-apply',Zap],['applications','Applications',Layers],['round','Round 1',CircleChevronRight]]
function App(){
 const [hash,route]=useState(location.hash.slice(1)||'home'),[state,set]=useState(null),[error,warn]=useState(''),[busy,wait]=useState(false)
 const running=useRef(false),version=useRef(0)
 const [page,param]=hash.split('/')
 const refresh=async()=>{let id=++version.current;let data=await api('state');if(id===version.current)set(data)}
 const run=async fn=>{if(running.current)return;running.current=true;wait(true);warn('');try{await fn()}catch(e){warn(e.message)}finally{wait(false);running.current=false}}
 const send=(path,data,next)=>run(async()=>{await api(path,data);await refresh();if(next)go(next)})
 useEffect(()=>{if('scrollRestoration' in history)history.scrollRestoration='manual';const changed=()=>{warn('');route(location.hash.slice(1)||'home')}
 addEventListener('hashchange',changed);run(refresh)
 const timer=setInterval(()=>{if(!document.hidden&&!running.current)refresh().catch(()=>warn('Refresh failed. Check your connection.'))},60000)
 return ()=>{removeEventListener('hashchange',changed);clearInterval(timer)}},[])
 useEffect(()=>{if(state){document.title='PULSE24 · '+(page==='home'?'Fresh jobs. 24 hours.':page);document.querySelector('main')?.focus({preventScroll:true});if(page==='process')document.getElementById('process')?.scrollIntoView();else {window.scrollTo({top:0,left:0,behavior:'instant'});requestAnimationFrame(()=>window.scrollTo({top:0,left:0,behavior:'instant'}))}}},[hash,!!state])
 const Page=Object.hasOwn(pages,page)?pages[page]:null
 const hub=hubPages.includes(page)
 const signin=page==='login'||(!state?.user&&Page&&page!=='jobs')
 const props={state,run,send,param,api,refresh}
 return <><a className="skip" href="#content" onClick={e=>{e.preventDefault();document.querySelector('main')?.focus()}}>Skip to content</a>
 {error&&<div role="alert">{error} <button onClick={()=>state?warn(''):run(refresh)}>{state?'Dismiss':'Retry'}</button></div>}
 {busy&&<div role="status" className="loading">Working…</div>}
 {!state?<div className="loader"><Stamp/></div>:<main tabIndex={-1} id="content">
 {signin?<Login key={hash} {...props} redirect={async()=>{await refresh();go(page==='login'?'jobs':hash)}}/>:hub?<><HubNav page={page} state={state}/><DeveloperHub page={page} param={param} hash={hash} {...props}/></>:Page?<><HubNav page={page} state={state}/><article key={hash}>{state.demo&&<small className="demo">LOCAL DEMO · Sample jobs and assessments · No external submissions</small>}<Page {...props}/></article></>:<Landing state={state}/>}</main>}</>
}
createRoot(document.getElementById('root')).render(<App/>)
import './mobile.css'

