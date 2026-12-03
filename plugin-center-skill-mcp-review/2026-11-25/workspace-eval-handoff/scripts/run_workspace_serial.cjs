const fs=require('fs'),path=require('path'),crypto=require('crypto');
const {chromium}=require('/Users/casperdai/.codex/worktrees/skillhub-current-goal/luckee2.0/node_modules/.pnpm/playwright@1.60.0/node_modules/playwright');
const BASE='http://34.143.132.97:6466',USER='Mario',PASSWORD=process.env.LUCKEE_EVAL_PASSWORD;
const ROOT=process.argv[2],OUT=path.join(ROOT,'workspace-eval-v3');fs.mkdirSync(OUT,{recursive:true});
const WS=process.env.WORKSPACE_ID||'amazon-ad-b0gdx7pzdh';
const TIMEOUT=Number(process.env.EVAL_TIMEOUT_MS||420000),RETRIES=Number(process.env.EVAL_RETRIES||2);
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),md5=s=>crypto.createHash('md5').update(s).digest('hex');
const all=JSON.parse(fs.readFileSync(path.join(OUT,'cases.json'),'utf8')).cases;
let cases=all;
if(process.env.EVAL_SKIP_DONE==='1')cases=cases.filter(c=>{const f=path.join(OUT,c.id+'-result.json');if(!fs.existsSync(f))return true;const d=JSON.parse(fs.readFileSync(f,'utf8'));return !(d.ok&&d.targetHit&&d.finalReplyLen>=220&&d.threadUrl&&d.shot&&fs.existsSync(d.shot));});
async function login(p){await p.goto(BASE+'/login?redirectUrl=%2F',{waitUntil:'domcontentloaded',timeout:90000});await p.locator('#auth-username').fill(USER);await p.locator('#auth-password').fill(PASSWORD);const resp=p.waitForResponse(x=>x.url().includes('/login.do')&&x.request().method()==='POST',{timeout:60000});await p.getByRole('button',{name:/^(sign in|登录)$/i}).click();await resp;await p.waitForURL(u=>!u.pathname.startsWith('/login'),{timeout:120000});}
async function fresh(p,prompt){await p.goto(BASE+'/',{waitUntil:'domcontentloaded',timeout:90000});await p.waitForTimeout(600);await p.goto(BASE+'/workspace/'+WS+'/chat',{waitUntil:'domcontentloaded',timeout:90000});const composer=p.locator('textarea[placeholder="给工作区发送消息..."]');await composer.waitFor({state:'visible',timeout:120000});await p.waitForTimeout(800);await composer.fill(prompt);const send=p.getByRole('button',{name:/发送消息|send message/i});await p.waitForFunction(()=>{const b=[...document.querySelectorAll('button')].find(x=>x.getAttribute('aria-label')==='发送消息'||/send message/i.test(x.getAttribute('aria-label')||''));return b&&!b.disabled;},null,{timeout:30000}).catch(()=>{});await send.click({timeout:30000}).catch(async()=>{await composer.press('Enter');});await p.waitForURL(u=>u.pathname.includes('/workspace/')&&u.pathname.includes('/chat')&&u.searchParams.has('thread_id'),{timeout:120000});await sleep(1500);return p.url();}
async function wait(p,prompt){
 const end=Date.now()+TIMEOUT;let len=0,stable=0,snap=null;
 while(Date.now()<end){
  const s=await p.evaluate(prompt=>{
   const body=String(document.body.innerText||'');
   const idx=body.lastIndexOf(prompt);
   const tail=idx>=0?body.slice(idx+prompt.length):body.slice(-15000);
   const starts=['PO'+String.fromCharCode(10)+'Pipeline Orchestrator','Luckee AI','L'+String.fromCharCode(10)+'Luckee AI'];
   let text='';
   for(const st of starts){const j=tail.lastIndexOf(st);if(j>=0){text=tail.slice(j).split('最佳实践')[0].trim();break;}}
   if(!text)text=tail.slice(-4000).trim();
   return {text,count:document.querySelectorAll('article[class*="group/message"]').length,role:'assistant',body:body.slice(-15000)};
  },prompt);
  const stop=await p.getByRole('button',{name:/停止生成|stop|Stop/i}).isVisible().catch(()=>false);
  snap={...s,stop};
  const pending=/^PO[\s\S]{0,80}分析中$|正在加载|排队|请稍等|等待回复|正在思考|正在核验|Turn interrupted\.|执行失败|正在输出/.test(s.text)||s.text.length<220;
  if(s.text.length>=80&&!stop&&!pending){if(s.text.length===len)stable=stable||Date.now();else{len=s.text.length;stable=0;}if(stable&&Date.now()-stable>=5000)return {text:s.text,visibleText:s.body,reason:'assistant-final'};}
  await sleep(2500);
 }
 throw new Error('timeout '+JSON.stringify({count:snap?.count,role:snap?.role,stop:snap?.stop,text:String(snap?.text||'').slice(0,120)}));
}
async function capture(p,id,url){const shot=path.join(OUT,id+'-thread-full.png');await sleep(1000);const processBtn=p.locator('button[aria-label="查看执行过程"]').last();let processOpened=false,expandedTools=0;if(await processBtn.count()){await processBtn.click({timeout:10000}).catch(()=>{});processOpened=true;await sleep(800);}for(let i=0;i<30;i++){const t=p.locator('button[aria-expanded="false"]').filter({hasText:'工具调用'}).first();if(await t.count()===0)break;await t.click({timeout:5000}).catch(()=>{});expandedTools++;await sleep(160);}const info=await p.evaluate(()=>{const chat=document.querySelector('.min-h-0.flex-1.overflow-y-auto.px-4');if(!chat)return null;const all=[...chat.querySelectorAll('article[class*="group/message"]')],keep=all.slice(-2);for(const a of all)if(!keep.includes(a))a.style.setProperty('display','none','important');for(const [k,v] of Object.entries({height:'auto','min-height':'0','max-height':'none',flex:'none',overflow:'visible'}))chat.style.setProperty(k,v,'important');chat.scrollTop=chat.scrollHeight;return {h:Math.max(900,chat.scrollHeight),hidden:all.length-keep.length};});await sleep(500);if(info)await p.setViewportSize({width:1440,height:Math.min(16000,info.h)});await sleep(400);await p.screenshot({path:shot,fullPage:true,animations:'disabled'});if(info)await p.setViewportSize({width:1440,height:900});const evidence=await p.evaluate(()=>String(document.body.innerText||''));return {shot,info,expandedTools,processOpened,threadUrl:url,traceText:evidence};}
async function one(p,c){const f=path.join(OUT,c.id+'-result.json');let last;for(let attempt=1;attempt<=RETRIES;attempt++){const r={...c,at:new Date().toISOString(),attempt,promptHash:md5(c.prompt),ok:false,workspaceId:WS};try{r.threadUrl=await fresh(p,c.prompt);const t=await wait(p,c.prompt);Object.assign(r,{reply:t.text,visibleText:t.visibleText,terminalReason:t.reason,turnComplete:true,finalReplyLen:t.text.length});Object.assign(r,await capture(p,c.id,r.threadUrl));r.targetHit=!!r.reply&&r.finalReplyLen>=220&&!/Turn interrupted\.|执行失败|正在输出/.test(r.reply);r.status=r.targetHit?'complete':'needs-input';r.ok=!!r.reply&&fs.existsSync(r.shot);}catch(e){r.error=String(e);r.threadUrl=r.threadUrl||p.url();try{Object.assign(r,await capture(p,c.id,r.threadUrl));}catch(x){r.captureError=String(x);}}fs.writeFileSync(f,JSON.stringify(r,null,2));last=r;if(r.ok&&r.targetHit)break;await sleep(3000);}return {id:c.id,group:c.group,name:c.name,target:c.target,ok:!!last.ok,finalReplyLen:Number(last.finalReplyLen||String(last.reply||'').length),threadUrl:last.threadUrl||'',shot:last.shot||'',expandedTools:last.expandedTools||0,error:last.error||'',attempt:last.attempt};}
(async()=>{if(!PASSWORD)throw new Error('missing password');const b=await chromium.launch({headless:true,args:['--no-sandbox']});const p=await b.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});await login(p);const results=[];for(const c of cases){const r=await one(p,c);results.push(r);console.log(JSON.stringify(r));fs.writeFileSync(path.join(OUT,'progress.json'),JSON.stringify({at:new Date().toISOString(),total:cases.length,results},null,2));}fs.writeFileSync(path.join(OUT,'final.json'),JSON.stringify({at:new Date().toISOString(),total:results.length,results},null,2));console.log(JSON.stringify({done:results.length,ok:results.filter(x=>x.ok&&x.finalReplyLen>=80).length}));await b.close();})().catch(e=>{console.error('ERR',e.message);process.exit(1)});

