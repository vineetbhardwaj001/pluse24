import hashlib, html, json, os, re, threading, time
from datetime import datetime
from urllib.parse import urlparse, quote
import httpx

TRACKS = ['Full-Stack','AI / GenAI','Core SWE / DSA','Systems / C++','Frontend / Web']
STACKS = ['Node.js,React,SQL','Python,RAG,Vector databases','DSA,Algorithms,Java','C++,POSIX,Concurrency','DOM,CSS,JavaScript']
SKILLS = list(dict.fromkeys(','.join(STACKS).split(',') + 'TypeScript MongoDB PostgreSQL Express Docker Kubernetes AWS GCP Azure Redis Git HTML Next.js Vue Angular REST GraphQL TensorFlow PyTorch Linux Go Rust MySQL Django Flask FastAPI Spring Pandas NumPy OOP DBMS'.split()))
_gemini_lock=threading.Lock()
_gemini_cache_time=0
_gemini_cache=[]

def skills(text):
    return [s for s in SKILLS if re.search(r'(?<!\w)'+re.escape(s)+r'(?!\w)',text,re.I)]

def match(profile, job):
    known = {s.lower() for s in profile.get('skills',[])}
    required = job['skills']
    if not known or not required:
        return 0
    hits = sum(s.lower() in known for s in required)
    eligible = profile.get('cgpa') is not None and job.get('min') is not None and profile['cgpa'] >= job['min']
    return int(80*hits/len(required)+(20 if eligible else 5)+.5)

def stamp(value):
    if isinstance(value,(int,float)):
        return value/1000 if value>1e11 else value
    dt = datetime.fromisoformat(value.replace('Z','+00:00'))
    if not dt.tzinfo:
        raise ValueError('Timezone required')
    return dt.timestamp()

def csv(key):
    return [x.strip() for x in os.getenv(key,'').split(',') if x.strip()]

def demo_jobs(now):
    day=int(now//86400)
    for i, track in enumerate(TRACKS):
        posted=(day*86400+3600*[1,5,9,13,18][i])
        if posted>now: posted-=86400
        yield dict(id=f'sample-{i}-{posted}',title=track+' Engineer',company=['Orbit Studio','Index Labs','Loop Works','Signal Works','Canvas Studio'][i]+' · Demo',
            track=track,skills=STACKS[i].split(','),posted=posted,mode=['Remote','Hybrid','On-site'][i%3],
            location=['India','Noida','Bengaluru','Pune','Delhi'][i],source='Demo',salary=f'{5+i}–{8+i} LPA',min=6+i*.25,
            streams=['CSE','IT','ECE','AI/ML'],description='Sample graduate role for the local practice flow. No application leaves this workspace.',urls=[],partner=False)

def sources():
    for kind, pattern in [('ASHBY','https://api.ashbyhq.com/posting-api/job-board/{}'),
                          ('GREENHOUSE','https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true'),
                          ('LEVER','https://api.lever.co/v0/postings/{}?mode=json')]:
        for slug in csv(kind):
            yield kind.title(),slug,pattern.format(quote(slug,safe=''))
    if os.getenv('FEED_URL'):
        yield 'Partner','',os.environ['FEED_URL']

def grounded_jobs():
    """Discover candidate listings with Google Search grounding; never accept uncited URLs."""
    global _gemini_cache_time,_gemini_cache
    key=os.getenv('GEMINI_API_KEY','').strip()
    if not key: return [],False
    try: interval=max(900,int(os.getenv('GEMINI_REFRESH_SECONDS','3600')))
    except ValueError: interval=3600
    with _gemini_lock:
        if time.time()-_gemini_cache_time<interval:
            return list(_gemini_cache),False
        model=os.getenv('GEMINI_MODEL','gemini-3.8-flash').strip()
        prompt=("Find up to 20 real software engineering job listings in India, posted in the last 24 hours, "
          "suitable for a new graduate, fresher, intern, junior, or 0-2 years experience. Search LinkedIn, Indeed, "
          "and official employer career pages. Return only jobs with a direct public job detail URL and an explicit "
          "posting date/time from search results. Do not invent missing fields or dates. Return a JSON array only. "
          "Each item must have company,title,location,posted (ISO 8601 with timezone),url,description,skills (array), "
          "mode. Include only India locations. Do not include search-result URLs that are not job detail pages.")
        try:
            response=httpx.post(
                'https://generativelanguage.googleapis.com/v1beta/interactions',
                headers={'x-goog-api-key':key,'Content-Type':'application/json',
                         'Api-Revision':'2026-05-20'},
                json={'model':model,'input':prompt,'tools':[{'type':'google_search'}]},
                timeout=45)
            response.raise_for_status()
            body=response.json()
            steps=body.get('steps') or []
            cited=set()
            texts=[]
            for step in steps:
                if step.get('type')!='model_output': continue
                for block in step.get('content') or []:
                    if block.get('type')!='text': continue
                    texts.append(block.get('text',''))
                    for annotation in block.get('annotations') or []:
                        if annotation.get('type')=='url_citation' and annotation.get('url'):
                            p=urlparse(annotation['url'])
                            cited.add(((p.hostname or '').lower(),p.path.rstrip('/')))
            text='\n'.join(texts)
            text=re.sub(r'^\s*```(?:json)?\s*|\s*```\s*$','',text,flags=re.I)
            rows=json.loads(text)
            if not isinstance(rows,list): raise ValueError('Gemini response was not a list')
            accepted=[]
            for row in rows[:30]:
                if not isinstance(row,dict) or not isinstance(row.get('url'),str): continue
                p=urlparse(row['url'])
                host=(p.hostname or '').lower()
                trusted=any(host==domain or host.endswith('.'+domain) for domain in
                            ('linkedin.com','indeed.com','jobs.lever.co','jobs.ashbyhq.com',
                             'boards.greenhouse.io','job-boards.greenhouse.io'))
                if p.scheme!='https' or not trusted or p.username: continue
                if (host,p.path.rstrip('/')) not in cited: continue
                try:
                    job=normalize(row,'Gemini Search','')
                    if job and 0<=time.time()-job['posted']<86400:
                        accepted.append(job)
                except (ValueError,TypeError,KeyError,AttributeError):
                    continue
            _gemini_cache=accepted
            _gemini_cache_time=time.time()
            return list(accepted),False
        except (httpx.HTTPError,ValueError,KeyError,TypeError,IndexError,json.JSONDecodeError):
            # Keep a previously successful cache through transient provider failures.
            _gemini_cache_time=time.time()
            return list(_gemini_cache),True

def normalize(row,source,org):
    url=row.get('jobUrl') or row.get('hostedUrl') or row.get('absolute_url') or row.get('url','')
    parsed=urlparse(url)
    allowed={'Ashby':['jobs.ashbyhq.com'],'Greenhouse':['boards.greenhouse.io','job-boards.greenhouse.io'],
             'Lever':['jobs.lever.co'],'Gemini Search':['linkedin.com','indeed.com','jobs.lever.co',
             'jobs.ashbyhq.com','boards.greenhouse.io','job-boards.greenhouse.io']}.get(source,[])+csv('EMPLOYER_HOSTS')
    host=(parsed.hostname or '').lower()
    if parsed.scheme!='https' or not any(host==domain or host.endswith('.'+domain) for domain in allowed) or parsed.username:
        return
    posted=stamp(row.get('first_published') or row.get('publishedAt') or row.get('createdAt') or row.get('posted'))
    title=row.get('title') or row['text']
    location=row.get('location') or row.get('categories',{}).get('location','')
    if isinstance(location,dict): location=location.get('name','')
    desc=re.sub('<[^>]*>',' ',html.unescape(row.get('descriptionPlain') or row.get('content') or row.get('description','')))[:8000]
    if not re.search('India|Delhi|Gurugram|Gurgaon|Bangalore|Bengaluru|Noida|Mumbai|Pune|Hyderabad|Chennai|Kolkata',location,re.I): return
    if re.search('senior|staff|principal|manager|lead',title,re.I) or re.search('registration fee|pay to apply|training fee',desc,re.I): return
    if source!='Partner' and (not re.search('engineer|developer|software|programmer|SDE',title,re.I) or not re.search(r'graduate|fresher|intern\b|junior|entry.level|0\s*[-–]\s*2|new grad',title+' '+desc,re.I)): return
    track=row.get('track') or next((TRACKS[i] for i,p in [(4,'front.?end|web developer'),(1,r'\bAI\b|machine learning|GenAI'),(3,r'C\+\+|systems'),(0,'full.?stack')] if re.search(p,title,re.I)),TRACKS[2])
    if track not in TRACKS: return
    company=row.get('company') or org
    key='|'.join(x.strip().lower() for x in [company,title,location])
    mode=str(row.get('mode') or row.get('workplaceType') or ('remote' if row.get('isRemote') else 'Unspecified')).capitalize()
    required=row.get('skills') or skills(desc)
    if not isinstance(required,list) or not all(isinstance(x,str) for x in required): return
    return dict(id=hashlib.sha256(key.encode()).hexdigest()[:20],title=title,company=company,location=location,
        track=track,posted=posted,skills=required,mode=mode,source=source,salary=row.get('salary') or 'Not disclosed',
        min=float(row['min']) if row.get('min')!=None else None,streams=row.get('streams') or [],description=desc,
        urls=[url],partner=source=='Partner' and row.get('partner') is True and bool(os.getenv('PARTNER_URL') and os.getenv('PARTNER_TOKEN')))

def fetch_jobs():
    jobs,errors={},[]
    for source,org,url in sources():
        try:
            if not url.startswith('https://'): raise ValueError()
            response=httpx.get(url,timeout=8)
            response.raise_for_status()
            rows=response.json()
            for row in (rows if isinstance(rows,list) else rows['jobs']):
                try:
                    job=normalize(row,source,org)
                    if not job or not 0<=time.time()-job['posted']<86400: continue
                    old=jobs.get(job['id'])
                    if old:
                        job['urls']=list(dict.fromkeys(old['urls']+job['urls']))
                        job['posted']=min(job['posted'],old['posted'])
                        job['source']=old['source']+' / '+source
                    jobs[job['id']]=job
                except (ValueError,TypeError,KeyError,AttributeError): continue
        except (httpx.HTTPError,ValueError,KeyError,TypeError):
            errors.append(source)
    if os.getenv('GEMINI_API_KEY','').strip():
        candidates,failed=grounded_jobs()
        if failed: errors.append('Gemini Search')
        for job in candidates:
            old=jobs.get(job['id'])
            if old:
                job['urls']=list(dict.fromkeys(old['urls']+job['urls']))
                job['posted']=min(job['posted'],old['posted'])
                job['source']=old['source']+' / Gemini Search'
            jobs[job['id']]=job
    return list(jobs.values()),errors
