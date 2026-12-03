from pathlib import Path
import json,re,datetime,html,urllib.parse
ROOT=Path('/Users/casperdai/.codex/visualizations/2026/11/25/01a2109f-7b3c-7a63-a7a1-df61bd579d54')
OUT=ROOT/'workspace-eval-v3'
BASE='https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026/11/25/workspace-eval-v3/'
NOTES='https://tobemagic.github.io/Princess-with-her-prince/plugin-center-skill-mcp-review/2026/11/25/notes.json'
def read(p,d):
 try:return json.loads(Path(p).read_text())
 except Exception:return d
def esc(s):return html.escape(str(s),quote=True)
cases=read(OUT/'cases.json',{'cases':[]})['cases']
inv=read(OUT/'inventory.json',{})
toolinv=read(OUT/'tool-inventory.json',{'items':[],'servers':[],'totalTools':0})
judge=read(OUT/'judge-summaries.json',{})
# all result files, including tool cases
def result_for(cid):
 f=OUT/(cid+'-result.json')
 return read(f,{}) if f.is_file() else {}
def shot_url(d):
 shot=d.get('shot') or ''
 p=Path(shot) if shot else None
 return BASE+p.name if p and p.is_file() else ''
def ok_result(d):
 reply=str(d.get('reply') or '')
 failed_markers=['本次连接验收未完成','本次未能完成真实调用','不能判为通过','不能判定连接通过','未找到目标工具','没有工具加载入口','没有可用的工具加载入口','无法真实调用目标服务','尚未调用到上游','未调用到上游','Turn interrupted.','正在输出']
 return bool(d.get('ok')) and bool(reply) and bool(shot_url(d)) and not any(x in reply for x in failed_markers)
def summary_for(c,d):
 j=judge.get(c['id'],{}).get('summary')
 if j:return j
 if ok_result(d):return '已形成完整终态回复；LLM-as-Judge 轨迹总结待补充。'
 return '本轮执行未形成完整结果；超时或页面异常需重试。'
def tools_for(c,d):
 if c.get('group')=='tool':return [c.get('tool','')]
 text=str(d.get('reply') or '')+'\n'+str(d.get('traceText') or d.get('visibleText') or '')
 candidates=[]
 for m in re.findall(r'mcp__([A-Za-z0-9_-]+)__([A-Za-z0-9_]+)',text):candidates.append(m[1])
 for m in re.findall(r'(?:exec_command|Bash|apply_patch|Edit|Read|Write)',text):candidates.append(m)
 for name in re.findall(r'([a-z][a-z0-9_]{4,})\.py',text):candidates.append(name+'.py')
 # preserve order, dedupe
 seen=set();out=[]
 for x in candidates:
  if x in seen:continue
  seen.add(x);out.append(x)
 if c['group']=='mcp':out=[c['name']]+out[:6]
 if c['group']=='skill':out=[c['name']]+out[:6]
 return out[:8] or [c.get('target','')]
def row(c,d,compact=False):
 ok=ok_result(d);status='complete' if ok else ('timeout' if d.get('error') else 'error')
 label='真实完成' if ok else ('超时 / 排队' if status=='timeout' else '异常')
 badge='pass' if ok else 'fail'
 reply=str(d.get('reply') or '')
 su=shot_url(d)
 thread=d.get('threadUrl') or ''
 target=esc(c.get('target',''))
 source=esc(c.get('source',''))
 summary=esc(summary_for(c,d))
 tools=esc(' · '.join(tools_for(c,d)))
 q=esc(c.get('prompt',''))
 qdisp=q[:180]+('…' if len(q)>180 else '')
 if su:
  img='<button class="shot" type="button" data-shot="'+esc(su)+'" data-title="'+target+'" data-query="'+q+'"><img src="'+esc(su)+'" alt="'+esc(c['id'])+' thread 长截图缩略图" loading="lazy"><span>点击放大滑动查看</span></button>'
 else:img='<span class="muted">截图待修复</span>'
 link='<a href="'+esc(thread)+'" target="_blank" rel="noopener">打开 thread ↗</a>' if thread else '—'
 expanded=str(d.get('expandedTools') or 0)
 return '<tr data-key="'+esc(c['id'])+'"><td><b>'+target+'</b><div class="sub">'+esc(c['id'])+'</div><div class="sub">'+source+'</div></td><td><div class="query" title="'+q+'">'+qdisp+'</div></td><td><span class="badge '+badge+'">'+label+'</span><div class="sub">'+str(len(reply))+' 字</div></td><td>'+summary+'</td><td class="tools">'+tools+'</td><td>'+img+'<div class="sub">'+link+' · 展开 '+expanded+' 项</div></td></tr>'
def group_rows(group):
 return [row(c,result_for(c['id'])) for c in cases if c.get('group')==group]
def done_count(group):
 return sum(1 for c in cases if c.get('group')==group and ok_result(result_for(c['id'])))
# tool inventory rows: list every concrete tool, with traceHit source
tool_items=toolinv.get('items',[])
server_rows=[]
for s in toolinv.get('servers',[]):
 tlist=''.join('<code>'+esc(t)+'</code>' for t in s['tools'])
 server_rows.append('<tr data-key="tools-'+esc(s['name'])+'"><td><b>'+esc(s['name'])+'</b><div class="sub">'+str(s['toolCount'])+' 个具名 tool</div><div class="sub">'+esc(s['source'])+'</div></td><td colspan="5" class="tools">'+tlist+'</td></tr>')
# A-2 table with server case rows + collapsible tool inventory
def table(group,title,extra=''):
 rows=group_rows(group);ok=done_count(group);total=len(rows)
 body='\n'.join(rows)
 if group=='mcp':
  body+='<tr class="toolgroup"><td colspan="6"><details><summary>展开 '+str(len(tool_items))+' 个具名 MCP tool 清单与归因 · 运行态 tools/list + 插件包源码</summary><div class="tablewrap"><table><thead><tr><th>MCP server / 归因</th><th colspan="5">具名 tool</th></tr></thead><tbody>'+'\n'.join(server_rows)+'</tbody></table></div></details></td></tr>'
 return '<section class="chapter"><div class="chapter-head"><h2>'+title+'</h2><span>'+str(ok)+' / '+str(total)+' 本轮完成</span></div><div class="tablewrap"><table><thead><tr><th>评测目标 / 归因</th><th>Query 输入</th><th>终态</th><th>LLM-as-Judge 轨迹总结</th><th>工具</th><th>Thread 长截图</th></tr></thead><tbody>'+body+'</tbody></table></div>'+extra+'</section>'
# KPI
all_results=[result_for(c['id']) for c in cases]
kpi={'total':len(cases),'skill':sum(1 for c in cases if c['group']=='skill'),'mcp':sum(1 for c in cases if c['group']=='mcp'),'template':sum(1 for c in cases if c['group']=='template'),'complete':sum(1 for d in all_results if ok_result(d)),'thread':sum(1 for d in all_results if d.get('threadUrl')),'judge':sum(1 for c in cases if judge.get(c['id'],{}).get('summary')),'tools':len(tool_items)}
notes_js='''
(function(){
'use strict';
var REPO='TobeMagic/Princess-with-her-prince', LABEL='plugin-center-skill-mcp-review', ANCHOR=3;
var API='NOTES_URL';
var NEW_ISSUE='https://github.com/'+REPO+'/issues/new?labels='+LABEL+'&title='+encodeURIComponent('Workspace 插件评测备注')+'&body=';
var CACHE='workspace-eval-v3-review-draft-v1', IDENTITY='workspace-eval-v3-reviewer-v1';
var rows=Array.prototype.slice.call(document.querySelectorAll('tbody tr[data-key]'));
var state={draft:{},remote:[]};
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function status(text,kind){var dot=document.getElementById('sync-dot');dot.className='dot'+(kind==='ok'?' ok':kind==='error'?' off':' wait');document.getElementById('sync-text').textContent=text;}
function loadDraft(){try{var d=JSON.parse(localStorage.getItem(CACHE)||'{}');state.draft=d&&typeof d==='object'?d:{};}catch(e){state.draft={};}try{document.getElementById('reviewer-name').value=localStorage.getItem(IDENTITY)||'';}catch(e){}}
function saveDraft(){try{localStorage.setItem(CACHE,JSON.stringify(state.draft));localStorage.setItem(IDENTITY,document.getElementById('reviewer-name').value.trim());}catch(e){}}
function allNotes(){var notes={};rows.forEach(function(tr){var box=tr.querySelector('.note-box');if(!box)return;var key=tr.getAttribute('data-key'),value=box.textContent.trim();if(value)notes[key]=value;});return notes;}
function renderRemote(){var byKey={};state.remote.forEach(function(rec){Object.keys(rec.notes||{}).forEach(function(k){(byKey[k]=byKey[k]||[]).push(rec);});});rows.forEach(function(tr){var key=tr.getAttribute('data-key'),target=tr.cells[tr.cells.length-1];if(!target)return;var holder=target.querySelector('.remote-notes');if(!holder){holder=document.createElement('span');holder.className='remote-notes';target.appendChild(holder);}var h='';(byKey[key]||[]).forEach(function(rec){if(!rec.notes[key])return;h+='<span class="remote-note"><b>'+esc(rec.name)+'</b> · '+esc(rec.time||'')+'<br>'+esc(rec.notes[key])+'</span>';});holder.innerHTML=h;});}
function fetchRemote(){status('正在读取共享状态','wait');return fetch(API+'?t='+Date.now(),{cache:'no-store'}).then(function(r){if(!r.ok)throw new Error('HTTP '+r.status);return r.json();}).then(function(data){state.remote=(data&&Array.isArray(data.records)?data.records:[]).filter(function(x){return x&&x.name&&x.notes&&typeof x.notes==='object';});status('云端共享已同步 · '+state.remote.length+' 份备注','ok');renderRemote();}).catch(function(e){status('共享状态暂时不可用 · '+e.message,'error');});}
function ensureBoxes(){rows.forEach(function(tr){var target=tr.cells[tr.cells.length-1];if(!target||target.querySelector('.note-box'))return;var box=document.createElement('span');box.className='note-box';box.setAttribute('contenteditable','true');box.setAttribute('data-placeholder','填写备注');target.appendChild(box);});}
function bind(){ensureBoxes();rows.forEach(function(tr){var box=tr.querySelector('.note-box');if(!box)return;var key=tr.getAttribute('data-key');if(state.draft[key])box.textContent=state.draft[key];box.addEventListener('input',function(){state.draft[key]=box.textContent.trim();saveDraft();});});}
document.getElementById('reviewer-name').addEventListener('input',saveDraft);
document.getElementById('refresh').addEventListener('click',function(){fetchRemote().then(function(){alert('已同步最新备注');});});
document.getElementById('copy-link').addEventListener('click',function(){var url=location.href.split('#')[0];if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(url).then(function(){alert('共享链接已复制');},function(){alert('请复制浏览器地址栏链接');});}else alert('请复制浏览器地址栏链接');});
document.getElementById('publish').addEventListener('click',function(){var name=document.getElementById('reviewer-name').value.trim();if(!name){alert('请先填写备注人');document.getElementById('reviewer-name').focus();return;}var notes=allNotes();if(!Object.keys(notes).length){alert('请至少填写一条备注');return;}saveDraft();var record={name:name,time:new Date().toISOString(),page:'plugin-center-skill-mcp-review/2026-11-25/workspace-eval-v3',notes:notes},body=JSON.stringify(record);var lines=['REVIEWER: '+name,'','请把以下 JSON 原样发布为 Issue；Actions 会汇总到共享 notes.json，页面自动读取：','',body];window.open(NEW_ISSUE+encodeURIComponent(lines.join('\n')),'_blank','noopener');alert('已打开提交页；发布后等待 Actions 汇总，再点「刷新共享备注」查看');window.setTimeout(fetchRemote,3000);});
loadDraft();bind();fetchRemote();window.setInterval(fetchRemote,30000);
})();
'''.replace('NOTES_URL',NOTES)
css='''
:root{color-scheme:light}*{box-sizing:border-box}body{margin:0;background:#f7fafc;color:#172033;font:14px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}.page{max-width:1440px;margin:auto;padding:36px 22px 80px}.eyebrow{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:#64748b;font-weight:700}h1{font-size:30px;margin:6px 0 8px}h2{font-size:19px;margin:0;color:#174b70}.lead{color:#526579;margin:0 0 20px;max-width:1050px}.toolbar{display:flex;flex-wrap:wrap;align-items:center;gap:8px;background:#fff;border:1px solid #dce5ee;border-radius:9px;padding:10px 12px;margin-bottom:18px}.toolbar input.who{width:150px;border:1px solid #d6e0e9;border-radius:6px;padding:6px 9px;font:inherit}.toolbar button{border:1px solid #b9d2e7;background:#edf5fb;color:#174b70;border-radius:6px;padding:6px 10px;cursor:pointer}.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#d7a324}.dot.ok{background:#2a9561}.dot.off{background:#c35454}.dot.wait{background:#d7a324}.sync-text,.hint{font-size:11px;color:#607287}.kpis{display:grid;grid-template-columns:repeat(8,1fr);gap:10px;margin:18px 0 28px}.kpi{background:#fff;border:1px solid #dce5ee;border-radius:9px;padding:14px}.kpi b{display:block;font-size:24px;line-height:1.2;color:#1766a8}.kpi span{font-size:12px;color:#607287}.note{background:#eef7fd;border-left:3px solid #79add3;padding:12px 15px;border-radius:0 7px 7px 0;margin:16px 0 26px}.chapter{margin:28px 0}.chapter-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;background:#edf5fb;border:1px solid #d6e6f2;border-radius:8px;padding:13px 17px;margin-bottom:12px}.chapter-head span{font-size:12px;color:#607287}.tablewrap{background:#fff;border:1px solid #dce5ee;border-radius:9px;overflow:auto}table{border-collapse:collapse;width:100%;min-width:1320px}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #edf1f5;padding:11px 12px;font-size:12px}th{background:#f8fbfd;color:#415a71;font-weight:650;white-space:nowrap}td:nth-child(1){width:210px}td:nth-child(2){width:260px}td:nth-child(3){width:100px}td:nth-child(4){width:310px}td:nth-child(5){width:150px}td:nth-child(6){width:205px}tr:last-child td{border-bottom:0}.sub{color:#7b8da0;font-size:11px;margin-top:4px;overflow-wrap:anywhere}.tools{color:#526579;overflow-wrap:anywhere}.tools code{display:inline-block;background:#f3f7fb;border:1px solid #e3ebf2;border-radius:4px;padding:2px 5px;margin:2px 3px 2px 0;font-size:11px;color:#31506c}.query{display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden;color:#40566d;font-size:12px;line-height:1.55;max-width:260px;overflow-wrap:anywhere}.badge{display:inline-block;padding:3px 8px;border-radius:999px;font-size:11px;font-weight:650;white-space:nowrap}.pass{background:#e8f5ed;color:#197348}.fail{background:#fdecec;color:#a32929}.shot{display:block;width:180px;padding:0;border:0;background:none;color:#607287;text-align:left;cursor:zoom-in}.shot img{display:block;width:180px;height:92px;object-fit:cover;object-position:top;border:1px solid #d8e2eb;border-radius:6px;background:#fff}.shot span{display:block;margin-top:4px;font-size:11px}.muted{color:#8a99a8}td a{color:#1766a8;text-decoration:none}.note-box{display:block;min-height:28px;margin-top:8px;padding:5px 7px;border:1px dashed #b8cbdc;border-radius:5px;background:#fbfdff;font-size:11px;color:#31506c;outline:none}.note-box:empty:before{content:attr(data-placeholder);color:#9babb9}.remote-note{display:block;margin-top:5px;padding:5px 7px;border-radius:5px;background:#f0f6fb;font-size:11px;color:#4b6278}.toolgroup>td{padding:0!important;background:#f8fbfd}.toolgroup details{padding:12px 14px}.toolgroup summary{cursor:pointer;color:#174b70;font-weight:650}.toolgroup .tablewrap{margin-top:10px;border:0}.toast{position:fixed;inset:0;z-index:100;display:none;background:rgba(15,28,45,.88);backdrop-filter:blur(4px);flex-direction:column}.toast.open{display:flex}.toast-top{flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:14px;background:#fff;border-bottom:1px solid #dce5ee;padding:12px 18px}.toast-title{font-size:14px;font-weight:650;color:#174b70}.toast-body{flex:1 1 auto;overflow:auto;display:flex;justify-content:center;align-items:flex-start;padding:20px}.toast-body img{width:min(1100px,96vw);max-width:none;height:auto}.toast-help{position:fixed;bottom:12px;left:50%;transform:translateX(-50%);color:#d9e7f3;font-size:11px;background:rgba(15,28,45,.72);border-radius:999px;padding:6px 12px}@media(max-width:900px){.page{padding:22px 12px 50px}.kpis{grid-template-columns:1fr 1fr}}
'''
html_doc='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Workspace 插件 Skill / MCP 评测验收</title><style>'''+css+'''</style></head><body><main class="page"><div class="toolbar" aria-label="协作工具"><input id="reviewer-name" class="who" aria-label="备注人姓名" placeholder="备注人姓名" maxlength="32"><span id="sync-dot" class="dot wait"></span><span id="sync-text" class="sync-text">正在读取共享状态</span><button id="refresh" type="button">刷新共享备注</button><button id="publish" type="button">发布本页备注</button><button id="copy-link" type="button">复制共享链接</button><span class="hint">同一链接多人可读写；备注提交为 GitHub Issue，Actions 汇总到共享 notes.json 后自动同步。本机草稿仅作离线缓存。</span></div><div class="eyebrow">Luckee · Workspace Plugin · Live Evaluation</div><h1>Workspace 插件 Skill / MCP 评测验收</h1><p class="lead">dev 6466 · Mario · workspace plugin 0.3.14。仅商品工作区，不含主 Agent；按最新 workspace 插件包的 Skill、MCP server、具名 tool 与 product-workspace 模板逐项真实运行。所有真实提交复用同一商品工作区活跃 thread，图片为展开工具调用后的 thread 长截图。</p><div class="kpis">'''+''.join('<div class="kpi"><b>'+str(v)+'</b><span>'+l+'</span></div>' for v,l in [(kpi['total'],'总 case'),(kpi['skill'],'Skill'),(kpi['mcp'],'MCP server'),(kpi['template'],'模板 Query'),(kpi['complete'],'真实完成'),(kpi['thread'],'可点 thread'),(kpi['judge'],'LLM 轨迹总结'),(kpi['tools'],'具名 MCP tool')])+'''</div><div class="note"><b>清单归因：</b>云端 latest pointer contentVersion=0.3.16；runtime <code>/api/codex-plugins</code> 固定 pinnedContentVersion=0.3.14 且 workspaceEnabled=true。workspace 插件包版本在两处均为 0.3.14；实际验收以 runtime pinned 0.3.14 的 workspace 包为运行基准。Skill 来自 <code>skills/*/SKILL.md</code>，MCP server 来自 <code>.mcp.json</code>，具名 tool 来自运行态 <code>tools/list</code>、插件包 daemon 与后端 toolCatalog 常量，模板来自云端 <code>home-scenarios</code> 的 product-workspace 条目。</div>'''+table('skill','评测 A-1 · 33 个 workspace Skill')+table('mcp','评测 A-2 · 15 个 workspace MCP server / '+str(len(tool_items))+' 个具名 tool')+table('template','评测 B · 4 条 product-workspace 模板')+'''</main><div class="toast" id="toast"><div class="toast-top"><div class="toast-title" id="toastTitle"></div><div class="toast-actions"><button type="button" id="toastClose">关闭</button></div></div><div class="toast-body" id="toastBody"><img id="toastImg" alt="thread 长截图"></div><div class="toast-help">滚轮查看长图 · Esc 关闭</div></div><script>const shots=[...document.querySelectorAll('.shot')];const toast=document.getElementById('toast');const big=document.getElementById('toastImg');const title=document.getElementById('toastTitle');let index=0;function render(){const s=shots[index];if(!s)return;big.src=s.dataset.shot;title.textContent=s.dataset.title||'';}function open(i){index=i;render();toast.classList.add('open');}function close(){toast.classList.remove('open');big.removeAttribute('src');}shots.forEach((s,i)=>s.addEventListener('click',()=>open(i)));document.getElementById('toastClose').onclick=close;document.addEventListener('keydown',e=>{if(e.key==='Escape')close();});</script><script>'''+notes_js+'''</script></body></html>'''
(OUT/'results.html').write_text(html_doc)
(OUT/'report-data.json').write_text(json.dumps({'generated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'workspace plugin','inventory':inv,'toolInventory':toolinv,'kpi':kpi,'cases':cases,'judgeMode':'llm-as-judge-live'},ensure_ascii=False,indent=2))
print('kpi',kpi,'html_bytes',len(html_doc),'img',html_doc.count('<img '),'h2',html_doc.count('<h2>'))
