import {useState} from 'react'
import {ArrowRight,ArrowUpRight,ArrowUp,BadgeCheck,Layers,BrainCircuit,CodeXml,Cpu,PanelsTopLeft,FileUser,ListChecks,Laptop,Timer,CalendarDays,Mail,MessageCircle,Menu,Pause,Play,Radio,BookOpen} from 'lucide-react'
export const go=page=>location.hash=page
export const Logo=()=> <a className="logo" href="#home" aria-label="Pulse24 home"><i className="burst"/>PULSE24</a>
export const Stamp=()=> <b className="stamp">24h</b>
export function Ticket({small=false}){
 return <div className={'ticketWrap '+(small?'small':'')} aria-hidden="true"><div className="paper orange ticket">
 <div><strong><i className="burst"/> PULSE24</strong><b>JOB<br/>TICKET</b><div className="barcode"/></div>
 <div><span className="clock"/><b>24h</b></div><div className="stub">ENTRY<br/>STUB</div></div></div>
}
export function Landing({state}){
 const [pause,setPause]=useState(false)
 const [open,setOpen]=useState(false)
 return <div className={'routeEnter '+(pause?'paused':'')}>
 <header className="landingNav"><Logo/><nav aria-label="Main navigation" className={open?'open':''}><a href="#jobs">Browse jobs</a><a href="#process">How it works</a><a className="outline" href={state.user?'#home':'#login'}>{state.user?'Dashboard':'Sign in'}</a>{!state.user&&<a className="btn black" href="#signup">Create account</a>}</nav><button className="menu" aria-label="Menu" aria-expanded={open} onClick={()=>setOpen(!open)}><Menu/></button></header>
 <section className="hero"><strong className="verified"><BadgeCheck/> Developer intelligence &amp; career platform.</strong>
 <h1>Fresh jobs.<br/><span>24 hours.</span></h1><Ticket/>
 <p>Every listing leaves the feed 24 hours after it’s posted.</p>
 <div className="actions"><a className="btn" href={state.user?"#home":"#signup"}>{state.user?"Open dashboard":"Get started free"} <ArrowRight/></a><a className="link" href="#jobs">Browse jobs.</a></div></section>
 <div className="ticker"><div>{[0,1,2].map(i=><span key={i} aria-hidden={i>0}>B.TECH / B.E. ✳ 0–2 YEARS ✳ INDIA ✳ POSTED WITHIN 24 HOURS. ✳ </span>)}</div><button onClick={()=>setPause(!pause)} aria-label={pause?'Play motion':'Pause motion'}>{pause?<Play/>:<Pause/>}</button></div>
 <section className="landingDiscover"><div className="landingDiscoverHead"><h2>Discover. Learn. Build. Get hired<span>.</span></h2><p>Your developer career, from first lesson to next opportunity.</p></div><div className="landingDiscoverGrid">{[['Daily pulse','Curated engineering picks, useful research and fresh technical content.',Radio,'home'],['Learning Academy','Self-paced learning, tutorials, practice and certificates.',BookOpen,'academy'],['AI Tools','Practical guides, prompts and model recommendations.',BrainCircuit,'tools']].map(([title,copy,Icon,url])=><a key={url} href={state.user?'#'+url:'#signup'}><Icon/><h3>{title}</h3><p>{copy}</p><ArrowRight/></a>)}</div></section><section className="tracks" id="tracks"><div className="row"><h2>Five engineering<br/> tracks</h2><Ticket small/></div>
 {state.tracks.map((name,i)=>{const Icon=[Layers,BrainCircuit,CodeXml,Cpu,PanelsTopLeft][i];return <a className="track" href={'#jobs/'+i} key={name}><span>0{i+1}</span><Icon/><strong>{name}</strong><small>{state.stacks[i].replaceAll(',',', ')}</small><svg className="wave" viewBox="0 0 300 100" aria-hidden="true">{Array.from({length:19},(_,k)=><path key={k} d={'M0 60 C 110 '+(150-k*6)+' 110 '+(-80+k*6)+' 170 45 S 270 '+(120-k*7)+' 300 42'} fill="none" stroke="currentColor" strokeWidth=".7"/>)}</svg><ArrowRight/></a>})}
 </section><div className="sources">SOURCE DIRECTORY:　 LinkedIn　 |　 Indeed　 |　 Wellfound　 |　 Naukri　 |　 Unstop　 |　 Greenhouse　 |　 Lever　 |　 Ashby</div>
 <section className="process" id="process"><div className="row"><Logo/><hr/><a href="#resume">Upload resume <ArrowUpRight/></a></div>
 <h2>How it works<span>.</span></h2><div className="coupons">{[['Resume','Upload your resume or paste the text.',FileUser,'resume'],['Match','Compare your skills and CGPA with each role.',ListChecks,'jobs'],['Apply','Set a match threshold and review your selection.',Laptop,'auto'],['Round 1','Take a 30-minute technical assessment.',Timer,'round']].map(([name,copy,Icon,url],i)=><a key={name} href={'#'+url} className={'paper '+(i===3?'orange':'')}><div className="row">0{i+1}<div className="barcode"/></div><strong>{name}</strong><Icon/><p>{copy}</p></a>)}</div>
 <div className="notice"><Mail/><MessageCircle/> Get your test schedule by email and WhatsApp.</div></section>
 <section className="showcase orange"><h2>Get your test schedule.</h2><div className="paper schedule"><Stamp/><div><div className="row"><CalendarDays/> Round 1　 |　 30 minutes　 |　 IST</div><div className="barcode"/></div><div className="stub"><Mail/> Email<br/><MessageCircle/> WhatsApp</div></div><a className="btn black" href="#jobs">Browse jobs <ArrowUpRight/></a></section>
 <footer><div className="row"><a href="#process">How it works</a><a href="#resume">Upload resume</a><a href={state.user?'#profile':'#login'}>{state.user?'Profile':'Sign in'}</a>{!state.user&&<a href="#signup">Create account</a>}<a href="#landing" onClick={()=>scrollTo(0,0)}>Back to top <ArrowUp/></a></div><Logo/></footer></div>
}

