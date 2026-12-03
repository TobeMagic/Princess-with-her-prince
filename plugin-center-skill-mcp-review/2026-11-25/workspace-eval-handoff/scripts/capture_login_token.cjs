const fs=require('fs');
const {chromium}=require('/Users/casperdai/.codex/worktrees/skillhub-current-goal/luckee2.0/node_modules/.pnpm/playwright@1.60.0/node_modules/playwright');
const BASE='http://34.143.132.97:6466',USER='Mario',PASSWORD=process.env.LUCKEE_EVAL_PASSWORD;
(async()=>{
 const b=await chromium.launch({headless:true,args:['--no-sandbox']});const p=await b.newPage();
 await p.goto(BASE+'/login?redirectUrl=%2F',{waitUntil:'domcontentloaded',timeout:90000});
 await p.locator('#auth-username').fill(USER);await p.locator('#auth-password').fill(PASSWORD);
 const resp=p.waitForResponse(x=>x.url().includes('/login.do')&&x.request().method()==='POST');
 await p.getByRole('button',{name:/^(sign in|登录)$/i}).click();const lr=await resp;const d=await lr.json().catch(()=>({}));
 await p.waitForURL(u=>!u.pathname.startsWith('/login'),{timeout:120000});
 const state=await p.evaluate(()=>{try{return JSON.parse(localStorage.getItem('luckee2.auth.session')||'{}')}catch{return {}}});
 const token=d?.data?.token||state?.token||'',uid=state?.user?.id||'';
 fs.writeFileSync('/tmp/ws_eval_token.txt',token);fs.writeFileSync('/tmp/ws_eval_uid.txt',uid);
 console.log(JSON.stringify({ok:Boolean(token&&uid),tokenLen:token.length,uidLen:uid.length}));
 await b.close();
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
