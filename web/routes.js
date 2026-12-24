/* Hash routes: the public entry point is the restored landing page.
   Authenticated workspace navigation is canonicalized without adding history entries. */
const authenticated=new Set(['home','feed','academy','course','lesson','tools','tool','topic','practice','opensource','certificates','resume','profile','auto','review','applications','round'])
const publicPages=new Set(['landing','process','jobs','verify','login','signup'])
const aliases={today:'home',dashboard:'home',register:'signup',signin:'login','sign-up':'signup','sign-in':'login'}
export function resolveRoute(raw,authenticatedUser){
 let hash=String(raw||'').replace(/^#/,'')
 if(!hash) return authenticatedUser?'home':'landing'
 let [page,...rest]=hash.split('/')
 page=Object.hasOwn(aliases,page)?aliases[page]:page
 if(!authenticated.has(page)&&!publicPages.has(page))return authenticatedUser?'home':'landing'
 if(authenticatedUser&&['login','signup'].includes(page))return 'home'
 if(!authenticatedUser&&page==='home')return 'landing'
 if(!authenticatedUser&&authenticated.has(page))return 'login'
 if(['landing','process','login','signup','home','profile'].includes(page))return page
 return [page,...rest].join('/')
}
