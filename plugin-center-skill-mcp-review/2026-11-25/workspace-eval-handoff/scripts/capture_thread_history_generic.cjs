const fs=require('fs');
const BASE=process.env.LUCKEE_BASE_URL||'http://34.143.132.97:6466';
const WS=process.env.WORKSPACE_ID||'amazon-ad-b0gdx7pzdh';
const THREAD=process.env.THREAD_ID||'1f6920b0-21b4-4297-a13c-d4277fa4b5b3';
const OUT=process.env.HISTORY_OUT||'/tmp/ws_history_fresh.json';
const token=fs.readFileSync(process.env.EVAL_TOKEN_FILE||'/tmp/ws_eval_token.txt','utf8').trim();
const uid=fs.readFileSync(process.env.EVAL_USER_ID_FILE||'/tmp/ws_eval_uid.txt','utf8').trim();
const headers={'Content-Type':'application/json','Luckee-Authorization':token,'X-User-Id':uid,'x-user-token':token,'X-User-Token':token,'Authorization':'Bearer '+token};
(async()=>{
 let before=null,out=[];
 for(let i=0;i<20;i++){
  const u='/api/workspaces/'+encodeURIComponent(WS)+'/agent-threads/'+encodeURIComponent(THREAD)+'/history?limitTurns=20'+(before?'&beforeTurnSeq='+before:'');
  const r=await fetch(BASE+u,{headers});const t=await r.text();out.push({url:u,status:r.status,body:t});
  console.log('page',i,'status',r.status,'len',t.length,'before',before);
  if(r.status!==200)break;
  const j=JSON.parse(t),p=j?.data?.pageInfo||{},next=p.nextBeforeTurnSeq||null;
  if(!p.hasMoreBefore||!next||String(next)===String(before))break;
  before=next;
 }
 fs.writeFileSync(OUT,JSON.stringify({at:new Date().toISOString(),out},null,2));
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
