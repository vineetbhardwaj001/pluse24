import os, httpx
from datetime import datetime, timezone, timedelta
from urllib.parse import quote

def send(url,key,payload,token=None):
    if not key or not url.startswith('https://'): raise ValueError('Provider not configured')
    headers={'Authorization':'Bearer '+key}
    if token: headers['Idempotency-Key']=token
    response=httpx.post(url,headers=headers,json=payload,timeout=8)
    response.raise_for_status()
    return response

def mail(to,subject,text):
    send('https://api.resend.com/emails',os.getenv('RESEND_KEY'),{'from':os.getenv('MAIL_FROM'),'to':[to],'subject':subject,'text':text})

def message(a):
    when=datetime.fromtimestamp(a['slot'],timezone(timedelta(hours=5,minutes=30))).strftime('%d %b %Y %H:%M IST')
    score=f"Composite {a['score']}%" if 'score' in a else 'Round 1 · '+when
    return f"{a['company']} — {a['title']} | {a['match']}% match | {a['token']} | {a['status']} | {score} | "+os.getenv('PUBLIC_URL','http://127.0.0.1:8080')+'/#round/'+quote(a['token'])

def notify(user,apps):
    note='\n'.join(map(message,apps))
    result={}
    for channel,on in user['prefs'].items():
        if not on: continue
        try:
            if channel=='email': mail(user['email'],'PULSE24 · Round 1 update',note)
            else:
                send(os.getenv('META_URL',''),os.getenv('META_TOKEN'),{
                  'messaging_product':'whatsapp','to':user['profile']['phone'].lstrip('+'),'type':'template',
                  'template':{'name':os.getenv('META_TEMPLATE'),'language':{'code':os.getenv('META_LANGUAGE','en_US')},
                  'components':[{'type':'body','parameters':[{'type':'text','text':note.replace('\n',' / ')}]}]}})
            result[channel]='Accepted by provider'
        except (ValueError,httpx.HTTPError,KeyError): result[channel]='Manual delivery needed'
    return result
