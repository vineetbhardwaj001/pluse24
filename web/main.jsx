import {createRoot} from 'react-dom/client'
import {Component,useEffect,useState,useRef} from 'react'
import {ArrowRight,Inbox,Mail,MessageCircle} from 'lucide-react'
import {Landing,Logo,Stamp,go} from './brand.jsx'
import {Jobs,Auto,Review,Tracker,Round} from './workspace.jsx'
import './site.css'
import {HubNav,DeveloperHub,hubPages} from './developer.jsx'
import {AccountProfile} from './profile.jsx'
import {resolveRoute} from './routes.js'

async function api(path,data){
 const file=data instanceof Blob
 const controller=new AbortController()
 const timer=setTimeout(()=>controller.abort(),20000)
 let r,value
 try{
  r=await fetch('/api/'+path,{signal:controller.signal,...(data===undefined?{}:{method:'POST',headers:{'x-pulse':'1','Content-Type':file?'application/octet-stream':'application/json'},body:file?data:JSON.stringify(data)})})
  try{value=await r.json()}catch{throw Error('PULSE24 returned an unexpected response.')}
 }catch(error){
  throw handleApiError(error)
 }finally{
  clearTimeout(timer)
 }
 if(!r.ok){
  const detail=Array.isArray(value?.detail)?value.detail[0]?.loc?.at(-1)+' · '+value.detail[0]?.msg:value?.detail
  throw Error(typeof detail==='string'?detail:'The request could not be completed.')
 }
 return value
}
function handleApiError(error){
 if(error?.message==='PULSE24 returned an unexpected response.')return error
 if(error?.name==='AbortError')return Error('Request timed out. Please try again.')
 if(error instanceof TypeError)return Error('Unable to reach PULSE24. Check your connection.')
 return error instanceof Error?error:Error('An unexpected error occurred. Please try again.')
}
function Login({state,run,redirect,page}){
 const register=page==='signup'
 return <div className="signin routeEnter"><div className="row"><Logo/><a href="#landing">Back to landing</a></div>
 <form className="paper" onSubmit={e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.currentTarget));run(async()=>{await api(register?'register':'login',data);await redirect()})}}><div><h1>{register?'Create account.':'Sign in.'}</h1><p>Your daily developer research, courses, tools and career opportunities.</p>
 <label>Email address<input name="email" type="email" required autoComplete="email" maxLength="254"/></label>
 <label>Password<input name="password" type="password" required autoComplete={register?'new-password':'current-password'} minLength="12" maxLength="128" aria-describedby="password-help"/></label>
 <small id="password-help">Use 12-128 characters. No email verification is required.</small>
 <button className="btn black">{register?'Create account':'Sign in'} <ArrowRight/></button>
 <a className="link auth-toggle" href={register?'#login':'#signup'}>{register?'Already have an account? Sign in':'New here? Create an account'}</a>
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
export function Preferences({state,send,threshold=state.user.threshold}){
 const u=state.user
 return <div>{[['email',Mail,'Email'],['whatsapp',MessageCircle,'WhatsApp']].map(([key,Icon,title])=><label className="switch" key={key}><Icon/>{title}<input type="checkbox" role="switch" checked={u.prefs[key]} onChange={e=>send('settings',{...u.prefs,threshold,[key]:e.target.checked})}/></label>)}</div>
}
const pages={jobs:Jobs,auto:Auto,review:Review,applications:Tracker,round:Round,resume:Resume,profile:AccountProfile}
function App(){
 const [rawHash,route]=useState(location.hash.slice(1)),[state,set]=useState(null),[error,warn]=useState(''),[busy,wait]=useState(false)
 const running=useRef(false),version=useRef(0)
 const hash=state?resolveRoute(rawHash,!!state.user):rawHash
 const [page,param]=hash.split('/')
 const refresh=async()=>{let id=++version.current;let data=await api('state');if(id===version.current)set(data)}
 const run=async fn=>{if(running.current)return;running.current=true;wait(true);warn('');try{await fn()}catch(e){warn(e.message)}finally{wait(false);running.current=false}}
 const send=(path,data,next)=>run(async()=>{await api(path,data);await refresh();if(next)go(next)})
 useEffect(()=>{if('scrollRestoration' in history)history.scrollRestoration='manual';const changed=()=>{warn('');route(location.hash.slice(1))}
 addEventListener('hashchange',changed);run(refresh)
 const timer=setInterval(()=>{if(!document.hidden&&!running.current)refresh().catch(()=>warn('Refresh failed. Check your connection.'))},60000)
 return ()=>{removeEventListener('hashchange',changed);clearInterval(timer)}},[])
 useEffect(()=>{
  const onError=()=>warn('An unexpected error occurred. Try again or reload the page.')
  const onRejection=()=>warn('A background request failed. Check your connection and try again.')
  addEventListener('error',onError)
  addEventListener('unhandledrejection',onRejection)
  return ()=>{removeEventListener('error',onError);removeEventListener('unhandledrejection',onRejection)}
 },[])
 useEffect(()=>{if(state){document.title='PULSE24 · '+(page==='landing'||page==='process'?'Discover. Learn. Build. Get hired.':page==='home'?'Your daily pulse':page);document.querySelector('main')?.focus({preventScroll:true});if(page==='process')document.getElementById('process')?.scrollIntoView();else {window.scrollTo({top:0,left:0,behavior:'instant'});requestAnimationFrame(()=>window.scrollTo({top:0,left:0,behavior:'instant'}))}}},[hash,!!state])
 useEffect(()=>{if(state&&rawHash!==hash){history.replaceState(null,'',location.pathname+location.search+'#'+hash);route(hash)}},[state,rawHash,hash])
 const Page=Object.hasOwn(pages,page)?pages[page]:null
 const hub=hubPages.includes(page)
 const signin=page==='login'||page==='signup'
 const props={state,run,send,param,api,refresh,page}
 return <><a className="skip" href="#content" onClick={e=>{e.preventDefault();document.querySelector('main')?.focus()}}>Skip to content</a>
 {error&&<div role="alert">{error} <button onClick={()=>state?warn(''):run(refresh)}>{state?'Dismiss':'Retry'}</button></div>}
 {busy&&<div role="status" className="loading">Working…</div>}
 {!state?<div className="loader" role="status" aria-label="Loading PULSE24"><img src="/assets/loading-rays.webp" alt=""/></div>:<main tabIndex={-1} id="content">
 <AppErrorBoundary key={hash}>{signin?<Login {...props} redirect={async()=>{await refresh();go('home')}}/>:hub?<><HubNav page={page} state={state}/><DeveloperHub key={state.user?.email||'guest'} page={page} param={param} hash={hash} {...props}/></>:Page?<><HubNav page={page} state={state}/><article className={page==="profile"?"profileArticle routeEnter":"routeEnter"}>{state.demo&&<small className="demo">LOCAL DEMO · Sample jobs and assessments · No external submissions</small>}<Page {...props}/></article></>:<Landing state={state}/>}</AppErrorBoundary></main>}</>
}
class AppErrorBoundary extends Component{
 constructor(props){super(props);this.state={failed:false}}
 static getDerivedStateFromError(){return {failed:true}}
 render(){
  if(this.state.failed)return <main className="routeEnter" role="alert"><h1>PULSE24 hit an unexpected error.</h1><p>Refresh the page or try again in a moment.</p><button className="btn" onClick={()=>location.reload()}>Reload PULSE24</button></main>
  return this.props.children
 }
}
createRoot(document.getElementById('root')).render(<AppErrorBoundary><App/></AppErrorBoundary>)
import './mobile.css'

