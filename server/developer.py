"""Developer hub: validated learning progress, public certificate lookup and cached discovery."""
import json, os, re, time, secrets, threading
from pathlib import Path
from urllib.parse import urlparse
import httpx
from fastapi import Request, HTTPException
from . import tutor

DATA=json.loads((Path(__file__).resolve().parents[1]/'web/developer-data.json').read_text(encoding='utf-8-sig'))
COURSES={x['id']:x for x in DATA['courses']}
GUIDES=json.loads((Path(__file__).resolve().parents[1]/'web/tool-guides.json').read_text(encoding='utf-8-sig'))
GUIDE_MAP={x['name'].casefold():x for x in GUIDES}
CATALOG=[[x[k] for k in ('name','summary','category','docs','website','icon','pricing','integration')] for x in GUIDES]
TOPICS={x['id']:x for x in DATA['topics']}
LOCK=threading.RLock()
VIDEO_LOCK=threading.Lock()
VERSION='1.0'

def init(con):
    con.execute("CREATE TABLE IF NOT EXISTS learning(email text not null references users(email) on delete cascade, course text not null, module integer not null, assignment text not null, completed double precision not null, primary key(email,course,module))")
    con.execute("CREATE TABLE IF NOT EXISTS learning_activity(email text not null references users(email) on delete cascade, course text not null, module integer not null, updated double precision not null, primary key(email,course))")
    con.execute("CREATE INDEX IF NOT EXISTS idx_learning_activity_recent ON learning_activity(email,updated DESC)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_learning_completed_recent ON learning(email,completed DESC)")
    con.execute("CREATE TABLE IF NOT EXISTS certificates(id text primary key, email text not null references users(email) on delete cascade, name text not null, course text not null, version text not null, issued double precision not null, unique(email,course,version))")
    con.execute("CREATE TABLE IF NOT EXISTS developer_saved(email text not null references users(email) on delete cascade, item text not null, primary key(email,item))")
    con.execute("CREATE TABLE IF NOT EXISTS discovery_cache(key text primary key, payload text not null, checked double precision not null)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_certificates_email ON certificates(email)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_discovery_checked ON discovery_cache(checked)")

def public_courses():
    return [{**c,'modules':[{k:v for k,v in m.items() if k!='answer'} for m in c['modules']]} for c in DATA['courses']]

def recent_learning(con, execute, email):
    rows=execute(con,'SELECT course,module,updated FROM (SELECT course,module,updated FROM learning_activity WHERE email=? UNION ALL SELECT course,module,completed AS updated FROM learning WHERE email=?) AS history ORDER BY updated DESC',(email,email)).fetchall()
    for course,module,updated in rows:
        if course in COURSES and 0<=module<len(COURSES[course]['modules']):
            return dict(course=course,module=module,updated=updated)
    return None

def setup(app, connection, execute, user, rate_limit):
    def cache_get(key):
        with connection() as con:
            row=execute(con,'SELECT payload,checked FROM discovery_cache WHERE key=?',(key,)).fetchone()
        return (json.loads(row[0]),row[1]) if row else (None,0)
    def cache_set(key,value):
        with connection() as con,con:
            execute(con,'INSERT INTO discovery_cache(key,payload,checked) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET payload=excluded.payload,checked=excluded.checked',(key,json.dumps(value),time.time()))
    def cert(row):
        return dict(id=row[0],name=row[1],course=row[2],version=row[3],issued=row[4])
    def refresh_feed():
        key=os.getenv('GEMINI_API_KEY','').strip()
        if not key:return
        with LOCK:
            old,checked=cache_get('daily')
            if time.time()-checked<86400:return
            _,attempt=cache_get('daily_attempt')
            if time.time()-attempt<3600:return
            cache_set('daily_attempt',{})
            try:
                prompt="Find recent useful software engineering articles, releases, official documentation and tutorials published in the last seven days. Return a JSON array of up to 15 items with title, topic (ai/backend/cloud/frontend/opensource), description, url, type (Article/Video/Post), source. Also include up to five recently announced developer AI tools as type Tool, with title as tool name, description as its purpose, topic ai, and url as its official product or documentation page. Cite each actual source URL, never invent URLs or dates."
                r=httpx.post('https://generativelanguage.googleapis.com/v1beta/interactions',headers={'x-goog-api-key':key,'Api-Revision':'2026-05-20'},json={'model':os.getenv('GEMINI_MODEL','gemini-3.8-flash'),'input':prompt,'tools':[{'type':'google_search'}]},timeout=45)
                r.raise_for_status()
                texts=[]; citations=set()
                for step in r.json().get('steps',[]):
                    if step.get('type')!='model_output':continue
                    for block in step.get('content',[]):
                        if block.get('type')!='text':continue
                        texts.append(block.get('text',''))
                        for a in block.get('annotations',[]):
                            if a.get('type')=='url_citation' and a.get('url'):citations.add(a['url'].rstrip('/'))
                rows=json.loads(re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','','\n'.join(texts),flags=re.I))
                accepted=[]; discovered=[]
                for x in rows[:20]:
                    if not isinstance(x,dict):continue
                    url=str(x.get('url','')); p=urlparse(url)
                    if p.scheme!='https' or not p.hostname or p.username or url.rstrip('/') not in citations:continue
                    if x.get('type')=='Tool':
                        discovered.append([str(x.get('title',''))[:100],str(x.get('description',''))[:200],'AI Agents',url,url,'bot','Unknown','Unknown'])
                        continue
                    if x.get('topic') not in TOPICS or x.get('type') not in ('Article','Video','Post'):continue
                    accepted.append(dict(title=str(x.get('title',''))[:180],topic=x['topic'],description=str(x.get('description',''))[:300],url=url,type=x['type'],source=p.hostname,researched=True))
                if accepted:cache_set('daily',accepted)
                if discovered:cache_set('tools',discovered)
            except (httpx.HTTPError,ValueError,TypeError,KeyError,AttributeError):pass
    @app.get('/api/developer')
    def developer(req:Request):
        rate_limit(req,'developer',120,60)
        u=user(req,True)
        daily,checked=cache_get('daily')
        discovered,tool_checked=cache_get('tools')
        base_names={x[0].lower() for x in CATALOG}
        extra=[x for x in (discovered or []) if x[0] and x[0].lower() not in base_names]
        progress={}; saved=[]; certificates=[]; recent=None
        if u:
            with connection() as con:
                for course,m in execute(con,'SELECT course,module FROM learning WHERE email=?',(u['email'],)).fetchall():progress.setdefault(course,[]).append(m)
                recent=recent_learning(con,execute,u['email'])
                saved=[x[0] for x in execute(con,'SELECT item FROM developer_saved WHERE email=?',(u['email'],)).fetchall()]
                certificates=[cert(x) for x in execute(con,'SELECT id,name,course,version,issued FROM certificates WHERE email=? ORDER BY issued DESC',(u['email'],)).fetchall()]
        if daily:
            counts={t['id']:sum(x['topic']==t['id'] for x in daily) for t in DATA['topics']}
            topics=sorted(DATA['topics'],key=lambda t:-counts[t['id']])
        else:topics=DATA['topics']
        return dict(topics=topics,courses=public_courses(),tools=extra+CATALOG,providers=tutor.providers(),tool_checked=tool_checked,feed=(daily or [])+DATA['feed'],checked=checked,progress=progress,recent=recent,saved=saved,certificates=certificates,youtube=bool(os.getenv('YOUTUBE_API_KEY')),research=bool(os.getenv('GEMINI_API_KEY')))
    def find_guide(name):
        if not isinstance(name,str) or not 1<=len(name)<=150:return None
        guide=GUIDE_MAP.get(name.casefold())
        if guide:return {**guide,'curated':True}
        discovered,_=cache_get('tools')
        for x in discovered or []:
            if x[0].casefold()==name.casefold():
                return dict(name=x[0],category=x[2],summary=x[1],docs=x[3],website=x[4],icon=x[5],pricing='Unknown',integration='Unknown',uses=x[1],steps=['Read the linked source and confirm installation requirements.','Try a small example in a separate development environment.','Review results and security before using it in production.'],prompt='Explain this tool and suggest a beginner-friendly evaluation plan using its official documentation.',project='Evaluate the tool with a small non-production project.',models='Check the official documentation for supported models and capabilities.',caution='Research-discovered entry; independently verify features and pricing.',curated=False)
        return None
    @app.get('/api/developer/tool')
    def tool_guide(req:Request,name:str):
        rate_limit(req,'toolguide',90,60)
        guide=find_guide(name)
        if not guide:raise HTTPException(404,'Tool not found.')
        return guide
    @app.post('/api/developer/tutor')
    def ask_tutor(req:Request,data:dict):
        u=user(req)
        rate_limit(req,'tutor-global',60,3600,'all')
        rate_limit(req,'tutor-user',8,3600,u['email'])
        rate_limit(req,'tutor-ip',15,3600)
        question=data.get('question');language=data.get('language','English');provider=data.get('provider','auto')
        if not isinstance(question,str) or not 3<=len(question.strip())<=1200 or language not in ('English','Hinglish') or provider not in ('auto','groq','gemini'):
            raise HTTPException(400,'Enter a question between 3 and 1200 characters.')
        if data.get('kind')=='tool':
            guide=find_guide(data.get('name'))
            if not guide:raise HTTPException(404,'Tool not found.')
            context=json.dumps(guide,ensure_ascii=False)
        elif data.get('kind')=='lesson':
            course=COURSES.get(str(data.get('course')));module=data.get('module')
            if not course or type(module) is not int or not 0<=module<len(course['modules']):raise HTTPException(404,'Lesson not found.')
            m=course['modules'][module]
            context=json.dumps({'course':course['title'],'title':m['title'],'notes':m['notes'],'doc':m['doc']},ensure_ascii=False)
        else:raise HTTPException(400,'Unknown study context.')
        try:return tutor.answer(question.strip(),context,language,provider)
        except RuntimeError as e:raise HTTPException(503,str(e))
    @app.post('/api/developer/save')
    def toggle(req:Request,data:dict):
        u=user(req); rate_limit(req,'devsave',60,60,u['email'])
        item=data.get('item')
        if not isinstance(item,str) or len(item)>500:raise HTTPException(400,'Invalid item')
        with connection() as con,con:
            if data.get('saved') is True:execute(con,'INSERT INTO developer_saved(email,item) VALUES(?,?) ON CONFLICT DO NOTHING',(u['email'],item))
            else:execute(con,'DELETE FROM developer_saved WHERE email=? AND item=?',(u['email'],item))
        return {'ok':True}
    @app.post('/api/developer/activity')
    def activity(req:Request,data:dict):
        u=user(req); rate_limit(req,'learningactivity',120,60,u['email'])
        course=COURSES.get(str(data.get('course'))); idx=data.get('module')
        if not course or type(idx) is not int or not 0<=idx<len(course['modules']):
            raise HTTPException(400,'Invalid course or lesson.')
        with LOCK,connection() as con,con:
            now=time.time()
            execute(con,'INSERT INTO learning_activity(email,course,module,updated) VALUES(?,?,?,?) ON CONFLICT(email,course) DO UPDATE SET module=excluded.module,updated=excluded.updated WHERE learning_activity.updated<=excluded.updated',(u['email'],course['id'],idx,now))
            recent=recent_learning(con,execute,u['email'])
        return {'recent':recent}
    @app.post('/api/developer/complete')
    def complete(req:Request,data:dict):
        u=user(req);rate_limit(req,'learning',30,60,u['email'])
        course=COURSES.get(str(data.get('course')))
        idx=data.get('module'); assignment=data.get('assignment')
        if not course or type(idx) is not int or not 0<=idx<len(course['modules']) or not isinstance(assignment,str) or not 30<=len(assignment.strip())<=4000:raise HTTPException(400,'Submit a practice response of 30–4000 characters.')
        if type(data.get('answer')) is not int or data['answer']!=course['modules'][idx]['answer']:raise HTTPException(422,'Review the lesson and try the knowledge check again.')
        with LOCK,connection() as con,con:
            previous={x[0] for x in execute(con,'SELECT module FROM learning WHERE email=? AND course=?',(u['email'],course['id'])).fetchall()}
            if not set(range(idx)).issubset(previous):raise HTTPException(409,'Complete previous modules first.')
            execute(con,'INSERT INTO learning(email,course,module,assignment,completed) VALUES(?,?,?,?,?) ON CONFLICT DO NOTHING',(u['email'],course['id'],idx,assignment.strip(),time.time()))
            if len(previous|{idx})==len(course['modules']):
                name=str(u.get('profile',{}).get('name') or '').strip()[:100]
                if name:execute(con,'INSERT INTO certificates(id,email,name,course,version,issued) VALUES(?,?,?,?,?,?) ON CONFLICT(email,course,version) DO NOTHING',('P24-'+secrets.token_hex(12).upper(),u['email'],name,course['id'],VERSION,time.time()))
        return {'ok':True}
    @app.get('/api/developer/verify')
    def verify(req:Request,id:str=''):
        rate_limit(req,'certverify',30,60)
        if id=='P24-DEMO-0001':return {'status':'sample'}
        if not re.fullmatch(r'P24-[0-9A-F]{24}',id):return {'status':'invalid'}
        with connection() as con:
            row=execute(con,'SELECT id,name,course,version,issued FROM certificates WHERE id=?',(id,)).fetchone()
        return dict(status='valid',certificate=cert(row)) if row else {'status':'invalid'}
    @app.get('/api/developer/certificate/{id}/pdf')
    def download_certificate(req:Request,id:str):
        from io import BytesIO
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4,landscape
        from reportlab.lib.colors import HexColor
        from reportlab.graphics.barcode.qr import QrCodeWidget
        from reportlab.graphics.shapes import Drawing
        from reportlab.graphics import renderPDF
        from fastapi.responses import Response
        u=user(req);rate_limit(req,'certpdf',20,60,u['email'])
        with connection() as con:
            row=execute(con,'SELECT id,name,course,version,issued FROM certificates WHERE id=? AND email=?',(id,u['email'])).fetchone()
        if not row:raise HTTPException(404,'Certificate not found')
        buffer=BytesIO();w,h=landscape(A4);pdf=canvas.Canvas(buffer,pagesize=(w,h))
        pdf.setTitle('PULSE24 Certificate of Completion')
        pdf.setFillColor(HexColor('#f4f0e7'));pdf.rect(0,0,w,h,fill=1,stroke=0)
        pdf.setStrokeColor(HexColor('#111111'));pdf.setLineWidth(3);pdf.rect(28,28,w-56,h-56)
        pdf.setLineWidth(1);pdf.rect(35,35,w-70,h-70)
        pdf.setFillColor(HexColor('#e84a20'));pdf.setFont('Helvetica-Bold',36);pdf.drawCentredString(w/2,h-100,'PULSE24')
        pdf.setFillColor(HexColor('#111111'));pdf.setFont('Times-Bold',38);pdf.drawCentredString(w/2,h-170,'Certificate of Completion')
        pdf.setFont('Times-Italic',18);pdf.drawCentredString(w/2,h-215,'Presented to')
        name=row[1];pdf.setFont('Times-Bold',min(36,600/max(len(name),1)*1.5));pdf.drawCentredString(w/2,h-265,name)
        pdf.setFont('Times-Italic',18);pdf.drawCentredString(w/2,h-310,'For completing '+COURSES[row[2]]['short']+' and its final assessment.')
        pdf.line(60,210,w-60,210);pdf.setFont('Courier',13)
        pdf.drawString(65,175,'Certificate ID: '+row[0]);pdf.drawString(65,150,'Course version: '+row[3]);pdf.drawString(65,125,'Issue date: '+time.strftime('%Y-%m-%d',time.gmtime(row[4])))
        url=os.getenv('PUBLIC_URL','https://pluse24.aarohai.cc').rstrip('/')+'/#verify/'+row[0]
        qr=QrCodeWidget(url);x1,y1,x2,y2=qr.getBounds();size=95
        drawing=Drawing(size,size,transform=[size/(x2-x1),0,0,size/(y2-y1),0,0]);drawing.add(qr);renderPDF.draw(drawing,pdf,w-165,100)
        pdf.setFont('Helvetica-Bold',12);pdf.drawCentredString(w/2,65,'PULSE24 COURSE COMPLETION - NOT UNIVERSITY ACCREDITATION')
        pdf.showPage();pdf.save()
        return Response(buffer.getvalue(),media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="'+row[0]+'.pdf"'})
    @app.get('/api/developer/video')
    def video(req:Request,course:str,module:int,language:str='en'):
        rate_limit(req,'lessonvideo',30,60)
        c=COURSES.get(course)
        if not c or not 0<=module<len(c['modules']) or language not in ('en','hi'):raise HTTPException(404,'Lesson not found')
        # Curated public tutorials (availability can change; no claim of current embeddability).
        curated={
            ('backend',0):[('Oe421EPjeBE','Node.js and Express.js - HTTP request/response and REST API course','freeCodeCamp.org',13246)],
            ('backend',1):[('Oe421EPjeBE','Node.js and Express.js - Full Course','freeCodeCamp.org',0)],
            ('backend',2):[('qw--VYLpxG4','Learn PostgreSQL Tutorial - Full Course for Beginners','freeCodeCamp.org',0),('SpfIwlAYaKk','PostgreSQL Tutorial for Beginners','freeCodeCamp.org',0)],
            ('backend',3):[('KOutPbKc9UM','Intro to Backend Web Development - User authentication and password hashing','freeCodeCamp.org',0)],
            ('backend',4):[('rjjES5IsPdg','Docker Full Course','freeCodeCamp.org',0),('fqMOX6JJhGo','Docker Tutorial for Beginners','freeCodeCamp.org',0)],
            ('backend',5):[('KOutPbKc9UM','Intro to Backend Web Development - Build and test an API project','freeCodeCamp.org',0)],
            ('ai',0):[('xZDB1naRUlk','Development with Large Language Models Tutorial','freeCodeCamp.org',0)],
            ('frontend',0):[('GDGejH3SDNQ','HTML and Coding Introduction - Course for Beginners','freeCodeCamp.org',0)],
            ('cloud',0):[('fqMOX6JJhGo','Docker Tutorial for Beginners - DevOps Course','freeCodeCamp.org',0)],
            ('cloud',1):[('CB2nEcnBBcE','OpenTelemetry 101: Let us Instrument','CNCF',0),('UEwkn0iHDzA','OpenTelemetry Tutorial - Introduction and Basic Deployment','Aspecto',0)],
            ('ai',1):[('d-VKYF4Zow0','Build and Deploy a RAG Chatbot with JavaScript','freeCodeCamp.org',0)],
            ('frontend',1):[('u6gSSpfsoOQ','React JavaScript Framework for Beginners','freeCodeCamp.org',0),('nTeuhbP7wdE','React JS Course for Beginners','freeCodeCamp.org',0)]
        }
        fallback=[dict(video=v,title=t,channel=ch,start=start,source='curated',language='en') for v,t,ch,start in curated.get((course,module),[])] if language=='en' else []
        def package(rows):
            return {'video':rows[0]['video'] if rows else None,'videos':rows,'configured':bool(os.getenv('YOUTUBE_API_KEY'))}
        key=os.getenv('YOUTUBE_API_KEY','').strip()
        if not key:return package(fallback)
        cachekey=f'videos-v2:{course}:{module}:{language}'
        old,checked=cache_get(cachekey)
        ttl=86400*7 if old else 3600
        if checked and time.time()-checked<ttl:return package(old or fallback)
        # Separate video lock prevents slow video requests from blocking certificate/lesson writes.
        with VIDEO_LOCK:
            old,checked=cache_get(cachekey)
            if checked and time.time()-checked<(86400*7 if old else 3600):return package(old or fallback)
            try:
                r=httpx.get('https://youtube.googleapis.com/youtube/v3/search',params=dict(key=key,part='snippet',q=c['modules'][module]['title']+' tutorial '+('Hindi' if language=='hi' else 'English'),type='video',videoEmbeddable='true',videoSyndicated='true',maxResults=5,relevanceLanguage=language,safeSearch='moderate'),timeout=12)
                r.raise_for_status()
                items=r.json().get('items',[])
                ids=[x.get('id',{}).get('videoId','') for x in items]
                ids=[x for x in ids if re.fullmatch(r'[A-Za-z0-9_-]{11}',x)]
                result=[]
                if ids:
                    details=httpx.get('https://youtube.googleapis.com/youtube/v3/videos',params=dict(key=key,part='status,snippet',id=','.join(ids)),timeout=10)
                    details.raise_for_status()
                    public={x['id']:x for x in details.json().get('items',[]) if x.get('status',{}).get('embeddable') is True and x.get('status',{}).get('privacyStatus')=='public'}
                    for vid in ids:
                        x=public.get(vid)
                        if not x:continue
                        snippet=x['snippet']
                        result.append(dict(video=vid,title=snippet['title'],channel=snippet['channelTitle'],start=0,source='youtube',language=language))
                cache_set(cachekey,result)
                return package(result or fallback)
            except (httpx.HTTPError,ValueError,KeyError,TypeError):
                # Record a transient failure to protect quota; retain any existing good result.
                if not old:cache_set(cachekey,[])
                return package(old or fallback)
    return refresh_feed
