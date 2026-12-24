import test from 'node:test'
import assert from 'node:assert/strict'
import {resolveRoute} from '../web/routes.js'

test('guest root and home open the restored landing page',()=>{
 for(const path of ['', 'home','#home','today','dashboard','landing'])assert.equal(resolveRoute(path,false),'landing')
})
test('signed in root, dashboard aliases and auth pages open Today',()=>{
 for(const path of ['', 'home','today','dashboard','login','signup','register'])assert.equal(resolveRoute(path,true),'home')
})
test('guest workspace routes require authentication, public jobs and verification remain open',()=>{
 for(const path of ['profile','academy','course/backend','lesson/backend/0','tool/Codex','feed','tools','practice','resume','applications'])assert.equal(resolveRoute(path,false),'login')
 assert.equal(resolveRoute('jobs/2',false),'jobs/2')
 assert.equal(resolveRoute('verify/P24-SAMPLE',false),'verify/P24-SAMPLE')
 assert.equal(resolveRoute('process',false),'process')
})
test('authenticated deep links and explicit landing remain valid',()=>{
 for(const path of ['profile','lesson/backend/0','tool/Codex','jobs/2','landing','process'])assert.equal(resolveRoute(path,true),path)
 assert.equal(resolveRoute('register',false),'signup')
 assert.equal(resolveRoute('unknown',false),'landing')
 assert.equal(resolveRoute('unknown',true),'home')
})
