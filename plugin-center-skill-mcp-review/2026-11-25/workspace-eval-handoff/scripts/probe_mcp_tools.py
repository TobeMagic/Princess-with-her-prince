from pathlib import Path
import json,urllib.request,urllib.error,re
BASE='http://34.143.132.97:6466'
GW='https://core-agent-loop-dev-950663559455.us-central1.run.app'
MOTSE='https://motse-mcp-staging.motse.ai'
token=Path('/tmp/ws_eval_token.txt').read_text().strip()
uid=Path('/tmp/ws_eval_uid.txt').read_text().strip()
endpoints={
 'sellersprite-mcp':GW+'/mcp/sellersprite',
 'sorftime-mcp':GW+'/mcp/sorftime',
 'sif-mcp':GW+'/mcp/sif',
 'skill_to_ui':MOTSE+'/luckee_mcp/skill_to_ui/ui/mcp',
 'amazon-product':MOTSE+'/luckee_mcp/amazon/product/mcp',
}
def post(url,payload,headers,timeout=60):
 req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers=headers,method='POST')
 try:
  with urllib.request.urlopen(req,timeout=timeout) as r:
   return {'status':r.status,'headers':dict(r.headers),'body':r.read().decode(errors='replace')}
 except urllib.error.HTTPError as e:
  return {'status':e.code,'headers':dict(e.headers),'body':e.read().decode(errors='replace')}
 except Exception as e:
  return {'status':'ERR','error':str(e)}
def parse_sse(body):
 chunks=[]
 for block in body.replace('\r\n','\n').split('\n\n'):
  lines=[x[5:].lstrip() for x in block.splitlines() if x.startswith('data:')]
  if not lines:continue
  raw='\n'.join(lines).strip()
  if raw=='[DONE]':continue
  try:chunks.append(json.loads(raw))
  except:pass
 return chunks
def tools_from(body,headers):
 ctype=str((headers or {}).get('Content-Type') or '')
 if 'text/event-stream' in ctype or body.lstrip().startswith(('event:','data:','id:')):
  chunks=parse_sse(body)
  for d in chunks:
   t=(d.get('result') or {}).get('tools') if isinstance(d,dict) else None
   if isinstance(t,list):return t
 else:
  try:
   d=json.loads(body);t=(d.get('result') or {}).get('tools')
   if isinstance(t,list):return t
  except:pass
 # fallback regex on full body for object name entries
 return []
out={}
for name,url in endpoints.items():
 h={'Content-Type':'application/json','Accept':'application/json, text/event-stream','Luckee-Authorization':token,'x-user-token':token,'X-User-Token':token,'X-User-Id':uid,'X-User-ID':uid,'Authorization':'Bearer '+token,'User-Agent':'workspace-eval-tools-list/1.0'}
 init=post(url,{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'workspace-eval','version':'1.0.0'}}},h)
 sid=''
 for k,v in (init.get('headers') or {}).items():
  if k.lower()=='mcp-session-id':sid=str(v)
 if sid:h['Mcp-Session-Id']=sid
 post(url,{'jsonrpc':'2.0','method':'notifications/initialized'},h)
 lst=post(url,{'jsonrpc':'2.0','id':2,'method':'tools/list','params':{}},h,timeout=90)
 tools=tools_from(lst.get('body',''),lst.get('headers'))
 out[name]={'url':url,'init_status':init.get('status'),'list_status':lst.get('status'),'session_id_len':len(sid),'tool_count':len(tools),'tools':[x.get('name') for x in tools if isinstance(x,dict)],'raw_len':len(lst.get('body','')),'raw':lst.get('body','')}
Path('/tmp/ws_mcp_tools_probe2.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
for name,v in out.items():print(name,v['init_status'],v['list_status'],v['tool_count'],v['raw_len'],','.join(v['tools'][:12]))
