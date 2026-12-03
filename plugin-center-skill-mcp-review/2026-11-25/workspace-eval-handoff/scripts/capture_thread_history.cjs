const fs=require('fs');
const {chromium}=require('/Users/casperdai/.codex/worktrees/skillhub-current-goal/luckee2.0/node_modules/.pnpm/playwright@1.60.0/node_modules/playwright');
const BASE='http://34.143.132.97:6466',USER='Mario',PASSWORD=process.env.LUCKEE_EVAL_PASSWORD;
(async()=>{
 const b=await chromium.launch({headless:true,args:['--no-sandbox']});const p=await b.newPage();
 await p.goto(BASE+'/login?redirectUrl=%2F');await p.locator('#auth-username').fill(USER);await p.locator('#auth-password').fill(PASSWORD);
 const resp=p.waitForResponse(x=>x.url().includes('/login.do')&&x.request().method()==='POST');
 await p.getByRole('button',{name:/^(sign in|登录)$/i}).click();const lr=await resp;const d=await lr.json().catch(()=>({}));
 await p.waitForURL(u=>!u.pathname.startsWith('/login'));
 const state=await p.evaluate(()=>{try{return JSON.parse(localStorage.getItem('luckee2.auth.session')||'{}')}catch{return {}}});
 const token=d?.data?.token||'',uid=state?.user?.id||'';
 const out=await p.evaluate(async(ctx)=>{
  const h={'Content-Type':'application/json','Luckee-Authorization':ctx.token,'X-User-Id':ctx.uid};
  const all=[];let before=null;
  for(let i=0;i<20;i++){
   const u='/api/workspaces/amazon-ad-b0gdx7pzdh/agent-threads/1f6920b0-21b4-4297-a13c-d4277fa4b5b3/history?limitTurns=20'+(before?'&beforeTurnSeq='+before:'');
   const r=await fetch(u,{headers:h});const t=await r.text();all.push({url:u,status:r.status,body:t});
   if(r.status!==200)break;const j=JSON.parse(t);const turns=j?.data?.turns||[];if(!turns.length)break;
   const next=j?.data?.nextBeforeTurnSeq||j?.data?.nextCursor||null;
   if(!next||Number(next)>=Number(before||Infinity))break;before=next;
  }
  return all;
 },{token,uid});
 fs.writeFileSync('/tmp/ws_history_pages.json',JSON.stringify({at:new Date().toISOString(),out},null,2));
 console.log(JSON.stringify(out.map(x=>({status:x.status,len:x.body.length})),null,2));
 await b.close();
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
