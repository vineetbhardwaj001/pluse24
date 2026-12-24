"""Offline browser smoke test, routed through the actual ASGI application."""
import sys,os,tempfile,pathlib,re
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(MODE='demo',DATABASE=tmp+'/browser.db')
    from server.main import app
    with TestClient(app) as client,sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={'width':1440,'height':920},reduced_motion='reduce')
        page.set_default_timeout(4000)
        def route(r):
            request=r.request
            if not request.url.startswith('http://portal/'): return r.abort()
            response=client.request(request.method,request.url.replace('http://portal',''),headers={k:v for k,v in request.headers.items() if k in ['content-type','x-pulse']},content=request.post_data_buffer)
            if response.status_code>=400: print(request.url,response.text[:180])
            r.fulfill(status=response.status_code,headers=dict(response.headers),body=response.content)
        page.route('**/*',route)
        failures=[]
        page.on('pageerror',lambda e:failures.append(str(e)))
        page.on('console',lambda m:print(m.text[:160]) if m.type=='error' else None)
        def shot(name):
            page.wait_for_timeout(220)
            if os.getenv('SHOTS'):page.screenshot(path=os.getenv('SHOTS')+'/'+name+'.png')
            print(name,page.evaluate('document.body.scrollWidth'),page.locator('body').inner_text()[:60])
        try:
            page.goto('http://portal/')
            shot('hero')
            page.set_viewport_size({'width':390,'height':844})
            shot('mobile')
            page.locator('.hero a[href="#resume"]').click()
            page.locator('[name=email]').fill('test@example.org')
            page.get_by_text('Continue',exact=True).click()
            code=page.locator('label').filter(has_text='Local demo code').inner_text()
            page.locator('[name=code]').fill(re.search(r'\d{6}',code)[0])
            page.locator('form button.btn').click()
            page.get_by_text('Use sample profile').click()
            page.get_by_text('Save and match').click()
            page.locator('.listing').first.wait_for()
            shot('jobs')
            page.get_by_text('Filters',exact=True).first.click()
            page.locator('dialog .btn').click()
            page.get_by_text('Auto-apply',exact=True).click()
            page.get_by_text('Review matching jobs').click()
            page.locator('input[type=checkbox]').last.check()
            page.locator('article .btn').click()
            page.locator('summary').first.click()
            shot('applications')
            page.locator('details a.btn').first.click()
            page.get_by_text('Start assessment').click()
            page.locator('fieldset').first.wait_for()
            for row in page.locator('fieldset').all(): row.locator('input').first.check()
            page.get_by_text('Submit assessment').click()
            page.get_by_text(re.compile('Composite .*Test')).wait_for()
            shot('result')
            page.set_viewport_size({'width':1440,'height':920})
            page.get_by_text('Jobs',exact=True).click()
            shot('desktopjobs')
            assert not failures,failures
            print('PASS')
        except Exception:
            shot('failure')
            print(failures)
            raise
        finally:browser.close()
