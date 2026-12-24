import os,time,secrets,json,sqlite3,threading,random,re
from contextlib import asynccontextmanager,closing
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI,Request,Response,HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel,Field
from . import catalog as c, screening as exam, delivery

ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'.env')
DEMO=os.getenv('MODE','demo')=='demo'
DB=os.getenv('DATABASE','pluse24.db')+('.demo' if DEMO else '.live')
DATABASE_URL=os.getenv('DATABASE_URL')
LOCK=threading.RLock()
feed=[]
errors=[]
codes={}

def db():
    if DATABASE_URL:
        import psycopg
        return psycopg.connect(DATABASE_URL)
    return sqlite3.connect(DB,timeout=10)

def execute(con,sql,params=()):
    if DATABASE_URL: sql=sql.replace('?','%s')
    return con.execute(sql,params)

def refresh(stop):
    global feed,errors
    while not stop.is_set():
        feed,errors=c.fetch_jobs()
        stop.wait(300)

def init_db():
    with closing(db()) as con,con:
        con.execute('CREATE TABLE IF NOT EXISTS users(email text primary key,data text)')
        con.execute('CREATE TABLE IF NOT EXISTS sessions(id text primary key,email text,expires double precision)')
        execute(con,'DELETE FROM sessions WHERE expires<?',(time.time(),))

@asynccontextmanager
async def lifespan(app):
    init_db()
    stop=threading.Event()
    if not DEMO: threading.Thread(target=refresh,args=(stop,),daemon=True).start()
    yield
    stop.set()

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

@app.middleware('http')
async def headers(req,call):
    if req.method not in ('GET','HEAD') and req.headers.get('x-pulse')!='1':
        return JSONResponse({'detail':'Use the portal'},403)
    if DEMO and req.headers.get('host','').split(':')[0] not in ('localhost','127.0.0.1','testserver','portal'):
        return JSONResponse({'detail':'Demo mode is local only'},403)
    if int(req.headers.get('content-length',0))>10485760:
        return JSONResponse({'detail':'10 MB maximum'},413)
    res=await call(req)
    res.headers.update({'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
        'Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'",
        'Cache-Control':'no-store' if req.url.path.startswith('/api') else 'no-cache'})
    return res

def require(condition,msg,status=400):
    if not condition: raise HTTPException(status,msg)

def user(req,optional=False):
    with closing(db()) as con:
        row=execute(con,'select data from users join sessions using(email) where id=? and expires>?',(req.cookies.get('p24'),time.time())).fetchone()
    require(row or optional,'Please sign in',401)
    return json.loads(row[0]) if row else None

def save(u):
    with closing(db()) as con,con:
        execute(con,'update users set data=? where email=?',(json.dumps(u),u['email']))

def visible(u):
    if not u: return None
    return {**u,'apps':[{**{k:v for k,v in a.items() if k!='order'},'note':delivery.message(a)} for a in u['apps']]}

def jobs():
    now=time.time()
    return [j for j in (c.demo_jobs(now) if DEMO else feed) if 0<=now-j['posted']<86400]

@app.get('/api/state')
def state(req:Request):
    u=user(req,True)
    return dict(demo=DEMO,user=visible(u),jobs=sorted([{**j,'match':c.match(u['profile'],j) if u else 0} for j in jobs()],key=lambda j:(-j['match'],-j['posted'])),errors=errors,tracks=c.TRACKS,stacks=c.STACKS,configured=DEMO or bool(list(c.sources())))

@app.post('/api/login')
def login(data:dict,response:Response):
    email=str(data.get('email','')).strip().lower()
    require(len(email)<255 and re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email),'Enter a valid email')
    now=time.time()
    with LOCK:
        for k in list(codes):
            if codes[k][1]<now: del codes[k]
        if 'code' not in data:
            require(email not in codes or codes[email][1]-now<270,'Wait 30 seconds before requesting another code')
            code=f'{secrets.randbelow(1000000):06d}'
            codes[email]=[code,now+300,5]
            if DEMO: return {'local':code}
            try: delivery.mail(email,'Sign in to PULSE24',f'Your code is {code}. Valid for five minutes.')
            except Exception:
                codes.pop(email,None)
                raise HTTPException(503,'Email delivery unavailable. Check provider settings.')
            return {'sent':True}
        record=codes.get(email)
        require(record and record[2]>0,'Request a new code')
        record[2]-=1
        require(secrets.compare_digest(str(data['code']).encode(),record[0].encode()),'Invalid code')
        del codes[email]
        sid=secrets.token_urlsafe(32)
        u=dict(email=email,profile={},apps=[],saved=[],threshold=60,prefs={'email':False,'whatsapp':False})
        with closing(db()) as con,con:
            execute(con,'insert into users(email,data) values(?,?) on conflict(email) do nothing',(email,json.dumps(u)))
            execute(con,'insert into sessions values(?,?,?)',(sid,email,now+604800))
        response.set_cookie('p24',sid,httponly=True,samesite='lax',secure=not DEMO,max_age=604800)
        return {'ok':True}

@app.post('/api/logout')
def logout(req:Request,response:Response,data:dict):
    with LOCK,closing(db()) as con,con:
        if data.get('erase') is True:
            email=user(req)['email']
            execute(con,'delete from users where email=?',(email,))
            execute(con,'delete from sessions where email=?',(email,))
        else: execute(con,'delete from sessions where id=?',(req.cookies.get('p24'),))
        response.delete_cookie('p24')
    return {}

@app.post('/api/parse')
async def parse(req:Request,ext:str):
    user(req)
    data=await req.body()
    require(len(data)<=10485760,'10 MB maximum')
    from starlette.concurrency import run_in_threadpool
    try: return await run_in_threadpool(exam.parse,data,ext.lower())
    except Exception: raise HTTPException(422,'Unable to read this file. Paste your resume text instead.')

class Profile(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    cgpa:float=Field(ge=0,le=10)
    stream:str=Field(max_length=60)
    year:int=Field(ge=1990,le=2100)
    skills:list[str]=Field(min_length=1,max_length=120)
    phone:str=Field(pattern=r'^\+91[6-9]\d{9}$')
    portfolio:str=Field(default='',max_length=500)

@app.post('/api/profile')
def profile(req:Request,data:Profile):
    with LOCK:
        u=user(req)
        u['profile']=data.model_dump()
        save(u)
    return {}

@app.post('/api/settings')
def settings(req:Request,data:dict):
    with LOCK:
        u=user(req)
        if 'bookmark' in data:
            key=data['bookmark']
            require(any(j['id']==key for j in jobs()),'Listing expired')
            saved=u['saved']
            (saved.remove if key in saved else saved.append)(key)
        else:
            require(isinstance(data.get('threshold'),int) and 40<=data['threshold']<=90,'Invalid threshold')
            u['threshold']=data['threshold']
            u['prefs']={k:data.get(k) is True for k in ('email','whatsapp')}
        save(u)
    return {}

def notify(u,items):
    if not DEMO:
        u['delivery']=delivery.notify(u,items)
    save(u)

@app.post('/api/apply')
def apply(req:Request,data:dict):
    with LOCK:
        u=user(req)
        require(u['profile'],'Save your resume first')
        require(data.get('consent') is True,'Confirm the selected applications')
        ids=data.get('ids')
        require(isinstance(ids,list) and 0<len(ids)<=20 and all(isinstance(x,str) for x in ids),'Select 1–20 jobs')
        active={j['id']:j for j in jobs()}
        existing={a['id'] for a in u['apps']}
        chosen=[active[i] for i in dict.fromkeys(ids) if i in active and i not in existing]
        require(chosen and len(chosen)==len(ids),'A job expired or was already applied to. Refresh your selection.')
        require(DEMO or all(j['partner'] for j in chosen),'Apply directly with this employer')
        if data.get('bulk'): require(all(c.match(u['profile'],j)>=u['threshold'] for j in chosen),'Match below threshold')
        batch=[]
        for j in chosen:
            token='P24-'+''.join(secrets.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789') for _ in range(5))
            a={k:j[k] for k in ('id','company','title','track')}
            a.update(token=token,match=c.match(u['profile'],j),status='Scheduled' if DEMO else 'Pending',slot=int(time.time()+86400))
            u['apps'].insert(0,a)
            save(u)
            if not DEMO:
                try:
                    result=delivery.send(os.environ['PARTNER_URL'],os.environ['PARTNER_TOKEN'],dict(job=j['urls'],email=u['email'],profile=u['profile'],token=token),token).json()
                    if result.get('accepted') is True:
                        if result.get('slot'): a['slot']=c.stamp(result['slot'])
                        a['status']='Scheduled'
                    else: a['status']='Not accepted'
                except Exception: a['status']='Check with employer'
            if a['status']=='Scheduled': batch.append(a)
            save(u)
        if batch: notify(u,batch)
    return {}

@app.post('/api/test')
def test(req:Request,data:dict):
    with LOCK:
        u=user(req)
        a=next((x for x in u['apps'] if x['token']==data.get('token')),None)
        require(a,'Unknown application')
        now=time.time()
        if a['status']=='Review' and now>=a['retry']:
            for key in ('score','started','missed','test','order'): a.pop(key,None)
            a['status']='Scheduled'
            a['slot']=now
        require(a['status'] in ('Scheduled','In progress'),'Assessment unavailable')
        require(DEMO or now>=a['slot'],'The scheduled window has not opened')
        bank=exam.BANK[c.TRACKS.index(a['track'])]
        if 'started' not in a:
            a.update(started=now,status='In progress',order=[random.SystemRandom().sample(range(3),3) for q in bank])
            save(u)
        remaining=a['started']+1800-now
        if 'answers' not in data and remaining>0:
            return dict(seconds=int(remaining),questions=[dict(question=q[1],options=[q[i+2] for i in order]) for q,order in zip(bank,a['order'])])
        answers=data.get('answers',[]) if remaining>=-2 else []
        require(isinstance(answers,list),'Invalid answers')
        missed=[q[0] for i,q in enumerate(bank) if i>=len(answers) or answers[i]!=a['order'][i].index(0)]
        score=round(100*(1-len(missed)/len(bank)))
        composite=int(.4*a['match']+.6*score+.5)
        a.update(test=score,score=composite,missed=missed,status='Passed' if composite>=65 else 'Review',retry=now+604800)
        save(u)
        notify(u,[a])
        return {'done':True}

if (ROOT/'dist').exists(): app.mount('/',StaticFiles(directory=ROOT/'dist',html=True))
