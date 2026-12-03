import json,hashlib,urllib.request,re,os,datetime
from pathlib import Path
ROOT=Path(os.environ.get('EVAL_ROOT','/Users/casperdai/.codex/visualizations/2026/11/25/01a2109f-7b3c-7a63-a7a1-df61bd579d54'))
OUT=Path(os.environ.get('EVAL_OUT_DIR',str(ROOT/'workspace-eval-v3')))
HISTORY=Path(os.environ.get('EVAL_HISTORY_JSON',str(ROOT/'facts/ws_history_fresh.json')))
URL='http://127.0.0.1:15721/v1/chat/completions'
MODEL='ttsw-codex-glm-5.3-flash-ioa'
SYSTEM='你是评测轨迹裁判。根据给定的 workspace Agent 当前 turn 的真实事件切片和最终回复，用 1-2 句中文总结：1) 实际用了哪些工具或脚本；2) 用什么取数口径；3) 终态是否形成完整结论。只描述当前 turn 的证据，不评价业务效果，不编造。不要输出标题或 Markdown。'
hist=json.load(open(HISTORY))
turns=[]
for pg in hist['out']:turns+=json.loads(pg['body']).get('data',{}).get('turns',[])
cases=json.load(open(OUT/'cases.json'))['cases']
j=json.load(open(OUT/'judge-summaries.json'))
def sse(raw):
 parts=[]
 for block in raw.replace('\r\n','\n').split('\n\n'):
  for line in block.splitlines():
   if not line.startswith('data: '):continue
   v=line[6:]
   if v.strip()=='[DONE]':continue
   try:
    d=json.loads(v);x=d.get('choices',[{}])[0].get('delta',{}).get('content','')
    if x:parts.append(x)
   except:pass
 return ''.join(parts).strip()
def judge(p):
 body=json.dumps({'model':MODEL,'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':p}],'max_tokens':280,'temperature':0,'stream':True},ensure_ascii=False).encode()
 req=urllib.request.Request(URL,data=body,headers={'Content-Type':'application/json'},method='POST')
 with urllib.request.urlopen(req,timeout=90) as r:raw=r.read().decode(errors='replace')
 t=sse(raw)
 if not t:
  try:t=json.loads(raw).get('choices',[{}])[0].get('message',{}).get('content','').strip()
  except:t=''
 return re.sub(r'\s+',' ',t).strip()
def parse_time(s):
 try:return datetime.datetime.strptime(s,'%Y-%m-%dT%H:%M:%S.%fZ')
 except:return None
fixed=[]
for idx,c in enumerate(cases):
 cid=c['id']
 d=json.load(open(OUT/(cid+'-result.json')))
 hits=[]
 for t in turns:
  u=str(t.get('user',{}).get('content',''))
  if hashlib.md5(u.encode()).hexdigest()==d.get('promptHash'):hits.append(t)
 if not hits:continue
 at=parse_time(d.get('at',''))
 def score(t):
  ts=parse_time(t.get('endedAt') or t.get('startedAt') or '')
  delta=abs((ts-at).total_seconds()) if at and ts else 1e9
  return (t.get('status')!='complete',delta,-t['turnSeq'])
 hits.sort(key=score)
 t=hits[0]
 items=t.get('items',[])
 lines=['turnSeq=%s status=%s'%(t['turnSeq'],t.get('status'))]
 for i in items:
  typ=i.get('type');s=json.dumps(i,ensure_ascii=False)
  if typ=='mcp':
   md=i.get('metadata') or {};res=md.get('result') or {};out=''
   if isinstance(res,dict):out=str(res.get('output') or '')
   err=str(i.get('error') or md.get('error') or '')
   lines.append('MCP %s status=%s error=%s result=%s'%(i.get('title'),i.get('status'),err[:300],out[:900].replace('\n',' ')))
  elif typ in ('tool_execution','tool_result','file'):
   lines.append('%s %s %s'%(typ.upper(),i.get('title',''),s[:400].replace('\n',' ')))
  elif typ in ('commentary','agent_message'):
   txt=str(i.get('content') or i.get('markdown') or '')
   if txt:lines.append('MESSAGE '+txt[:700].replace('\n',' '))
 trace='\n'.join(lines)[:4500]
 reply=str(d.get('reply') or '')[:1800]
 prompt='评测目标：%s\n固定参数：UK / GarveeHome_UK / B0GDX7PZDH / 最近7个完整数据日 / 1000美元 / patio umbrella、garden parasol、outdoor umbrella / TOS/ROS/PP\n当前 turn 事件切片（禁止引用其他 turn）：\n%s\n\n最终回复：\n%s'%(c.get('target'),trace,reply)
 digest=hashlib.md5((cid+'\n'+prompt).encode()).hexdigest()
 if j.get(cid,{}).get('digest')==digest and j.get(cid,{}).get('mode')=='llm-as-judge-turn-isolated':continue
 s=''
 for a in range(3):
  try:
   s=judge(prompt)
   if len(s)>=20:break
  except Exception as e:print('judge_error',cid,e,flush=True);s=''
 if not s:s='LLM-as-Judge 暂未返回结果；已保留当前 turn 事件切片与真实终态回复。'
 tools=[]
 for i in t.get('items',[]):
  if i.get('type')=='mcp':
   title=str(i.get('title') or '').replace('mcp__','');parts=title.split('__');tools.append(parts[-1] if len(parts)>1 else title)
 j[cid]={'digest':digest,'summary':s,'model':MODEL,'mode':'llm-as-judge-turn-isolated','turnSeq':t['turnSeq'],'turnStatus':t.get('status'),'tools':list(dict.fromkeys(tools)),'source':'thread-history promptHash+turnSeq slice'}
 json.dump(j,open(OUT/'judge-summaries.json','w'),ensure_ascii=False,indent=2)
 fixed.append((idx+1,cid,t['turnSeq'],len(s)))
 print('judged',idx+1,cid,'turn',t['turnSeq'],'len',len(s),flush=True)
json.dump(j,open(OUT/'judge-summaries.json','w'),ensure_ascii=False,indent=2)
print('fixed',len(fixed),'of',len(cases),flush=True)
