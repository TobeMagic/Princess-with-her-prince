const fs=require('fs'),path=require('path');const {execFileSync}=require('child_process');
const ROOT=process.argv[2],OUT=path.join(ROOT,'workspace-eval-v3'),REPO='TobeMagic/Princess-with-her-prince';
const PREFIX='plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3/';
const NOTES_PATH='plugin-center-skill-mcp-review/2026-11-25/notes.json';
const token=execFileSync('git',['credential','fill'],{input:'protocol=https\nhost=github.com\n\n',encoding:'utf8',maxBuffer:1024*1024}).split('\n').find(x=>x.startsWith('password=')).slice(9);
function api(url,opts={}){const args=['-sS','--max-time','60','-X',opts.method||'GET','-H','Accept: application/vnd.github+json','-H','Authorization: Bearer '+token,'-H','X-GitHub-Api-Version: 2022-11-28'];if(opts.body!==undefined){args.push('-H','Content-Type: application/json');const p='/tmp/ws_github_body_'+process.pid;fs.writeFileSync(p,JSON.stringify(opts.body));args.push('--data-binary','@'+p);}args.push('https://api.github.com'+url);const raw=execFileSync('curl',args,{encoding:'utf8',maxBuffer:60*1024*1024});return raw.trim()?JSON.parse(raw):null;}
const files=[];for(const f of fs.readdirSync(OUT))if(f==='results.html'||f==='report-data.json'||f==='inventory.json'||f==='tool-inventory.json'||f==='judge-summaries.json'||f.endsWith('-thread-full.png')||f.endsWith('-result.json')||f==='final.json')files.push({local:path.join(OUT,f),remote:f});
console.log('to_publish',files.length);
const head=api('/repos/'+REPO+'/git/ref/heads/main').object.sha;const tree=[];
for(const f of files){const content=fs.readFileSync(f.local).toString('base64');const blob=api('/repos/'+REPO+'/git/blobs',{method:'POST',body:{encoding:'base64',content}});tree.push({path:PREFIX+f.remote,mode:'100644',type:'blob',sha:blob.sha});process.stdout.write('blob '+f.remote+'\n');}
// Restore shared notes snapshot if it is missing on main.
let notesExists=true;try{api('/repos/'+REPO+'/contents/'+NOTES_PATH+'?ref=main');}catch(e){notesExists=false;}
if(!notesExists){const content=Buffer.from(JSON.stringify({records:[]},null,2)+'\n').toString('base64');const blob=api('/repos/'+REPO+'/git/blobs',{method:'POST',body:{encoding:'base64',content}});tree.push({path:NOTES_PATH,mode:'100644',type:'blob',sha:blob.sha});console.log('blob',NOTES_PATH,'restored');}
const t=api('/repos/'+REPO+'/git/trees',{method:'POST',body:{base_tree:head,tree}});const c=api('/repos/'+REPO+'/git/commits',{method:'POST',body:{message:'Publish workspace plugin evaluation report',tree:t.sha,parents:[head]}});api('/repos/'+REPO+'/git/refs/heads/main',{method:'PATCH',body:{sha:c.sha}});console.log('published',tree.length,c.sha);
