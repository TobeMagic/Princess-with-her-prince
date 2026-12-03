const fs=require('fs');
const {chromium}=require('/Users/casperdai/.codex/worktrees/skillhub-current-goal/luckee2.0/node_modules/.pnpm/playwright@1.60.0/node_modules/playwright');
const URL='https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/results.html';
(async()=>{
 const b=await chromium.launch({headless:true,args:['--no-sandbox']});const p=await b.newPage({viewport:{width:1440,height:1000}});
 const failed=[];p.on('requestfailed',r=>failed.push({url:r.url().slice(0,200),err:r.failure()?.errorText}));
 await p.goto(URL,{waitUntil:'domcontentloaded',timeout:120000});
 await p.waitForTimeout(3000);
 const imgs=await p.evaluate(()=>[...document.querySelectorAll('.shot img')].slice(0,8).map(i=>({src:i.getAttribute('src').slice(0,40),complete:i.complete,w:i.naturalWidth,h:i.naturalHeight})));
 const all=await p.evaluate(()=>{const a=[...document.querySelectorAll('.shot img')];return {count:a.length,loaded:a.filter(i=>i.complete&&i.naturalWidth>0).length,failed:a.filter(i=>!i.complete||i.naturalWidth===0).length};});
 const shot=await p.locator('.shot img').nth(35);await shot.scrollIntoViewIfNeeded();await p.waitForTimeout(500);await p.screenshot({path:'/tmp/ws-embedded-browser.png',fullPage:false});
 fs.writeFileSync('/tmp/verify_embedded_browser.json',JSON.stringify({url:p.url(),imgs,all,failed},null,2));
 console.log(JSON.stringify({url:p.url(),imgs,all,failed},null,2).slice(0,6000));await b.close();
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
