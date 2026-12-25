import os,time,secrets,json,sqlite3,threading,random,re,hashlib,math
from contextlib import asynccontextmanager,contextmanager
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI,Request,Response,HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel,Field
from . import catalog as c, screening as exam, delivery, developer

ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'.env')
DEMO=os.getenv('MODE','demo')=='demo'
DB=os.getenv('DATABASE','pluse24.db')+('.demo' if DEMO else '.live')
DATABASE_URL=os.getenv('DATABASE_URL')
LOCK=threading.RLock()
feed=[]
errors=[]
PG_POOL=None

def db():
    if DATABASE_URL:
        import psycopg
        return psycopg.connect(DATABASE_URL)
    con=sqlite3.connect(DB,timeout=10)
    con.execute('PRAGMA foreign_keys=ON')
    return con

@contextmanager
def connection():
    if DATABASE_URL and PG_POOL is not None:
        with PG_POOL.connection() as con:
            yield con
        return
    con=db()
    try:
        yield con
    finally:
        con.close()

def execute(con,sql,params=()):
    if DATABASE_URL: sql=sql.replace('?','%s')
    return con.execute(sql,params)

def refresh(stop):
    global feed,errors
    while not stop.is_set():
        feed,errors=c.fetch_jobs()
        try: refresh_developer()
        except Exception: pass
        try:
            with connection() as con,con:
                execute(con,'DELETE FROM rate_limits WHERE window_start<?',(time.time()-86400,))
        except Exception:
            pass
        stop.wait(300)

def init_db():
    with connection() as con,con:
        con.execute('CREATE TABLE IF NOT EXISTS users(email text primary key,data text)')
        con.execute('CREATE TABLE IF NOT EXISTS sessions(id text primary key,email text,expires double precision)')
        con.execute('CREATE TABLE IF NOT EXISTS credentials(email text primary key references users(email) on delete cascade,salt text not null,digest text not null,created_at double precision not null)')
        con.execute('CREATE TABLE IF NOT EXISTS rate_limits(key text primary key,window_start double precision not null,count integer not null)')
        developer.init(con)
        con.execute('CREATE INDEX IF NOT EXISTS idx_sessions_email_expires ON sessions(email,expires)')
        con.execute('CREATE INDEX IF NOT EXISTS idx_sessions_expires ON sessions(expires)')
        con.execute('CREATE INDEX IF NOT EXISTS idx_rate_limits_window ON rate_limits(window_start)')
        execute(con,'DELETE FROM sessions WHERE expires<?',(time.time(),))

def password_digest(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode('utf-8'),salt,600_000).hex()

def check_password(password,salt,digest):
    return secrets.compare_digest(password_digest(password,salt),digest)

def rate_limit(req,scope,limit,window,email=None):
    forwarded=req.headers.get('x-forwarded-for','')
    client=(forwarded.split(',')[0].strip() if forwarded else (req.client.host if req.client else 'unknown'))
    identity=email or client
    key=hashlib.sha256(f'{scope}:{identity}'.encode()).hexdigest()
    now=time.time()
    with connection() as con,con:
        row=execute(con,'''INSERT INTO rate_limits(key,window_start,count) VALUES(?,?,1)
            ON CONFLICT(key) DO UPDATE SET
              window_start=CASE WHEN rate_limits.window_start<=? THEN excluded.window_start ELSE rate_limits.window_start END,
              count=CASE WHEN rate_limits.window_start<=? THEN 1 ELSE rate_limits.count+1 END
            RETURNING count,window_start''',(key,now,now-window,now-window)).fetchone()
    if row[0]>limit:
        retry=max(1,math.ceil(window-(now-row[1])))
        raise HTTPException(429,'Too many attempts. Try again shortly.',headers={'Retry-After':str(retry)})

def new_session(email,response):
    sid=secrets.token_urlsafe(32)
    now=time.time()
    with connection() as con,con:
        execute(con,'insert into sessions values(?,?,?)',(sid,email,now+604800))
    response.set_cookie('p24',sid,httponly=True,samesite='lax',secure=not DEMO,max_age=604800)
    return {'ok':True}

@asynccontextmanager
async def lifespan(app):
    global PG_POOL
    if DATABASE_URL:
        from psycopg_pool import ConnectionPool
        PG_POOL=ConnectionPool(DATABASE_URL,min_size=1,max_size=5,timeout=8,open=True)
    init_db()
    stop=threading.Event()
    if not DEMO: threading.Thread(target=refresh,args=(stop,),daemon=True).start()
    yield
    stop.set()
    if PG_POOL is not None:
        PG_POOL.close()
        PG_POOL=None

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

@app.middleware('http')
async def headers(req,call):
    if req.method not in ('GET','HEAD') and req.headers.get('x-pulse')!='1':
        return JSONResponse({'detail':'Use the portal'},403)
    if DEMO and req.headers.get('host','').split(':')[0] not in ('localhost','127.0.0.1','testserver','portal'):
        return JSONResponse({'detail':'Demo mode is local only'},403)
    try: content_length=int(req.headers.get('content-length',0))
    except ValueError: return JSONResponse({'detail':'Invalid content length'},400)
    if content_length>10485760:
        return JSONResponse({'detail':'10 MB maximum'},413)
    res=await call(req)
    security={'X-Content-Type-Options':'nosniff','Referrer-Policy':'strict-origin-when-cross-origin',
        'Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; frame-src https://www.youtube-nocookie.com; frame-ancestors 'none'; base-uri 'none'",
        'Cache-Control':'no-store' if req.url.path.startswith('/api') else ('no-cache' if req.url.path in ('/','/index.html') else 'public, max-age=3600'),
        'Permissions-Policy':'camera=(), microphone=(), geolocation=()'}
    if not DEMO: security['Strict-Transport-Security']='max-age=31536000; includeSubDomains'
    res.headers.update(security)
    return res

def require(condition,msg,status=400):
    if not condition: raise HTTPException(status,msg)

def user(req,optional=False):
    with connection() as con:
        row=execute(con,'select data from users join sessions using(email) where id=? and expires>?',(req.cookies.get('p24'),time.time())).fetchone()
    require(row or optional,'Please sign in',401)
    return json.loads(row[0]) if row else None

def save(u):
    with connection() as con,con:
        execute(con,'update users set data=? where email=?',(json.dumps(u),u['email']))

def visible(u):
    if not u: return None
    return {**u,'apps':[{**{k:v for k,v in a.items() if k!='order'},'note':delivery.message(a)} for a in u['apps']]}

def jobs():
    now=time.time()
    return [j for j in (c.demo_jobs(now) if DEMO else feed) if 0<=now-j['posted']<86400]

refresh_developer=developer.setup(app,connection,execute,user,rate_limit)

@app.get('/api/state')
def state(req:Request):
    rate_limit(req,'state:ip',300,60)
    u=user(req,True)
    return dict(demo=DEMO,user=visible(u),jobs=sorted([{**j,'match':c.match(u['profile'],j) if u else 0} for j in jobs()],key=lambda j:(-j['match'],-j['posted'])),errors=errors,tracks=c.TRACKS,stacks=c.STACKS,configured=DEMO or bool(list(c.sources())) or bool(os.getenv("GEMINI_API_KEY")))

def valid_auth(data):
    email=str(data.get('email','')).strip().lower()
    require(len(email)<255 and re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email),'Enter a valid email')
    password=data.get('password')
    require(isinstance(password,str) and 12<=len(password)<=128,'Use a password between 12 and 128 characters')
    return email,password

@app.post('/api/register')
def register(req:Request,data:dict,response:Response):
    email,password=valid_auth(data)
    rate_limit(req,'register:ip',8,3600)
    rate_limit(req,'register:email',3,3600,email)
    salt=secrets.token_bytes(16)
    digest=password_digest(password,salt)
    u=dict(email=email,profile={},apps=[],saved=[],threshold=60,prefs={'email':False,'whatsapp':False,'language':'English'})
    with LOCK,connection() as con,con:
        cursor=execute(con,'insert into users(email,data) values(?,?) on conflict(email) do nothing',(email,json.dumps(u)))
        require(cursor.rowcount==1,'An account already exists. Sign in instead.',409)
        execute(con,'insert into credentials(email,salt,digest,created_at) values(?,?,?,?)',(email,salt.hex(),digest,time.time()))
    return new_session(email,response)

@app.post('/api/login')
def login(req:Request,data:dict,response:Response):
    email,password=valid_auth(data)
    rate_limit(req,'login:ip',30,900)
    rate_limit(req,'login:email',8,900,email)
    with connection() as con:
        row=execute(con,'select salt,digest from credentials where email=?',(email,)).fetchone()
    valid=bool(row and check_password(password,bytes.fromhex(row[0]),row[1]))
    if not valid:
        if not row: password_digest(password,b'\0'*16)
        raise HTTPException(401,'Email or password is incorrect')
    return new_session(email,response)

@app.post('/api/logout')
def logout(req:Request,response:Response,data:dict):
    with LOCK,connection() as con,con:
        if data.get('erase') is True:
            email=user(req)['email']
            execute(con,'delete from users where email=?',(email,))
            execute(con,'delete from sessions where email=?',(email,))
        else: execute(con,'delete from sessions where id=?',(req.cookies.get('p24'),))
        response.delete_cookie('p24')
    return {}

@app.post('/api/parse')
async def parse(req:Request,ext:str):
    rate_limit(req,'parse:ip',30,3600)
    user(req)
    data=await req.body()
    require(len(data)<=10485760,'10 MB maximum')
    from starlette.concurrency import run_in_threadpool
    try: return await run_in_threadpool(exam.parse,data,ext.lower())
    except Exception: raise HTTPException(422,'Unable to read this file. Paste your resume text instead.')

class Profile(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    education:str=Field(default='',max_length=30)
    cgpa:float=Field(ge=0,le=10)
    stream:str=Field(max_length=60)
    year:int=Field(ge=1990,le=2100)
    skills:list[str]=Field(min_length=1,max_length=120)
    phone:str=Field(pattern=r'^\+91[6-9]\d{9}$')
    portfolio:str=Field(default='',max_length=500)

@app.post('/api/profile')
def profile(req:Request,data:Profile):
    rate_limit(req,'profile:session',60,3600,req.cookies.get('p24','anonymous'))
    with LOCK:
        u=user(req)
        profile_data=data.model_dump()
        if 'education' not in data.model_fields_set:profile_data['education']=u.get('profile',{}).get('education','')
        u['profile']=profile_data
        save(u)
    return {}

@app.post('/api/settings')
def settings(req:Request,data:dict):
    rate_limit(req,'settings:session',120,3600,req.cookies.get('p24','anonymous'))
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
            language=data.get('language',u.get('prefs',{}).get('language','English'))
            require(language in ('English','Hinglish'),'Invalid language preference')
            u['prefs']={**{k:data.get(k) is True for k in ('email','whatsapp')},'language':language}
        save(u)
    return {}

def notify(u,items):
    if not DEMO:
        u['delivery']=delivery.notify(u,items)
    save(u)

@app.post('/api/apply')
def apply(req:Request,data:dict):
    rate_limit(req,'apply:session',20,3600,req.cookies.get('p24','anonymous'))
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
    rate_limit(req,'test:session',90,3600,req.cookies.get('p24','anonymous'))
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

@app.get('/health')
def health():
    try:
        with connection() as con:
            con.execute('SELECT 1')
        return {'status':'ok','database':'ok'}
    except Exception:
        raise HTTPException(503,'Service temporarily unavailable')

if (ROOT/'dist').exists(): app.mount('/',StaticFiles(directory=ROOT/'dist',html=True))
