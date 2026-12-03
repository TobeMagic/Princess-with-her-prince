const fs=require('fs');
const {chromium}=require('/Users/casperdai/.codex/worktrees/skillhub-current-goal/luckee2.0/node_modules/.pnpm/playwright@1.60.0/node_modules/playwright');
const URL='https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/results.html';
(async()=>{
 const b=await chromium.launch({headless:true,args:['--no-sandbox']});const p=await b.newPage({viewport:{width:1440,height:1000}});
 await p.goto(URL,{waitUntil:'domcontentloaded',timeout:120000});await p.waitForTimeout(2000);
 const shot=p.locator('.shot').nth(35);await shot.scrollIntoViewIfNeeded();await shot.click({timeout:10000});await p.waitForTimeout(1500);
 const modal=await p.evaluate(()=>{const i=document.getElementById('toastImg');const t=document.getElementById('toast');return {open:t.classList.contains('open'),src:String(i.getAttribute('src')||'').slice(0,40),complete:i.complete,w:i.naturalWidth,h:i.naturalHeight,title:document.getElementById('toastTitle').textContent};});
 await p.screenshot({path:'/tmp/ws-embedded-modal.png',fullPage:false});
 fs.writeFileSync('/tmp/verify_embedded_modal.json',JSON.stringify(modal,null,2));console.log(JSON.stringify(modal,null,2));await b.close();
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
